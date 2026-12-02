# Diesel Price Adjustment Forecast — Tue, Dec 8, 2026

_Generated December 02, 2026 21:44_

> **20 weeks** use official DOE adjustments from DOE's weekly Oil Monitor (Tue, Jul 14, 2026 to Tue, Nov 24, 2026). Earlier weeks use adjustments estimated from market prices.

## Forecast

|  |  |
| --- | --- |
| Effective | Tue, Dec 8, 2026, 6:00 AM |
| Forecast | **▲ PRICE HIKE +₱0.65 per liter** |
| 80% range | −₱1.10 to +₱2.35 per liter |
| Confidence | 66% |
| k-NN / linear regression | +₱1.20 / +₱0.15 (agree) |
| Shock check | Normal week (Brent +3.7% over 5 days) |
| Forecast made | Tue, Dec 1, 2026 (runs every Tuesday, one week ahead) |
| Based on | 457 past weeks |

## Advice

### Private motorist (40 L/week)

**Diesel: price hike of about +₱0.65/L expected (range −₱1.10 to +₱2.35; medium confidence)**

Decision: **Buy before Tuesday**

- Fill up before Tuesday 6:00 AM. A full 40 L of fuel will cost about ₱26.00 more after the hike.

<sub>Reasoning: classify-confidence-medium → classify-size-moderate → compute-impact → signal-strong → timing-buy-before → motorist-buy_before → emit-headline</sub>

### Tricycle operator (25 L/week)

**Diesel: price hike of about +₱0.65/L expected (range −₱1.10 to +₱2.35; medium confidence)**

Decision: **Buy before Tuesday**

- Refuel before Tuesday. Set aside about ₱16.25 extra for this week's fuel (25 L).

<sub>Reasoning: classify-confidence-medium → classify-size-moderate → compute-impact → signal-strong → timing-buy-before → tricycle-buy_before → emit-headline</sub>

### Fleet / logistics operator (5,000 L/week)

**Diesel: price hike of about +₱0.65/L expected (range −₱1.10 to +₱2.35; medium confidence)**

Decision: **Buy before Tuesday**

- Top up depot and vehicle tanks before Tuesday. Weekly cost exposure is about ₱3,250.00 on 5,000 L.

<sub>Reasoning: classify-confidence-medium → classify-size-moderate → compute-impact → signal-strong → timing-buy-before → fleet-buy_before → emit-headline</sub>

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
| **Hybrid (k-NN + LR)** | 80.2% | 0.62 | 0.64 | 0.63 | 0.83 | 1.33 | 74% |
| k-NN | 73.7% | 0.57 | 0.57 | 0.56 | 1.11 | 1.76 | 61% |
| Linear regression | 80.7% | 0.63 | 0.64 | 0.64 | 0.85 | 1.39 | 74% |
| Baseline: persistence | 53.3% | 0.39 | 0.39 | 0.39 | 2.22 | 3.46 | 76% |
| Baseline: majority class | 51.0% | 0.32 | 0.33 | 0.28 | 1.89 | 2.76 | 71% |

### Shock weeks only (50 weeks)

| Model | Direction correct | Precision | Recall | F1 | MAE (₱/L) | RMSE (₱/L) | In 80% range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Hybrid (k-NN + LR)** | 94.0% | 0.63 | 0.64 | 0.63 | 1.65 | 2.35 | 56% |
| k-NN | 92.0% | 0.62 | 0.63 | 0.62 | 2.15 | 2.91 | 54% |
| Linear regression | 94.0% | 0.63 | 0.64 | 0.63 | 1.67 | 2.51 | 48% |
| Baseline: persistence | 64.0% | 0.44 | 0.44 | 0.44 | 4.11 | 5.76 | 44% |
| Baseline: majority class | 52.0% | 0.34 | 0.35 | 0.33 | 4.10 | 5.00 | 22% |

### Scored against official DOE figures only (20 weeks)

| Model | Direction correct | Precision | Recall | F1 | MAE (₱/L) | RMSE (₱/L) | In 80% range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Hybrid (k-NN + LR)** | 85.0% | 0.60 | 0.57 | 0.58 | 1.78 | 2.30 | 65% |
| k-NN | 80.0% | 0.56 | 0.53 | 0.55 | 1.88 | 2.52 | 75% |
| Linear regression | 90.0% | 0.60 | 0.60 | 0.60 | 2.01 | 2.54 | 45% |
| Baseline: persistence | 65.0% | 0.43 | 0.43 | 0.43 | 4.64 | 5.97 | 50% |
| Baseline: majority class | 50.0% | 0.17 | 0.33 | 0.22 | 4.15 | 4.81 | 35% |

## Comparison with baselines

| Model | Compared with | Direction correct | Error reduction | Weeks with smaller error | Diebold–Mariano p | McNemar p | Significant |
| --- | --- | ---: | ---: | ---: | ---: | ---: | :---: |
| Hybrid (k-NN + LR) | persistence | 80.2% vs 53.3% | 63% | 80% | < 0.001 | < 0.001 | ✓ |
| Hybrid (k-NN + LR) | majority class | 80.2% vs 51.0% | 56% | 77% | < 0.001 | < 0.001 | ✓ |
| k-NN | persistence | 73.7% vs 53.3% | 50% | 76% | < 0.001 | < 0.001 | ✓ |
| k-NN | majority class | 73.7% vs 51.0% | 41% | 75% | < 0.001 | < 0.001 | ✓ |
| Linear regression | persistence | 80.7% vs 53.3% | 62% | 78% | < 0.001 | < 0.001 | ✓ |
| Linear regression | majority class | 80.7% vs 51.0% | 55% | 75% | < 0.001 | < 0.001 | ✓ |

Error reduction = 1 − model MAE ÷ baseline MAE. Diebold–Mariano tests whether error sizes differ; McNemar tests whether directional hits differ (p < 0.05 = significant).

## Where the hybrid model fails

A failure is a wrong direction, or the right direction but an error above max(2 × MAE, ₱0.50).

| Condition | Weeks | Direction correct | Failure rate | MAE (₱/L) |
| --- | ---: | ---: | ---: | ---: |
| All weeks | 353 | 80.2% | 29.2% | 0.83 |
| Shock weeks | 50 | 94.0% | 40.0% | 1.65 |
| Normal weeks | 303 | 77.9% | 27.4% | 0.70 |
| Direction changed from last week | 165 | 69.1% | 37.0% | 0.78 |
| Same direction as last week | 188 | 89.9% | 22.3% | 0.88 |
| Near-flat moves (≤ ₱0.25) | 53 | 45.3% | 54.7% | 0.35 |
| Clear moves (> ₱0.25) | 300 | 86.3% | 24.7% | 0.92 |
| Large moves (≥ ₱1.50) | 129 | 94.6% | 31.0% | 1.45 |
| Small or moderate moves | 224 | 71.9% | 28.1% | 0.47 |
| High-confidence forecasts (≥ 75%) | 233 | 93.6% | 19.3% | 0.91 |
| Lower-confidence forecasts | 120 | 54.2% | 48.3% | 0.67 |
| Prices reversed after Tuesday | 57 | 8.8% | 91.2% | 1.01 |
| No late reversal | 296 | 93.9% | 17.2% | 0.80 |

### Worst failure weeks

| Week | Failure | Actual | Forecast | Confidence | Likely cause |
| --- | --- | ---: | ---: | ---: | --- |
| 2026-04-14 | Wrong direction | −₱3.95 | +₱2.80 | 99% | Prices reversed after Tuesday; shock week; direction changed from last week; overconfident |
| 2026-09-15 | Wrong direction | +₱4.20 | −₱0.55 | 69% | Prices reversed after Tuesday |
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
| 2026-10-06 | Wrong direction | −₱1.30 | +₱0.30 | 55% | Prices reversed after Tuesday |
| 2025-05-06 | Wrong direction | −₱1.45 | +₱0.10 | 53% | Direction changed from last week |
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
| Actual market (no change) | +3.7% | +₱0.65 | −₱1.10 to +₱2.35 | No | Buy before Tuesday |
| Brent +15% over 5 days | +19.3% | +₱6.40 | +₱4.50 to +₱8.30 | Brent moved +19.3% in 5 days | Partial top-up only (shock) |
| Brent −20% over 5 days | −17.0% | −₱7.85 | −₱9.60 to −₱6.10 | Brent moved −17.0% in 5 days | Buy only as needed (shock) |
| Peso weakens 4% | +3.7% | +₱1.15 | −₱0.50 to +₱2.75 | No | Buy before Tuesday |
| Diesel-only spike (+18%) | +8.9% | +₱8.10 | +₱4.95 to +₱11.20 | Brent moved +8.9% in 5 days | Partial top-up only (shock) |
