import json
from dataclasses import asdict

import pandas as pd

from fuelcast.application.stress import stage_stress
from fuelcast.config import FUELS, SETTINGS
from fuelcast.domain.advisor import PERSONAS, advise, detect_shock
from fuelcast.domain.analysis import compare_to_baselines, failure_breakdown, failure_cases
from fuelcast.domain.cleaning import clean_market, normalize_units
from fuelcast.domain.evaluation import summarize, trainable, walk_forward
from fuelcast.domain.features import build_cycles, feature_list, fuel_frame, latest_row
from fuelcast.domain.models import HybridModel
from fuelcast.infrastructure import database as db
from fuelcast.infrastructure.artifacts import save_model, write_csv
from fuelcast.infrastructure.doe import load_doe
from fuelcast.infrastructure.doe_scraper import merge_into_csv, scrape
from fuelcast.infrastructure.market_data import fetch_market, load_cached_market


def stage_doe(offline: bool = False) -> dict:
    if offline:
        return {"refreshed": False, "error": None, "found": 0, "skipped": []}
    try:
        result = scrape()
        merge_into_csv(result.rows)
    except Exception as e:
        return {"refreshed": False, "error": f"{type(e).__name__}: {e}", "found": 0, "skipped": []}
    return {"refreshed": True, "error": None, "found": len(result.rows), "skipped": result.skipped}


def doe_summary(frames: dict[str, pd.DataFrame], status: dict | None = None) -> dict:
    frame = next(iter(frames.values()))
    weeks = frame.index[frame["target_source"] == "doe"]
    return {
        "weeks": len(weeks),
        "first": weeks.min() if len(weeks) else None,
        "last": weeks.max() if len(weeks) else None,
        "status": status or {"refreshed": False, "error": None, "found": 0, "skipped": []},
    }


def stage_ingest(offline: bool = False, start: str = SETTINGS.start) -> tuple[pd.DataFrame, pd.DataFrame | None]:
    raw = load_cached_market() if offline else fetch_market(start)
    doe = load_doe()
    db.write_table(raw, "market_raw")
    if doe is not None:
        db.write_table(doe, "doe_adjustments", index=False)
    return raw, doe


def stage_clean(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    cleaned, report = clean_market(raw)
    daily = normalize_units(cleaned)
    db.write_table(daily, "market_daily")
    return daily, report


def stage_features(daily: pd.DataFrame, doe: pd.DataFrame | None) -> dict[str, pd.DataFrame]:
    cycles = build_cycles(daily)
    db.write_table(cycles, "cycles")
    frames = {f: fuel_frame(cycles, f, doe) for f in FUELS}
    for f, fr in frames.items():
        db.write_table(fr, f"features_{f}")
    return frames


def shock_mask(frame: pd.DataFrame) -> pd.Series:
    return (frame["brent_trend5_pct"].abs() >= SETTINGS.shock_brent_pct) | (frame["brent_vol_z"] >= SETTINGS.shock_vol_z)


def stage_evaluate(frames: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict[str, pd.DataFrame]]:
    summaries = []
    backtests = {}
    for fuel, frame in frames.items():
        bt = walk_forward(frame)
        backtests[fuel] = bt
        db.write_table(bt, f"backtest_{fuel}", index=False)
        bt_shock = bt["effective_date"].map(shock_mask(frame)).fillna(False).astype(bool)
        bt_doe = bt["effective_date"].map(frame["target_source"] == "doe").fillna(False).astype(bool)
        s = summarize(bt, bt_shock, bt_doe)
        s.insert(0, "fuel", fuel)
        summaries.append(s)
    out = pd.concat(summaries, ignore_index=True)
    db.write_table(out, "metrics", index=False)
    write_csv(out, "metrics")
    return out, backtests


def stage_doe_check(frames: dict[str, pd.DataFrame], backtests: dict[str, pd.DataFrame]) -> pd.DataFrame:
    tables = []
    for fuel, frame in frames.items():
        official = frame.loc[frame["target_source"] == "doe", ["target", "estimate"]].rename(columns={"target": "doe"})
        bt = backtests[fuel]
        forecast = bt[bt["model"] == "hybrid"].set_index("effective_date")["pred"].rename("forecast")
        t = official.join(forecast, how="left").round(2).reset_index().rename(columns={"index": "effective_date"})
        t.insert(0, "fuel", fuel)
        tables.append(t)
    out = pd.concat(tables, ignore_index=True)
    db.write_table(out, "doe_check", index=False)
    write_csv(out, "doe_check")
    return out


def stage_analysis(backtests: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    tables = {"baseline_comparison": [], "failure_cases": [], "failure_breakdown": []}
    for fuel, bt in backtests.items():
        for name, df in (
            ("baseline_comparison", compare_to_baselines(bt)),
            ("failure_cases", failure_cases(bt, "hybrid")),
            ("failure_breakdown", failure_breakdown(bt, models=("hybrid", "linreg", "knn", "persistence"))),
        ):
            df.insert(0, "fuel", fuel)
            tables[name].append(df)
    out = {k: pd.concat(v, ignore_index=True) for k, v in tables.items()}
    for name, df in out.items():
        db.write_table(df, name, index=False)
        write_csv(df, name)
    return out


def stage_train_predict(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    feats = feature_list()
    rows = []
    for fuel, frame in frames.items():
        data = trainable(frame, feats)
        target = latest_row(frame)
        train = data[data.index < target.index[0]]
        model = HybridModel().fit(train[feats], train["target"])
        save_model(model, fuel)
        p = model.predict(target[feats]).iloc[0].to_dict()
        t = target.iloc[0]
        shock = detect_shock(t["brent_trend5_pct"], t["brent_vol_z"], SETTINGS.shock_brent_pct, SETTINGS.shock_vol_z)
        rows.append(
            {
                "fuel": fuel,
                "effective_date": target.index[0],
                "asof": t["asof"],
                "actual_if_known": t["target"],
                "target_source": t["target_source"],
                "brent_trend5_pct": t["brent_trend5_pct"],
                "brent_vol_z": t["brent_vol_z"],
                "shock_reason": shock,
                "n_train": len(train),
                **p,
            }
        )
    out = pd.DataFrame(rows)
    db.write_table(out, "forecasts", index=False)
    return out


def stage_advise(forecasts: pd.DataFrame, personas=tuple(PERSONAS), shock_override: str | None = None) -> list[dict]:
    results = []
    by_fuel = forecasts.set_index("fuel")
    for persona in personas:
        fuel = PERSONAS[persona]["fuel"]
        row = by_fuel.loc[fuel].to_dict()
        shock = shock_override or (row["shock_reason"] if isinstance(row["shock_reason"], str) else None)
        a = advise(row, persona, shock_reason=shock)
        results.append({"effective_date": str(pd.Timestamp(row["effective_date"]).date()), **asdict(a)})
    db.write_table(
        pd.DataFrame([{**r, "actions": json.dumps(r["actions"]), "facts": json.dumps(r["facts"], default=str), "trace": json.dumps(r["trace"])} for r in results]),
        "advice",
        index=False,
    )
    return results


def run_evaluation(offline: bool = True) -> dict:
    status = stage_doe(offline)
    raw, doe = stage_ingest(offline)
    daily, clean_report = stage_clean(raw)
    frames = stage_features(daily, doe)
    metrics, backtests = stage_evaluate(frames)
    stage_doe_check(frames, backtests)
    return {"metrics": metrics, "analysis": stage_analysis(backtests), "doe": doe_summary(frames, status)}


def run_all(offline: bool = False, shock_override: str | None = None, evaluate: bool = True, stress: bool = True) -> dict:
    status = stage_doe(offline)
    raw, doe = stage_ingest(offline)
    daily, clean_report = stage_clean(raw)
    frames = stage_features(daily, doe)
    metrics, backtests = stage_evaluate(frames) if evaluate else (None, None)
    analysis = stage_analysis(backtests) if evaluate else None
    if evaluate:
        stage_doe_check(frames, backtests)
    forecasts = stage_train_predict(frames)
    advice = stage_advise(forecasts, shock_override=shock_override)
    stress_df = stage_stress(raw, doe) if stress else None
    return {
        "clean_report": clean_report,
        "frames": frames,
        "metrics": metrics,
        "analysis": analysis,
        "forecasts": forecasts,
        "advice": advice,
        "stress": stress_df,
        "doe": doe_summary(frames, status),
    }
