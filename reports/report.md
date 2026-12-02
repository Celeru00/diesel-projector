# Diesel Price Adjustment Forecast — Tue, Dec 8, 2026

_Generated December 02, 2026 21:38_

> ⚠ **Data note:** no official DOE history was supplied. The model is trained and scored on **estimated** adjustments computed from market prices, so accuracy figures are optimistic.

## Forecast

|  |  |
| --- | --- |
| Effective | Tue, Dec 8, 2026, 6:00 AM |
| Forecast | **▲ PRICE HIKE +₱0.40 per liter** |
| 80% range | −₱1.15 to +₱1.95 per liter |
| Confidence | 62% |
| k-NN / linear regression | +₱1.20 / +₱0.20 (agree) |
| Shock check | Normal week (Brent +3.7% over 5 days) |
| Forecast made | Tue, Dec 1, 2026 (runs every Tuesday, one week ahead) |
| Based on | 457 past weeks |

## Advice

### Private motorist (40 L/week)

**Diesel: price hike of about +₱0.40/L expected (range −₱1.15 to +₱1.95; medium confidence)**

Decision: **Buy before Tuesday**

- Fill up before Tuesday 6:00 AM. A full 40 L of fuel will cost about ₱16.00 more after the hike.

<sub>Reasoning: classify-confidence-medium → classify-size-small → compute-impact → signal-strong → timing-buy-before → motorist-buy_before → emit-headline</sub>

### Tricycle operator (25 L/week)

**Diesel: price hike of about +₱0.40/L expected (range −₱1.15 to +₱1.95; medium confidence)**

Decision: **Buy before Tuesday**

- Refuel before Tuesday. Set aside about ₱10.00 extra for this week's fuel (25 L).

<sub>Reasoning: classify-confidence-medium → classify-size-small → compute-impact → signal-strong → timing-buy-before → tricycle-buy_before → emit-headline</sub>

### Fleet / logistics operator (5,000 L/week)

**Diesel: price hike of about +₱0.40/L expected (range −₱1.15 to +₱1.95; medium confidence)**

Decision: **Buy before Tuesday**

- Top up depot and vehicle tanks before Tuesday. Weekly cost exposure is about ₱2,000.00 on 5,000 L.

<sub>Reasoning: classify-confidence-medium → classify-size-small → compute-impact → signal-strong → timing-buy-before → fleet-buy_before → emit-headline</sub>

## Data cleaning

2,317 trading days after cleaning; all prices converted to ₱/L.

| Series | Gaps forward-filled | Bad ticks removed |
| --- | ---: | ---: |
| Brent crude (BZ=F) | 72 | 0 |
| Diesel benchmark (HO=F) | 73 | 1 |
| USD/PHP (PHP=X) | 270 | 2 |

## Walk-forward evaluation

Each of the last 353 weeks was predicted using only earlier weeks.

| Model | Direction correct | Precision | Recall | F1 | MAE (₱/L) | RMSE (₱/L) | In 80% range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hybrid (k-NN + LR) | 80.2% | 0.63 | 0.63 | 0.63 | 0.81 | 1.29 | 75% |
| k-NN | 73.1% | 0.56 | 0.56 | 0.56 | 1.12 | 1.77 | 61% |
| **Linear regression** | 80.5% | 0.63 | 0.63 | 0.63 | 0.80 | 1.32 | 75% |
| Baseline: persistence | 53.0% | 0.39 | 0.39 | 0.39 | 2.26 | 3.52 | 76% |
| Baseline: majority class | 51.0% | 0.32 | 0.34 | 0.28 | 1.90 | 2.79 | 71% |

### Shock weeks only (50 weeks)

| Model | Direction correct | Precision | Recall | F1 | MAE (₱/L) | RMSE (₱/L) | In 80% range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hybrid (k-NN + LR) | 94.0% | 0.63 | 0.64 | 0.63 | 1.60 | 2.30 | 56% |
| k-NN | 92.0% | 0.62 | 0.63 | 0.62 | 2.21 | 2.96 | 54% |
| **Linear regression** | 94.0% | 0.63 | 0.64 | 0.63 | 1.53 | 2.39 | 52% |
| Baseline: persistence | 64.0% | 0.44 | 0.44 | 0.44 | 4.32 | 5.95 | 42% |
| Baseline: majority class | 52.0% | 0.34 | 0.35 | 0.33 | 4.16 | 5.06 | 20% |

## Comparison with baselines

| Model | Compared with | Direction correct | Error reduction | Weeks with smaller error | Diebold–Mariano p | McNemar p | Significant |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| Hybrid (k-NN + LR) | persistence | 80.2% vs 53.0% | 64% | 80% | < 0.001 | < 0.001 | ✓ |
| Hybrid (k-NN + LR) | majority class | 80.2% vs 51.0% | 57% | 77% | < 0.001 | < 0.001 | ✓ |
| k-NN | persistence | 73.1% vs 53.0% | 50% | 76% | < 0.001 | < 0.001 | ✓ |
| k-NN | majority class | 73.1% vs 51.0% | 41% | 75% | < 0.001 | < 0.001 | ✓ |
| Linear regression | persistence | 80.5% vs 53.0% | 64% | 78% | < 0.001 | < 0.001 | ✓ |
| Linear regression | majority class | 80.5% vs 51.0% | 58% | 76% | < 0.001 | < 0.001 | ✓ |

Error reduction = 1 − model MAE ÷ baseline MAE. Diebold–Mariano tests whether error sizes differ; McNemar tests whether directional hits differ (p < 0.05 = significant).

## Where the hybrid model fails

A failure is a wrong direction, or the right direction but an error above max(2 × MAE, ₱0.50).

| Condition | Weeks | Direction correct | Failure rate | MAE (₱/L) |
| --- | ---: | ---: | ---: | ---: |
| All weeks | 353 | 80.2% | 28.3% | 0.81 |
| Shock weeks | 50 | 94.0% | 36.0% | 1.60 |
| Normal weeks | 303 | 77.9% | 27.1% | 0.68 |
| Direction changed from last week | 166 | 69.3% | 35.5% | 0.75 |
| Same direction as last week | 187 | 89.8% | 21.9% | 0.86 |
| Near-flat moves (≤ ₱0.25) | 54 | 44.4% | 55.6% | 0.36 |
| Clear moves (> ₱0.25) | 299 | 86.6% | 23.4% | 0.89 |
| Large moves (≥ ₱1.50) | 128 | 94.5% | 27.3% | 1.39 |
| Small or moderate moves | 225 | 72.0% | 28.9% | 0.48 |
| High-confidence forecasts (≥ 75%) | 234 | 93.6% | 18.4% | 0.89 |
| Lower-confidence forecasts | 119 | 53.8% | 47.9% | 0.66 |
| Prices reversed after Tuesday | 58 | 8.6% | 91.4% | 1.00 |
| No late reversal | 295 | 94.2% | 15.9% | 0.77 |

### Worst failure weeks

| Week | Failure | Actual | Forecast | Confidence | Likely cause |
| --- | --- | ---: | ---: | ---: | --- |
| 2026-04-14 | Wrong direction | −₱3.95 | +₱2.80 | 99% | Prices reversed after Tuesday; shock week; direction changed from last week; overconfident |
| 2026-09-15 | Wrong direction | +₱3.65 | −₱1.05 | 75% | Prices reversed after Tuesday |
| 2022-11-01 | Wrong direction | +₱3.90 | −₱0.10 | 52% | Direction changed from last week |
| 2026-05-12 | Wrong direction | −₱2.55 | +₱0.90 | 72% | Prices reversed after Tuesday; direction changed from last week |
| 2026-04-28 | Wrong direction | +₱2.55 | −₱0.25 | 60% | Prices reversed after Tuesday; shock week; direction changed from last week |
| 2022-05-31 | Wrong direction | +₱1.55 | −₱1.10 | 94% | Direction changed from last week; overconfident |
| 2026-02-24 | Wrong direction | +₱1.30 | −₱1.20 | 83% | Prices reversed after Tuesday; direction changed from last week; overconfident |
| 2022-10-25 | Wrong direction | −₱1.00 | +₱1.30 | 86% | Prices reversed after Tuesday; direction changed from last week; overconfident |
| 2026-05-26 | Wrong direction | −₱0.55 | +₱1.65 | 86% | Prices reversed after Tuesday; direction changed from last week; overconfident |
| 2022-08-16 | Wrong direction | +₱0.35 | −₱1.60 | 98% | Prices reversed after Tuesday; direction changed from last week; overconfident |
| 2025-10-28 | Wrong direction | +₱1.95 | +₱0.05 | 51% | Direction changed from last week |
| 2022-10-04 | Wrong direction | +₱0.65 | −₱1.05 | 91% | Prices reversed after Tuesday; overconfident |
| 2025-05-06 | Wrong direction | −₱1.45 | +₱0.10 | 53% | Direction changed from last week |
| 2026-10-06 | Wrong direction | −₱0.90 | +₱0.50 | 61% | Prices reversed after Tuesday |
| 2023-07-11 | Wrong direction | +₱0.65 | −₱0.70 | 80% | Prices reversed after Tuesday; direction changed from last week; overconfident |
| 2025-09-30 | Wrong direction | +₱0.85 | −₱0.40 | 69% | Prices reversed after Tuesday |
| 2025-01-28 | Wrong direction | −₱1.05 | +₱0.15 | 54% | Direction changed from last week |
| 2024-02-13 | Wrong direction | +₱1.00 | −₱0.20 | 59% | Prices reversed after Tuesday |
| 2022-08-02 | Wrong direction | −₱0.05 | −₱1.15 | 91% | Tiny move (within ±₱0.25); direction changed from last week; overconfident |
| 2023-04-04 | Wrong direction | −₱0.05 | +₱1.05 | 89% | Tiny move (within ±₱0.25); prices reversed after Tuesday; direction changed from last week; overconfident |

## Shock stress tests

Each scenario distorts the last 5 trading days of real data and re-runs the whole pipeline.

| Scenario | Brent 5-day | Forecast | 80% range | Shock detected | Fleet decision |
| --- | ---: | ---: | ---: | --- | --- |
| Actual market (no change) | +3.7% | +₱0.40 | −₱1.15 to +₱1.95 | No | Buy before Tuesday |
| Brent +15% over 5 days | +19.3% | +₱7.15 | +₱5.20 to +₱9.05 | Brent moved +19.3% in 5 days | Partial top-up only (shock) |
| Brent −20% over 5 days | −17.0% | −₱8.95 | −₱10.60 to −₱7.30 | Brent moved −17.0% in 5 days | Buy only as needed (shock) |
| Peso weakens 4% | +3.7% | +₱1.85 | +₱0.55 to +₱3.15 | No | Buy before Tuesday |
| Diesel-only spike (+18%) | +8.9% | +₱9.05 | +₱6.80 to +₱11.30 | Brent moved +8.9% in 5 days | Partial top-up only (shock) |
