import re

import pandas as pd

from fuelcast.config import ASOF_DAY
from fuelcast.domain.advisor import signed_peso

MODEL_LABELS = {
    "hybrid": "Hybrid (k-NN + LR)",
    "linreg": "Linear regression",
    "knn": "k-NN",
    "persistence": "Baseline: persistence",
    "majority": "Baseline: majority class",
}
BASELINES = {"persistence", "majority"}

TIMING_LABELS = {
    "buy_before": "Buy before Tuesday",
    "wait": "Wait for the rollback",
    "normal": "Buy as usual",
    "shock_partial_topup": "Partial top-up only (shock)",
    "shock_buy_as_needed": "Buy only as needed (shock)",
}

SCENARIO_LABELS = {
    "baseline": "Actual market (no change)",
    "brent_spike_15": "Brent +15% over 5 days",
    "brent_crash_20": "Brent −20% over 5 days",
    "peso_slide_4": "Peso weakens 4%",
    "diesel_squeeze": "Diesel-only spike (+18%)",
}

CONDITION_LABELS = {
    "all weeks": "All weeks",
    "shock=yes": "Shock weeks",
    "shock=no": "Normal weeks",
    "turning_point=yes": "Direction changed from last week",
    "turning_point=no": "Same direction as last week",
    "near_flat=yes": "Near-flat moves (≤ ₱0.25)",
    "near_flat=no": "Clear moves (> ₱0.25)",
    "large_move=yes": "Large moves (≥ ₱1.50)",
    "large_move=no": "Small or moderate moves",
    "high_confidence=yes": "High-confidence forecasts (≥ 75%)",
    "high_confidence=no": "Lower-confidence forecasts",
    "late_reversal=yes": f"Prices reversed after {ASOF_DAY}",
    "late_reversal=no": "No late reversal",
}

FEATURE_LABELS = {
    "implied_partial": ("Price change so far this week", "₱/L"),
    "bench_trend5_pct": ("Diesel benchmark, 5-day trend", "%"),
    "brent_trend5_pct": ("Brent crude, 5-day trend", "%"),
    "brent_slope5": ("Brent crude, 5-day slope", "$/day"),
    "fx_trend5_pct": ("USD/PHP, 5-day trend", "%"),
    "brent_vol20": ("Brent 20-day volatility", "%/yr"),
    "bench_vs_ma20_pct": ("Diesel vs its 20-day average", "%"),
    "lag1": ("Adjustment 1 week ago", "₱/L"),
    "lag2": ("Adjustment 2 weeks ago", "₱/L"),
    "lag3": ("Adjustment 3 weeks ago", "₱/L"),
}

DIRECTION_STYLE = {"up": ("▲ PRICE HIKE", "bold red"), "down": ("▼ ROLLBACK", "bold green"), "flat": ("■ NO CHANGE", "bold yellow")}


def pct(x: float, digits: int = 1) -> str:
    return "—" if pd.isna(x) else f"{x * 100:.{digits}f}%"


def peso(x: float) -> str:
    return "—" if pd.isna(x) else signed_peso(x)


def signed(x: float, digits: int = 2) -> str:
    return f"{'+' if x > 0 else '−' if x < 0 else '±'}{abs(x):.{digits}f}"


def signed_pct(x: float) -> str:
    return "—" if pd.isna(x) else f"{'+' if x > 0 else '−' if x < 0 else '±'}{abs(x):.1f}%"


def conf_text(c: float) -> str:
    return ">99%" if c >= 0.995 else f"{c * 100:.0f}%"


def pvalue(p: float) -> str:
    return "—" if pd.isna(p) else "< 0.001" if p < 0.001 else f"{p:.3f}"


def date_text(d) -> str:
    return pd.Timestamp(d).strftime("%a, %b %d, %Y").replace(" 0", " ")


def rule_name(name: str) -> str:
    return re.sub(r"-\d+$", "", name)


PERSONA_WORDS = {"motorist": "private motorist", "tricycle": "tricycle driver", "fleet": "fleet operator"}

RULE_HELP = {
    "classify-confidence-high": "The forecast is very likely to be right",
    "classify-confidence-medium": "The forecast is fairly likely to be right",
    "classify-confidence-low": "The forecast is uncertain",
    "classify-size-small": "The change is small (under ₱0.50 per liter)",
    "classify-size-moderate": "The change is moderate (₱0.50 to ₱1.50 per liter)",
    "classify-size-large": "The change is large (₱1.50 per liter or more)",
    "model-disagreement": "Our two forecasting methods disagree, so we trust the forecast less",
    "shock-override": "It is an unusual market week, so we play it safe",
    "compute-impact": "We work out how much money this means for your weekly fuel use",
    "signal-strong": "The change is clear enough to plan around",
    "signal-weak": "The change is too small or too uncertain to plan around",
    "timing-buy-before": "Prices will likely go up, so buy before Tuesday",
    "timing-wait": "Prices will likely go down, so wait until Tuesday",
    "timing-normal": "No need to change your routine, so buy as usual",
    "timing-shock-up": "Prices may jump, so buy only part of what you need now",
    "timing-shock-down": "Prices may drop but are unstable, so buy only what you need",
    "fleet-shock-surcharge": "For fleets: protect your margins with fuel surcharges",
    "all-low-confidence": "We add a warning that the forecast is uncertain",
    "all-large-move": "We point out that this change is bigger than usual",
    "emit-headline": "We write the summary",
}


def rule_help(name: str) -> str:
    base = rule_name(name)
    if base in RULE_HELP:
        return RULE_HELP[base]
    persona, _, timing = base.partition("-")
    return f"We word the advice for a {PERSONA_WORDS.get(persona, persona)}"
