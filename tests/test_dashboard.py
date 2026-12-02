import numpy as np
import pandas as pd
import plotly.graph_objects as go
import pytest
from conftest import make_bt

from fuelcast.application import dashboard as dash_data
from fuelcast.domain.advisor import RULES
from fuelcast.domain.analysis import failure_breakdown
from fuelcast.domain.cleaning import clean_market, normalize_units
from fuelcast.interface.dashboard import charts
from fuelcast.interface.dashboard.window import free_port
from fuelcast.interface.labels import RULE_HELP, rule_help


@pytest.fixture
def forecast():
    return pd.Series({"effective_date": pd.Timestamp("2025-06-03"), "pred": -1.2, "low": -2.0, "high": -0.4})


@pytest.fixture
def explain_result():
    return {
        "knn_pred": -0.8,
        "linreg_pred": -1.4,
        "pred": -1.2,
        "knn_weight": 0.3,
        "neighbors": pd.DataFrame({"week": ["2022-12-13", "2023-01-10"], "distance": [0.5, 0.9], "implied_partial": [-1.0, -0.6], "target": [-1.5, 0.4]}),
        "coefficients": pd.Series({"implied_partial": 1.8, "lag1": -0.2}),
    }


def test_adjustments_chart_shows_history_and_forecast(frames, forecast):
    fig = charts.adjustments_chart(frames["diesel"], forecast, weeks=10)
    assert isinstance(fig, go.Figure)
    assert len(fig.data[0].x) == 10
    assert fig.data[1].x[0].endswith("(forecast)")
    assert fig.data[1].y[0] == pytest.approx(-1.2)


def test_bar_colors_follow_direction():
    assert charts.sign_color(1.0) == charts.HIKE
    assert charts.sign_color(-1.0) == charts.ROLLBACK
    assert charts.sign_color(0.0) == charts.FLAT


def test_market_charts(raw):
    cleaned, _ = clean_market(raw)
    market = normalize_units(cleaned)
    start = market.index[-120]
    window = (market.index[-5], market.index[-1])
    line = charts.price_chart(market, "mops_gasoil_php_l", charts.SERIES["diesel"], "₱/L", start, window)
    assert len(line.data[0].x) == 120
    indexed = charts.indexed_chart(market, start)
    assert len(indexed.data) == 3
    assert all(tr.y[0] == pytest.approx(100) for tr in indexed.data)


def test_model_charts(explain_result):
    blend = charts.blend_chart(explain_result)
    assert list(blend.data[0].x) == [-0.8, -1.4, -1.2]
    assert "30%" in blend.data[0].y[0]
    assert len(charts.neighbors_chart(explain_result).data[0].x) == 2
    assert len(charts.coefficients_chart(explain_result).data[0].x) == 2


def test_evaluation_charts():
    actual = np.tile([1.0, -1.0, 0.5, -0.5], 10)
    bt = make_bt(actual, {"hybrid": actual * 0.9, "persistence": np.roll(actual, 1)})
    fig = charts.backtest_chart(bt, "hybrid", weeks=12)
    assert len(fig.data[-1].x) == 12
    fb = failure_breakdown(bt, models=("hybrid",))
    assert len(charts.failure_chart(fb).data[0].y) > 0
    metrics = pd.DataFrame({"subset": "all", "model": ["hybrid", "persistence"], "directional_accuracy": [0.8, 0.5]})
    bars = charts.metric_bars(metrics, "directional_accuracy", "Direction correct", "{:.1%}")
    assert list(bars.data[0].x) == ["Hybrid", "Persistence"]


def test_doe_check_chart():
    check = pd.DataFrame({"effective_date": pd.to_datetime(["2026-11-17", "2026-11-24"]), "doe": [-3.8, -2.6], "estimate": [-3.05, -3.4], "forecast": [-4.0, -0.75]})
    fig = charts.doe_check_chart(check)
    assert list(fig.data[0].y) == [-3.8, -2.6]
    assert list(fig.data[1].y) == [-4.0, -0.75]


def test_history_chart_marks_estimated_weeks(frames, forecast):
    frame = frames["diesel"].copy()
    frame.loc[frame["target"].dropna().index[-3:], "target_source"] = "doe"
    shapes = list(charts.adjustments_chart(frame, forecast, weeks=6).data[0].marker.pattern.shape)
    assert shapes == ["/", "/", "/", "", "", ""]


def test_stress_chart():
    stress = pd.DataFrame({"scenario": ["baseline", "brent_spike_15"], "pred": [-1.0, 2.0], "low": [-1.5, 1.0], "high": [-0.5, 3.0]})
    fig = charts.stress_chart(stress)
    assert list(fig.data[0].marker.color) == [charts.ROLLBACK, charts.HIKE]


def test_every_rule_has_a_plain_language_description():
    for rule in RULES:
        text = rule_help(rule.name)
        assert text and text != rule.name
    assert set(RULE_HELP) <= {r.name.rsplit("-", 1)[0] if r.name[-1].isdigit() else r.name for r in RULES}


def test_dashboard_data_is_none_without_results(tmp_path, monkeypatch):
    monkeypatch.setattr(dash_data, "DB_PATH", tmp_path / "missing.db")
    assert dash_data.has_results() is False
    assert dash_data.load_dashboard() is None


def test_free_port_is_usable():
    port = free_port()
    assert 1024 < port < 65536
