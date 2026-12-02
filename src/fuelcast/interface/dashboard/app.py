from dataclasses import asdict
from html import escape

import pandas as pd
import streamlit as st

from fuelcast.application import pipeline
from fuelcast.application.dashboard import load_dashboard
from fuelcast.domain.advisor import PERSONAS, advise
from fuelcast.domain.features import direction
from fuelcast.interface.dashboard import charts
from fuelcast.interface.labels import (
    BASELINES,
    CONDITION_LABELS,
    FEATURE_LABELS,
    MODEL_LABELS,
    conf_text,
    date_text,
    pct,
    peso,
    pvalue,
    rule_help,
    rule_name,
    signed_pct,
)

PLOT_CONFIG = {"displaylogo": False, "displayModeBar": False}
RANGES = {"1 month": 31, "3 months": 92, "1 year": 365, "All": None}
PERSONA_CHOICES = {"motorist": "🚗 Private car or motorcycle", "tricycle": "🛺 Tricycle driver", "fleet": "🚚 Fleet or delivery business"}
DECISIONS = {
    "buy_before": ("Fill up before Tuesday", "hike"),
    "wait": ("Wait until Tuesday to fill up", "rollback"),
    "normal": ("Buy fuel as usual", "flat"),
    "shock_partial_topup": ("Buy only part of what you need now", "shock"),
    "shock_buy_as_needed": ("Buy only what you need, day by day", "shock"),
}
PLAIN_SCENARIOS = {
    "baseline": "Nothing unusual (real prices)",
    "brent_spike_15": "World oil price jumps 15%",
    "brent_crash_20": "World oil price falls 20%",
    "peso_slide_4": "Peso weakens by 4%",
    "diesel_squeeze": "Only diesel prices jump 18%",
}
SURENESS = {"Very sure": 0.9, "Fairly sure": 0.65, "Not sure": 0.45}

CSS = """
<style>
.block-container {padding-top: 2.2rem; max-width: 1280px;}
div.card {border-radius: 14px; padding: 22px 26px; background: #ffffff; border: 1px solid rgba(11,11,11,0.10); margin-bottom: 12px;}
div.card p.eyebrow {font-size: 0.85rem !important; color: #666666; text-transform: uppercase; letter-spacing: .06em; margin: 0 !important;}
div.card p.answer {font-size: 2rem !important; font-weight: 700; line-height: 1.25 !important; color: #191919; margin: 8px 0 10px 0 !important;}
div.card p.answer span.hike {color: #c62a2b;}
div.card p.answer span.rollback {color: #1b64be;}
div.card p.answer span.flat {color: #444444;}
div.card p.sub {color: #444444; font-size: 1.1rem !important; margin: 4px 0 !important;}
div.card p.sub b {color: #191919;}
div.card span.pill {display: inline-block; padding: 4px 12px; border-radius: 999px; font-size: 0.9rem; font-weight: 600; margin-top: 10px;}
div.card span.pill.shock {background: #fff1d6; color: #8a5a00;}
div.card p.decision {font-size: 1.7rem !important; font-weight: 700; color: #191919; margin: 6px 0 8px 0 !important; line-height: 1.25 !important;}
div.card p.decision.hike {color: #c62a2b;}
div.card p.decision.rollback {color: #1b64be;}
div.card p.decision.shock {color: #8a5a00;}
div.card p.money {font-size: 1.1rem !important; color: #333333; margin: 2px 0 10px 0 !important;}
div.card ul {padding-left: 20px; margin: 8px 0 0 0;}
div.card li {margin-bottom: 6px; color: #333333; font-size: 1rem;}
</style>
"""


@st.cache_data(show_spinner=False)
def _load():
    return load_dashboard()


def _kind(x: float) -> str:
    return "hike" if x > 0.05 else "rollback" if x < -0.05 else "flat"


def _likelihood(conf: float) -> str:
    return "Very likely" if conf >= 0.75 else "Likely" if conf >= 0.55 else "Not certain"


def _money(x: float) -> str:
    return f"₱{abs(x):,.2f}"


def _change_words(x: float) -> str:
    return f"an increase of {_money(x)}" if x > 0.05 else f"a drop of {_money(x)}" if x < -0.05 else "no real change"


def _range_words(low: float, high: float) -> str:
    if low > 0:
        return f"an increase of {_money(low)} to {_money(high)}"
    if high < 0:
        return f"a drop of {_money(high)} to {_money(low)}"
    return f"anywhere from a drop of {_money(low)} to an increase of {_money(high)}"


def _headline_html(pred: float, effective) -> str:
    kind = _kind(pred)
    day = date_text(effective)
    if kind == "flat":
        return f'Diesel will likely <span class="flat">stay about the same</span> on {day}.'
    verb = "go UP" if kind == "hike" else "go DOWN"
    return f'Diesel will likely <span class="{kind}">{verb} by about {_money(pred)} per liter</span> on {day}.'


def _shock(f: pd.Series) -> str | None:
    return f["shock_reason"] if isinstance(f["shock_reason"], str) and f["shock_reason"] else None


def _run(offline: bool) -> None:
    label = "Updating with the saved prices…" if offline else "Getting the latest prices and updating the forecast…"
    with st.status(label, expanded=False) as status:
        try:
            pipeline.run_all(offline=offline)
        except Exception as e:
            status.update(label="Update failed. Check your internet connection and try again.", state="error")
            st.caption(f"{type(e).__name__}: {e}")
            return
        status.update(label="Updated", state="complete")
    st.cache_data.clear()
    st.rerun()


def sidebar(d: dict | None) -> None:
    with st.sidebar:
        st.markdown("### ⛽ Diesel Price Forecast")
        st.caption("Know next Tuesday's diesel price change a week ahead, and what to do about it.")
        if d is not None:
            f = d["forecast"]
            st.markdown(f"**Next price change:** {date_text(f['effective_date'])}  \n**Prices last updated:** {date_text(d['market'].index.max())}")
            if d["doe"]["weeks"]:
                st.markdown(f"**Latest DOE announcement used:** {date_text(d['doe']['last'])}")
        if st.button("Get the latest prices", type="primary", width="stretch", help="Downloads world prices and DOE's latest weekly announcements, then updates the forecast"):
            _run(offline=False)
        with st.expander("No internet?"):
            st.caption("Update the forecast using the prices already saved on this computer.")
            if st.button("Update without internet", width="stretch"):
                _run(offline=True)
        st.divider()
        st.caption("Fuel prices in the Philippines change every Tuesday at 6:00 AM. This is a forecast, not a guarantee. Always check the official DOE announcement, usually released on Monday.")


def forecast_card(f: pd.Series) -> None:
    shock = _shock(f)
    warning = f'<span class="pill shock">⚠ Unusual market week: {escape(shock)}</span>' if shock else ""
    st.markdown(
        f"""
<div class="card">
  <p class="eyebrow">Next week's diesel price</p>
  <p class="answer">{_headline_html(f["pred"], f["effective_date"])}</p>
  <p class="sub">The change will most likely be <b>{_range_words(f["low"], f["high"])}</b> per liter.</p>
  <p class="sub">How sure are we? <b>{_likelihood(f["confidence"])}</b></p>
  {warning}
</div>
""",
        unsafe_allow_html=True,
    )


def advice_card(a: dict, liters: float) -> None:
    facts = a["facts"]
    decision, kind = DECISIONS.get(facts.get("timing"), ("Buy fuel as usual", "flat"))
    impact = facts["pred"] * liters
    if abs(impact) < 0.5:
        money = "Your fuel cost should stay about the same this week."
    elif impact > 0:
        money = f"If prices go up as expected, your {liters:,.0f} liters a week will cost about <b>{_money(impact)} more</b>."
    else:
        money = f"If prices go down as expected, you could save about <b>{_money(impact)}</b> on your {liters:,.0f} liters a week."
    items = "".join(f"<li>{escape(x)}</li>" for x in a["actions"])
    st.markdown(
        f"""
<div class="card">
  <p class="eyebrow">What you should do</p>
  <p class="decision {kind}">{escape(decision)}</p>
  <p class="money">{money}</p>
  <ul>{items}</ul>
</div>
""",
        unsafe_allow_html=True,
    )


def why_list(trace: list[str]) -> None:
    steps = [rule_help(r) for r in trace]
    st.markdown("<div class='why'><ol>" + "".join(f"<li>{escape(s)}</li>" for s in steps) + "</ol></div>", unsafe_allow_html=True)


def _arrow(x: float) -> str:
    return "went up" if x > 0.05 else "went down" if x < -0.05 else "stayed about the same"


def conditions(d: dict) -> None:
    e = d["explain"]
    c = e["current"]
    n = e["neighbors"]
    down = int((n["target"] < -0.05).sum())
    up = int((n["target"] > 0.05).sum())
    total = len(n)
    if down >= up:
        similar = f"In <b>{down} of the {total}</b> past weeks that looked most like this one, diesel prices went down the following Tuesday."
    else:
        similar = f"In <b>{up} of the {total}</b> past weeks that looked most like this one, diesel prices went up the following Tuesday."
    peso_move = "weakened" if c["fx_trend5_pct"] > 0.05 else "strengthened" if c["fx_trend5_pct"] < -0.05 else "held steady"
    st.markdown(f"Up to {date_text(e['asof'])}, the day we made this forecast:")
    lines = [
        f"World diesel prices {_arrow(c['bench_trend5_pct'])}: {signed_pct(c['bench_trend5_pct'])} over the last 5 trading days.",
        f"So far this week, world diesel is {_money(c['implied_partial'])} per liter {'higher' if c['implied_partial'] > 0 else 'lower'} than last week's average."
        " This matters most for next Tuesday's price.",
        f"World crude oil (Brent) {_arrow(c['brent_trend5_pct'])}: {signed_pct(c['brent_trend5_pct'])} over the last 5 trading days.",
        f"The peso {peso_move} against the dollar ({signed_pct(c['fx_trend5_pct'])}). A weaker peso makes fuel imports cost more.",
        f"Last week's change was {_change_words(c['lag1'])} per liter.",
        similar,
    ]
    st.markdown("<ul>" + "".join(f"<li>{x}</li>" for x in lines) + "</ul>", unsafe_allow_html=True)


def tab_this_week(d: dict) -> None:
    f = d["forecast"]
    forecast_card(f)
    st.markdown("#### What this means for you")
    left, right = st.columns([2, 3], gap="large")
    with left:
        persona = st.radio("I use diesel for my…", list(PERSONA_CHOICES), format_func=PERSONA_CHOICES.get, key="tw_persona")
        default = float(PERSONAS[persona]["liters_per_week"])
        liters = st.number_input("Liters of diesel I use in a week", 1.0, 100000.0, default, step=5.0, format="%.0f", key=f"tw_liters_{persona}")
    pred = {**f.to_dict(), "models_agree": bool(f["models_agree"])}
    a = asdict(advise(pred, persona, liters_per_week=liters, shock_reason=_shock(f)))
    with right:
        advice_card(a, liters)
        with st.expander("Why do we suggest this?"):
            why_list(a["trace"])
    st.markdown("#### Why we expect this")
    conditions(d)


def _tile(col, label: str, fmt: str, column: str, last: pd.Series, prev: pd.Series, spark: pd.DataFrame, meaning: str) -> None:
    change = (last[column] / prev[column] - 1) * 100
    col.metric(label, fmt.format(last[column]), f"{change:+.1f}% in 5 days", delta_color="inverse", border=True, chart_data=spark[column].round(3).tolist(), help=meaning)


def tab_prices(d: dict) -> None:
    market = d["market"]
    st.markdown("#### What drives pump prices")
    st.caption("DOE sets each Tuesday's change based on world fuel prices and the peso–dollar rate from the week before. When these go up, pump prices usually follow a week later.")
    last, prev = market.iloc[-1], market.iloc[-6] if len(market) > 6 else market.iloc[0]
    spark = market.iloc[-60:]
    c1, c2, c3 = st.columns(3)
    _tile(c1, "World diesel price", "₱{:.2f}/L", "mops_gasoil_php_l", last, prev, spark, "The price of diesel on the world market, converted to pesos per liter")
    _tile(c2, "World crude oil (Brent)", "${:.2f}/barrel", "brent_usd_bbl", last, prev, spark, "The main world oil price, in US dollars per barrel")
    _tile(c3, "Peso–dollar rate", "₱{:.2f} per $1", "usdphp", last, prev, spark, "How many pesos one US dollar costs. Higher means a weaker peso.")
    choice = st.segmented_control("Show the last", list(RANGES), default="3 months", key="range") or "3 months"
    days = RANGES[choice]
    start = market.index.min() if days is None else market.index.max() - pd.Timedelta(days=days)
    window = charts.pricing_week(d["forecast"])
    st.markdown("##### World diesel price (pesos per liter)")
    st.caption("This matters most. The shaded days decide next Tuesday's price change.")
    st.plotly_chart(charts.price_chart(market, "mops_gasoil_php_l", charts.SERIES["diesel"], "₱/L", start, window), theme=None, config=PLOT_CONFIG)
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### World crude oil (US dollars per barrel)")
        st.plotly_chart(charts.price_chart(market, "brent_usd_bbl", charts.SERIES["brent"], "$/barrel", start), theme=None, config=PLOT_CONFIG)
    with b:
        st.markdown("##### Peso–dollar rate")
        st.plotly_chart(charts.price_chart(market, "usdphp", charts.SERIES["usdphp"], "₱ per $1", start), theme=None, config=PLOT_CONFIG)


def doe_check_section(d: dict) -> None:
    c = d["doe_check"]
    if c is None or c.empty:
        return
    c = c.dropna(subset=["doe", "forecast"])
    if c.empty:
        return
    right = int((direction(c["doe"].to_numpy()) == direction(c["forecast"].to_numpy())).sum())
    off = (c["forecast"] - c["doe"]).abs().mean()
    st.markdown("#### Checked against DOE's official announcements")
    st.caption("DOE publishes the official price change every week. Here is how our forecasts, each made a week before, compare with what DOE actually announced.")
    a, b = st.columns(2)
    a.metric("Direction (up or down) right", f"{right} of {len(c)} weeks", border=True)
    b.metric("Off by, on average", f"{_money(off)} per liter", border=True)
    st.plotly_chart(charts.doe_check_chart(c), theme=None, config=PLOT_CONFIG)


def tab_history(d: dict) -> None:
    f = d["forecast"]
    st.markdown("#### Diesel price changes in the past 6 months")
    note = " Solid bars are DOE's official figures. Striped bars are our estimates from world prices, for weeks before we had DOE's records." if d["doe"]["weeks"] else ""
    st.caption("Each bar is one Tuesday. Red bars are price hikes, blue bars are rollbacks. The faded bar at the end is our forecast for next Tuesday." + note)
    st.plotly_chart(charts.adjustments_chart(d["features"], f), theme=None, config=PLOT_CONFIG)
    doe_check_section(d)
    if d["metrics"] is None or d["backtest"] is None:
        return
    st.markdown("#### How often are our forecasts right?")
    st.caption(
        "We tested the forecast on every week since 2020, using only the information that was available at the time. Here is how often it got the direction right, compared with two simple guesses."
    )
    st.plotly_chart(charts.accuracy_chart(d["metrics"]), theme=None, config=PLOT_CONFIG)
    h = d["metrics"][(d["metrics"]["subset"] == "all") & (d["metrics"]["model"] == "hybrid")].iloc[0]
    st.markdown(f"On average, our forecast was off by about **{_money(h['mae'])} per liter**.")
    st.markdown("#### Our forecasts vs what actually happened")
    st.caption("The last 6 months. The closer the two lines, the better the forecast.")
    st.plotly_chart(charts.backtest_chart(d["backtest"], "hybrid", 26), theme=None, config=PLOT_CONFIG)
    st.info("Our forecast is made a week ahead, so it can miss when world prices suddenly turn around in the middle of the week.", icon="ℹ️")


def tab_what_if(d: dict) -> None:
    f = d["forecast"]
    st.markdown("#### Try a different situation")
    st.caption("See how the advice would change if the forecast were different.")
    left, right = st.columns([2, 3], gap="large")
    with left:
        persona = st.radio("I use diesel for my…", list(PERSONA_CHOICES), format_func=PERSONA_CHOICES.get, key="wi_persona")
        liters = float(PERSONAS[persona]["liters_per_week"])
        start = float(min(max(round(float(f["pred"]) * 20) / 20, -5.0), 5.0))
        pred = st.slider("Price change next Tuesday (₱ per liter)", -5.0, 5.0, start, 0.05, key="wi_pred", help="Below zero is a rollback, above zero is a hike")
        sure = st.radio("How sure is the forecast?", list(SURENESS), index=0, horizontal=True, key="wi_sure")
        crisis = st.toggle("World crisis affecting oil (e.g. war)", value=False, key="wi_shock")
    conf = SURENESS[sure]
    spread = {"Very sure": 0.5, "Fairly sure": 1.0, "Not sure": 1.5}[sure]
    direction = "up" if pred > 0.05 else "down" if pred < -0.05 else "flat"
    a = asdict(
        advise(
            {"pred": pred, "low": pred - spread, "high": pred + spread, "confidence": conf, "direction": direction, "models_agree": True},
            persona,
            shock_reason="world crisis affecting oil" if crisis else None,
        )
    )
    with right:
        advice_card(a, liters)
        st.markdown("##### How we decided")
        why_list(a["trace"])

    s = d["stress"]
    if s is None:
        return
    st.markdown("#### What if world prices suddenly changed this week?")
    st.caption("We changed the last 5 days of real prices and ran the whole forecast again. Advice shown is for a fleet or delivery business.")
    rows = []
    for r in s.itertuples(index=False):
        decision = DECISIONS.get(r.timing, (r.timing, ""))[0]
        rows.append({"If this happened…": PLAIN_SCENARIOS.get(r.scenario, r.scenario), "Next Tuesday's price change": _change_words(r.pred).capitalize() + " per liter", "What to do": decision})
    st.dataframe(pd.DataFrame(rows), hide_index=True)


def _metrics_frame(m: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "Model": m["model"].map(MODEL_LABELS),
            "Directional accuracy": m["directional_accuracy"].map(pct),
            "Precision": m["macro_precision"].map(lambda x: f"{x:.2f}"),
            "Recall": m["macro_recall"].map(lambda x: f"{x:.2f}"),
            "MAE (₱/L)": m["mae"].map(lambda x: f"{x:.2f}"),
            "RMSE (₱/L)": m["rmse"].map(lambda x: f"{x:.2f}"),
        }
    )


def tab_technical(d: dict) -> None:
    st.markdown("#### Technical details")
    st.caption("For our teachers and anyone curious about how the forecast works. Regular users can skip this tab.")
    doe = d["doe"]
    if doe["weeks"]:
        st.info(
            f"{doe['weeks']} weeks ({date_text(doe['first'])} to {date_text(doe['last'])}) use official DOE adjustments, read from DOE's weekly Oil Monitor reports."
            " Earlier weeks use adjustments estimated from market prices, so the all-weeks accuracy below is likely higher than it would be against official figures."
            " The table scored on official DOE weeks only is the fairest measure.",
            icon="ℹ️",
        )
    else:
        st.warning(
            "We don't have DOE's official price history yet, so the model is trained and tested on adjustments estimated from market prices."
            " The accuracy below is likely higher than it would be against the official figures.",
            icon="⚠️",
        )
    f = d["forecast"]
    e = d["explain"]
    st.markdown("##### Forecast")
    st.markdown(
        f"{peso(f['pred'])}/L for {date_text(f['effective_date'])} (80% range {peso(f['low'])} to {peso(f['high'])}, confidence {conf_text(f['confidence'])}), "
        f"made {date_text(f['asof'])} from {int(f['n_train'])} past weeks."
    )
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown("##### How k-NN and linear regression are combined")
        st.caption("Weights come from each model's error on the last 26 training weeks.")
        st.plotly_chart(charts.blend_chart(e), theme=None, config=PLOT_CONFIG)
    with b:
        st.markdown("##### Model inputs on the forecast day")
        rows = [{"Input": FEATURE_LABELS.get(k, (k, ""))[0], "Value": f"{v:+.2f}" if k != "brent_vol20" else f"{v:.2f}", "Unit": FEATURE_LABELS.get(k, ("", ""))[1]} for k, v in e["current"].items()]
        st.dataframe(pd.DataFrame(rows), hide_index=True, height=250)
    a, b = st.columns(2, gap="large")
    with a:
        st.markdown(f"##### k-NN: the {len(e['neighbors'])} most similar past weeks")
        st.plotly_chart(charts.neighbors_chart(e), theme=None, config=PLOT_CONFIG)
    with b:
        st.markdown("##### Linear regression coefficients (standardized)")
        st.plotly_chart(charts.coefficients_chart(e), theme=None, config=PLOT_CONFIG)
    if d["metrics"] is None:
        return
    m = d["metrics"]
    allw = m[m["subset"] == "all"]
    st.markdown(f"##### Walk-forward evaluation ({int(allw['n'].iloc[0])} weeks) vs the proposal's baselines")
    st.dataframe(_metrics_frame(allw), hide_index=True)
    official = m[m["subset"] == "doe"]
    if not official.empty:
        st.markdown(f"##### Scored against official DOE figures only ({int(official['n'].iloc[0])} weeks)")
        st.dataframe(_metrics_frame(official), hide_index=True)
    c = d["doe_check"]
    if c is not None and not c.empty:
        with st.expander("Official DOE figures vs our estimated targets and forecasts"):
            gap = (c["estimate"] - c["doe"]).abs().mean()
            st.caption(f"Our estimate from world prices was off from DOE's official figure by ₱{gap:.2f}/L on average.")
            st.dataframe(
                pd.DataFrame(
                    {
                        "Effective": c["effective_date"].dt.strftime("%Y-%m-%d"),
                        "DOE official": c["doe"].map(peso),
                        "Our estimate": c["estimate"].map(peso),
                        "Hybrid forecast": c["forecast"].map(peso),
                    }
                ),
                hide_index=True,
            )
    bc = d["baseline_comparison"]
    bc = bc[~bc["model"].isin(BASELINES)]
    st.caption(
        "Hybrid vs baselines: "
        + "; ".join(
            f"vs {MODEL_LABELS[r.baseline].replace('Baseline: ', '')}, {pct(r.mae_skill, 0)} lower MAE (Diebold–Mariano p {pvalue(r.dm_pvalue)}, McNemar p {pvalue(r.mcnemar_pvalue)})"
            for r in bc[bc["model"] == "hybrid"].itertuples(index=False)
        )
    )
    st.markdown("##### Failure analysis: direction accuracy by condition (hybrid)")
    st.plotly_chart(charts.failure_chart(d["failure_breakdown"]), theme=None, config=PLOT_CONFIG)
    with st.expander("Worst failure weeks"):
        fc = d["failure_cases"]
        st.dataframe(
            pd.DataFrame(
                {
                    "Week": fc["effective_date"].dt.strftime("%Y-%m-%d"),
                    "Actual": fc["actual"].map(peso),
                    "Forecast": fc["pred"].map(peso),
                    "Confidence": fc["confidence"].map(conf_text),
                    "Likely cause": fc["likely_cause"],
                }
            ),
            hide_index=True,
        )
    with st.expander("Expert system rules fired this week (fleet)"):
        fleet = next((x for x in d["advice"] if x["persona"] == "fleet"), None)
        if fleet:
            st.dataframe(pd.DataFrame([{"Step": i, "Rule": rule_name(r), "Meaning": rule_help(r)} for i, r in enumerate(fleet["trace"], 1)]), hide_index=True)
    with st.expander("Failure conditions (table)"):
        fb = d["failure_breakdown"]
        fb = fb[fb["model"] == "hybrid"]
        st.dataframe(
            pd.DataFrame(
                {
                    "Condition": fb["condition"].map(lambda c: CONDITION_LABELS.get(c, c)),
                    "Weeks": fb["n"],
                    "Direction correct": fb["directional_accuracy"].map(pct),
                    "MAE (₱/L)": fb["mae"].map(lambda x: f"{x:.2f}"),
                }
            ),
            hide_index=True,
        )


def main() -> None:
    st.set_page_config(page_title="Diesel Price Forecast", page_icon="⛽", layout="wide", initial_sidebar_state="expanded")
    st.markdown(CSS, unsafe_allow_html=True)
    d = _load()
    sidebar(d)
    if d is None:
        st.title("Diesel Price Forecast")
        st.info("There's no forecast yet. Click **Get the latest prices** on the left to make the first one. This needs an internet connection.")
        return
    tabs = st.tabs(["This week", "Price trends", "Past weeks", "What if?", "Technical details"])
    with tabs[0]:
        tab_this_week(d)
    with tabs[1]:
        tab_prices(d)
    with tabs[2]:
        tab_history(d)
    with tabs[3]:
        tab_what_if(d)
    with tabs[4]:
        tab_technical(d)


main()
