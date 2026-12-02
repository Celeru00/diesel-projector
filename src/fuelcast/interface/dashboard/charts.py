import numpy as np
import pandas as pd
import plotly.graph_objects as go

from fuelcast.domain.features import pricing_window
from fuelcast.interface.labels import CONDITION_LABELS, FEATURE_LABELS, MODEL_LABELS, SCENARIO_LABELS, signed_peso

INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
SURFACE = "#ffffff"
HIKE = "#ec4647"
ROLLBACK = "#257de0"
FLAT = "#9c9c9c"
BAND = "rgba(37,125,224,0.16)"
SERIES = {"diesel": "#257de0", "brent": "#f47230", "usdphp": "#00b894"}
MODEL_COLORS = {"hybrid": "#257de0", "linreg": "#f47230", "knn": "#00b894", "persistence": "#9c9c9c", "majority": "#c2c2c2"}
SHORT_LABELS = {"hybrid": "Hybrid", "linreg": "Linear reg.", "knn": "k-NN", "persistence": "Persistence", "majority": "Majority"}
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"


def _layout(fig: go.Figure, height: int = 320, legend: bool = False, hovermode: str = "closest") -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=16, t=28, b=12),
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(family=FONT, size=13, color=INK_2),
        hovermode=hovermode,
        hoverlabel=dict(bgcolor=SURFACE, bordercolor=AXIS, font=dict(family=FONT, color=INK, size=13)),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(color=INK_2)),
        barcornerradius=4,
        bargap=0.25,
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, ticks="outside", tickcolor=AXIS, zeroline=False, automargin=True, title_font=dict(size=12, color=INK_2))
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, zeroline=False, linecolor=AXIS, tickfont=dict(color=INK_2), automargin=True, title_font=dict(size=12, color=INK_2))
    return fig


def sign_color(x: float) -> str:
    return HIKE if x > 0.05 else ROLLBACK if x < -0.05 else FLAT


def direction_word(x: float) -> str:
    return "Hike" if x > 0.05 else "Rollback" if x < -0.05 else "No change"


def adjustments_chart(features: pd.DataFrame, forecast: pd.Series, weeks: int = 26) -> go.Figure:
    hist = features["target"].dropna().iloc[-weeks:]
    official = (features["target_source"].reindex(hist.index) == "doe").to_numpy()
    labels = [d.strftime("%b %d").replace(" 0", " ") for d in hist.index]
    source = ["Official DOE figure" if o else "Our estimate from world prices" for o in official]
    fig = go.Figure()
    fig.add_bar(
        x=labels,
        y=hist.values,
        marker=dict(
            color=[sign_color(v) for v in hist.values],
            line=dict(color=SURFACE, width=2),
            pattern=dict(shape=["" if o else "/" for o in official], fgcolor=SURFACE, size=6, solidity=0.3),
        ),
        customdata=[[direction_word(v), signed_peso(v), d.strftime("%a, %b %d, %Y"), src] for v, d, src in zip(hist.values, hist.index, source, strict=True)],
        hovertemplate="%{customdata[2]}<br><b>%{customdata[0]} of %{customdata[1]} per liter</b><br>%{customdata[3]}<extra></extra>",
        name="Actual",
    )
    eff = pd.Timestamp(forecast["effective_date"])
    flabel = eff.strftime("%b %d").replace(" 0", " ") + " (forecast)"
    pred = float(forecast["pred"])
    fig.add_bar(
        x=[flabel],
        y=[pred],
        marker=dict(color=sign_color(pred), opacity=0.45, line=dict(color=sign_color(pred), width=2)),
        error_y=dict(type="data", symmetric=False, array=[forecast["high"] - pred], arrayminus=[pred - forecast["low"]], color=INK_2, thickness=1.5, width=6),
        customdata=[[direction_word(pred), signed_peso(pred), signed_peso(forecast["low"]), signed_peso(forecast["high"])]],
        hovertemplate="<b>Our forecast: %{customdata[0]} of %{customdata[1]} per liter</b><br>Likely between %{customdata[2]} and %{customdata[3]}<extra></extra>",
        name="Forecast",
    )
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    fig.update_yaxes(title_text="Change (₱ per liter)", tickprefix="₱")
    fig.update_xaxes(tickangle=-45, type="category")
    return _layout(fig, height=340)


def price_chart(market: pd.DataFrame, column: str, color: str, unit: str, start: pd.Timestamp, window: tuple | None = None) -> go.Figure:
    s = market.loc[market.index >= start, column]
    fig = go.Figure()
    if window is not None:
        note = dict(annotation_text="Decides next Tuesday's price", annotation_position="top left", annotation_font=dict(color=INK_2, size=11))
        fig.add_vrect(x0=window[0], x1=window[1], fillcolor=BAND, line_width=0, layer="below", **note)
    fig.add_scatter(x=s.index, y=s.values, mode="lines", line=dict(color=color, width=2), hovertemplate=f"%{{x|%a, %b %d, %Y}}<br><b>%{{y:,.2f}} {unit}</b><extra></extra>")
    fig.update_yaxes(title_text=unit)
    return _layout(fig, height=260, hovermode="x")


def indexed_chart(market: pd.DataFrame, start: pd.Timestamp) -> go.Figure:
    cols = {"diesel": ("mops_gasoil_php_l", "Diesel (₱/L)"), "brent": ("brent_usd_bbl", "Brent ($/bbl)"), "usdphp": ("usdphp", "USD/PHP")}
    m = market.loc[market.index >= start]
    fig = go.Figure()
    for key, (col, name) in cols.items():
        s = m[col] / m[col].iloc[0] * 100
        fig.add_scatter(x=s.index, y=s.values, mode="lines", name=name, line=dict(color=SERIES[key], width=2), hovertemplate=f"{name}: <b>%{{y:.1f}}</b><extra></extra>")
        fig.add_annotation(x=s.index[-1], y=s.iloc[-1], text=f"{name} {s.iloc[-1] - 100:+.1f}%", showarrow=False, xanchor="left", xshift=6, font=dict(color=INK, size=12))
    fig.add_hline(y=100, line=dict(color=AXIS, width=1, dash="dot"))
    fig.update_yaxes(title_text="Index (start = 100)")
    return _layout(fig, height=340, legend=True, hovermode="x unified").update_layout(margin=dict(r=150))


def blend_chart(e: dict) -> go.Figure:
    w = e["knn_weight"]
    names = [f"k-NN ({w:.0%} weight)", f"Linear regression ({1 - w:.0%})", "Hybrid forecast"]
    vals = [e["knn_pred"], e["linreg_pred"], e["pred"]]
    fig = go.Figure(
        go.Bar(
            y=names,
            x=vals,
            orientation="h",
            marker=dict(color=[MODEL_COLORS["knn"], MODEL_COLORS["linreg"], MODEL_COLORS["hybrid"]], line=dict(color=SURFACE, width=2)),
            text=[f"{signed_peso(v)}/L" for v in vals],
            textposition="auto",
            insidetextfont=dict(color=SURFACE, size=13),
            outsidetextfont=dict(color=INK, size=13),
            cliponaxis=False,
            hovertemplate="%{y}: <b>%{text}</b><extra></extra>",
        )
    )
    fig.add_vline(x=0, line=dict(color=AXIS, width=1))
    lo, hi = min(vals + [0]), max(vals + [0])
    pad = (hi - lo) * 0.25 + 0.3
    fig.update_xaxes(range=[lo - pad, hi + pad], tickprefix="₱", title_text="Forecast adjustment (₱/L)", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return _layout(fig, height=220)


def neighbors_chart(e: dict) -> go.Figure:
    n = e["neighbors"]
    weeks = pd.to_datetime(n["week"]).dt.strftime("%b %d '%y").str.replace(" 0", " ")
    fig = go.Figure(
        go.Bar(
            x=weeks,
            y=n["target"],
            marker=dict(color=[sign_color(v) for v in n["target"]], line=dict(color=SURFACE, width=2)),
            customdata=np.stack([n["distance"], n["implied_partial"]], axis=1),
            hovertemplate="Week of %{x}<br><b>Actual %{y:+.2f} ₱/L</b><br>Change so far: %{customdata[1]:+.2f} ₱/L<br>Distance: %{customdata[0]:.2f}<extra></extra>",
        )
    )
    note = dict(annotation_text=f"k-NN forecast {signed_peso(e['knn_pred'])}", annotation_position="bottom right", annotation_font=dict(color=INK, size=12))
    fig.add_hline(y=e["knn_pred"], line=dict(color=INK, width=1.5, dash="dash"), **note)
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    fig.update_xaxes(type="category", title_text="Similar past week (closest first)")
    fig.update_yaxes(title_text="Actual adjustment (₱/L)", tickprefix="₱")
    return _layout(fig, height=300)


def coefficients_chart(e: dict) -> go.Figure:
    c = e["coefficients"].iloc[::-1]
    names = [FEATURE_LABELS.get(k, (k,))[0] for k in c.index]
    fig = go.Figure(
        go.Bar(
            x=c.values,
            y=names,
            orientation="h",
            marker=dict(color=[HIKE if v > 0 else ROLLBACK for v in c.values], line=dict(color=SURFACE, width=2)),
            hovertemplate="%{y}<br><b>%{x:+.3f} ₱/L</b> per 1 std. dev.<extra></extra>",
        )
    )
    fig.add_vline(x=0, line=dict(color=AXIS, width=1))
    fig.update_xaxes(title_text="Effect on forecast (₱/L per standard deviation)", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return _layout(fig, height=360)


def metric_bars(metrics: pd.DataFrame, column: str, label: str, fmt: str) -> go.Figure:
    m = metrics[metrics["subset"] == "all"].copy()
    m["name"] = m["model"].map(SHORT_LABELS)
    text = [fmt.format(v) for v in m[column]]
    fig = go.Figure(
        go.Bar(
            x=m["name"],
            y=m[column],
            marker=dict(color=[MODEL_COLORS[k] for k in m["model"]], line=dict(color=SURFACE, width=2)),
            text=text,
            textposition="outside",
            textfont=dict(color=INK),
            cliponaxis=False,
            hovertemplate="%{x}<br><b>%{text}</b><extra></extra>",
        )
    )
    fig.update_yaxes(title_text=label, rangemode="tozero")
    fig.update_xaxes(type="category")
    return _layout(fig, height=300)


def backtest_chart(bt: pd.DataFrame, model: str, weeks: int) -> go.Figure:
    b = bt[bt["model"] == model].sort_values("effective_date").iloc[-weeks:]
    fig = go.Figure()
    fig.add_scatter(x=b["effective_date"], y=b["high"], mode="lines", line=dict(width=0), hoverinfo="skip", showlegend=False)
    fig.add_scatter(x=b["effective_date"], y=b["low"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor=BAND, name="Expected range", hoverinfo="skip")
    fig.add_scatter(
        x=b["effective_date"],
        y=b["pred"],
        mode="lines",
        name="What we predicted" if model == "hybrid" else f"Predicted by {MODEL_LABELS[model]}",
        line=dict(color=MODEL_COLORS[model] if model not in ("persistence", "majority") else INK_2, width=2),
        hovertemplate="Predicted: <b>%{y:+.2f} ₱/L</b><extra></extra>",
    )
    fig.add_scatter(
        x=b["effective_date"],
        y=b["actual"],
        mode="lines+markers",
        name="What actually happened",
        line=dict(color=INK, width=2),
        marker=dict(size=8, color=INK, line=dict(color=SURFACE, width=2)),
        hovertemplate="Actual: <b>%{y:+.2f} ₱/L</b><extra></extra>",
    )
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    fig.update_yaxes(title_text="Change (₱ per liter)", tickprefix="₱")
    fig.update_xaxes(hoverformat="%a, %b %d, %Y")
    return _layout(fig, height=360, legend=True, hovermode="x unified")


def failure_chart(fb: pd.DataFrame) -> go.Figure:
    f = fb[(fb["model"] == "hybrid") & (fb["condition"] != "all weeks")].copy()
    overall = fb[(fb["model"] == "hybrid") & (fb["condition"] == "all weeks")]["directional_accuracy"].iloc[0]
    f = f[f["condition"].str.endswith("=yes")].sort_values("directional_accuracy")
    names = [f"{CONDITION_LABELS.get(c, c)}   <b>{v:.0%}</b> · {n} wks" for c, v, n in zip(f["condition"], f["directional_accuracy"], f["n"], strict=True)]
    fig = go.Figure(
        go.Bar(
            x=f["directional_accuracy"],
            y=names,
            orientation="h",
            marker=dict(color=MODEL_COLORS["hybrid"], line=dict(color=SURFACE, width=2)),
            hovertemplate="%{y}<extra></extra>",
        )
    )
    note = dict(annotation_text=f"All weeks {overall:.0%}", annotation_position="top", annotation_font=dict(color=INK, size=12))
    fig.add_vline(x=overall, line=dict(color=INK, width=1.5, dash="dash"), **note)
    fig.update_xaxes(range=[0, 1], tickformat=".0%", title_text="Direction correct", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(showgrid=False)
    return _layout(fig, height=320)


def stress_chart(stress: pd.DataFrame) -> go.Figure:
    names = [SCENARIO_LABELS.get(s, s) for s in stress["scenario"]]
    fig = go.Figure(
        go.Bar(
            x=stress["pred"],
            y=names,
            orientation="h",
            marker=dict(color=[sign_color(v) for v in stress["pred"]], line=dict(color=SURFACE, width=2)),
            error_x=dict(type="data", symmetric=False, array=stress["high"] - stress["pred"], arrayminus=stress["pred"] - stress["low"], color=INK_2, thickness=1.5, width=5),
            customdata=np.stack([stress["low"], stress["high"]], axis=1),
            hovertemplate="%{y}<br><b>%{x:+.2f} ₱/L</b><br>Likely between %{customdata[0]:+.2f} and %{customdata[1]:+.2f}<extra></extra>",
        )
    )
    fig.add_vline(x=0, line=dict(color=AXIS, width=1))
    fig.update_xaxes(title_text="Forecast adjustment (₱/L)", tickprefix="₱", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return _layout(fig, height=300)


def doe_check_chart(check: pd.DataFrame) -> go.Figure:
    c = check.sort_values("effective_date")
    labels = [d.strftime("%b %d").replace(" 0", " ") for d in c["effective_date"]]
    fig = go.Figure()
    fig.add_bar(
        x=labels,
        y=c["doe"],
        name="DOE's official change",
        marker=dict(color=[sign_color(v) for v in c["doe"]], line=dict(color=SURFACE, width=2)),
        customdata=[[direction_word(v), signed_peso(v)] for v in c["doe"]],
        hovertemplate="DOE: <b>%{customdata[0]} of %{customdata[1]}</b> per liter<extra></extra>",
    )
    fig.add_scatter(
        x=labels,
        y=c["forecast"],
        mode="markers",
        name="Our forecast, made a week before",
        marker=dict(symbol="diamond", size=12, color=INK, line=dict(color=SURFACE, width=2)),
        customdata=[[signed_peso(v)] for v in c["forecast"]],
        hovertemplate="Our forecast: <b>%{customdata[0]}</b> per liter<extra></extra>",
    )
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    fig.update_yaxes(title_text="Change (₱ per liter)", tickprefix="₱")
    fig.update_xaxes(type="category", tickangle=-45)
    return _layout(fig, height=360, legend=True, hovermode="x unified")


def accuracy_chart(metrics: pd.DataFrame) -> go.Figure:
    m = metrics[metrics["subset"] == "all"].set_index("model")
    rows = [("hybrid", "Our forecast"), ("persistence", "Guess: same as last week"), ("majority", "Guess: always the usual direction")]
    names = [label for _, label in rows]
    vals = [float(m.loc[k, "directional_accuracy"]) * 10 for k, _ in rows]
    fig = go.Figure(
        go.Bar(
            x=vals,
            y=names,
            orientation="h",
            marker=dict(color=[MODEL_COLORS["hybrid"], MODEL_COLORS["persistence"], MODEL_COLORS["majority"]], line=dict(color=SURFACE, width=2)),
            text=[f"{v:.0f} out of 10 weeks" for v in vals],
            textposition="outside",
            textfont=dict(color=INK, size=13),
            cliponaxis=False,
            hovertemplate="%{y}: <b>right %{x:.1f} out of 10 weeks</b><extra></extra>",
        )
    )
    fig.update_xaxes(range=[0, 13], tickvals=[0, 2, 4, 6, 8, 10], title_text="Weeks where we got the direction (up or down) right, out of 10", showgrid=True, gridcolor=GRID)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return _layout(fig, height=220)


def pricing_week(forecast: pd.Series) -> tuple[pd.Timestamp, pd.Timestamp]:
    return pricing_window(pd.Timestamp(forecast["effective_date"]))
