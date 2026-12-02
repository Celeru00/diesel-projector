import json

import pandas as pd

from fuelcast.application.explain import explain
from fuelcast.config import DB_PATH, FUEL
from fuelcast.infrastructure import database as db
from fuelcast.infrastructure.artifacts import model_path

REQUIRED = ("market_daily", "features_diesel", "forecasts", "advice")
OPTIONAL = ("backtest_diesel", "metrics", "baseline_comparison", "failure_breakdown", "failure_cases", "stress_tests", "doe_check")


def has_results() -> bool:
    return DB_PATH.exists() and set(REQUIRED) <= set(db.tables()) and model_path(FUEL).exists()


def _read(name: str, available: set[str], **kw) -> pd.DataFrame | None:
    return db.read_table(name, **kw) if name in available else None


def _advice(df: pd.DataFrame) -> list[dict]:
    return [{**r, "actions": json.loads(r["actions"]), "facts": json.loads(r["facts"]), "trace": json.loads(r["trace"])} for r in df.to_dict("records")]


def _doe_summary(features: pd.DataFrame) -> dict:
    weeks = features.index[features["target_source"] == "doe"]
    return {"weeks": len(weeks), "first": weeks.min() if len(weeks) else None, "last": weeks.max() if len(weeks) else None}


def load_dashboard() -> dict | None:
    if not has_results():
        return None
    available = set(db.tables())
    market = db.read_table("market_daily", parse_dates=["date"], index_col="date")
    features = db.read_table(f"features_{FUEL}", parse_dates=["effective_date", "asof"], index_col="effective_date")
    forecast = db.read_table("forecasts", parse_dates=["effective_date", "asof"]).iloc[0]
    backtest = _read(f"backtest_{FUEL}", available, parse_dates=["effective_date"])
    return {
        "market": market,
        "features": features,
        "forecast": forecast,
        "advice": _advice(db.read_table("advice")),
        "backtest": backtest,
        "metrics": _read("metrics", available),
        "baseline_comparison": _read("baseline_comparison", available),
        "failure_breakdown": _read("failure_breakdown", available),
        "failure_cases": _read("failure_cases", available, parse_dates=["effective_date"]),
        "stress": _read("stress_tests", available),
        "explain": explain(FUEL),
        "doe_check": _read("doe_check", available, parse_dates=["effective_date"]),
        "doe": _doe_summary(features),
    }
