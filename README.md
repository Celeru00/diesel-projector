# Weekly Fuel (Diesel) Price Adjustment Predictor and Advisor

CMSC 170 project by Arranguez, Francis Reid N. and Guillermo, Roslyn Faith U.

Fuel prices in the Philippines change every Tuesday, and people usually only find out a day or two before. Our system forecasts next Tuesday's diesel price adjustment (direction and size in ₱/L), then turns that forecast into advice for motorists, tricycle operators, and fleets.

## How to run

You need [uv](https://docs.astral.sh/uv/) installed.

```bash
make              # install, run the whole pipeline, then open the dashboard
make dashboard    # open the dashboard again without re-running
make evaluate     # re-run only the evaluation
make doe          # download DOE's latest weekly reports only
make test         # run the tests
```

If you have no internet, use `make offline` to re-run on the market data already downloaded. `make dashboard-browser` opens the dashboard in a web browser instead of a window.

## How it works

We followed the three parts in our proposal.

### 1. Data ingestion

Every Tuesday, the pipeline pulls:

| Proposal source | What we used |
|---|---|
| Brent crude futures | Yahoo Finance (`BZ=F`) |
| MOPS quotes | NYMEX diesel futures (`HO=F`), because MOPS is paid data |
| USD/PHP exchange rate | Yahoo Finance (`PHP=X`) |
| Past DOE adjustments | DOE's weekly Oil Monitor reports (PDFs on doe.gov.ph), which we download and read automatically |

We line up the daily prices with each Tuesday adjustment, clean them (remove bad spikes, forward-fill holiday gaps), convert everything to pesos per liter, and save it in a SQLite database. From this we build the model inputs: the 5-day trends of Brent, diesel, and USD/PHP, how much diesel has already moved this week, Brent volatility, and the last 3 weeks' adjustments (lag features).

Every Tuesday, DOE posts an Oil Monitor report that states the official diesel price change. Our scraper downloads these PDFs, reads the diesel figure from each, and saves them to `data/doe_adjustments.csv`. DOE's site currently only has the reports from July 2026 onward (20 weeks so far). For earlier weeks, we estimate the adjustment from market prices: the change in the weekly average diesel price, in ₱/L, plus 12% VAT. When DOE gives a range (companies sometimes differ by a few centavos), we use the middle of it.

### 2. Predictive model

- **k-Nearest Neighbors** finds the 7 past weeks that looked most like this week and averages what happened after them.
- **Linear regression** fits the relationship between the inputs and the adjustment.
- We combine the two into a **hybrid**. The weight of each model depends on how accurate it was on recent weeks.

Each forecast gives a direction (hike, rollback, or no change), the size in ₱/L, a confidence level, and an 80% range.

### 3. Expert system

A rule-based engine (forward chaining with production rules) turns the forecast into advice. It works in steps:

1. Rate the forecast's confidence (high, medium, low) and size (small, moderate, large).
2. Lower the confidence if k-NN and linear regression disagree on direction.
3. **Shock override:** in a geopolitical shock week, switch to cautious advice and widen the range. A shock is detected when Brent moves 8% or more in 5 days or volatility is unusually high, or it can be flagged by hand.
4. Compute the peso impact for each persona: motorist 40 L/week, tricycle 25 L/week, fleet 5,000 L/week.
5. Decide the timing: buy before Tuesday, wait for the rollback, or buy as usual.
6. Write the advice for each persona.

Every recommendation shows the rules that fired, so you can see how it reached its decision.

## Evaluation

As in the proposal, we compare the models against a persistence baseline (repeat last week's adjustment) and a majority-class baseline (always guess the most common direction). We use directional accuracy, precision/recall, MAE, and RMSE.

We tested on 353 weeks. For each week, the model was trained only on the weeks before it. These results are from our latest run (December 2, 2026):

| Model | Direction correct | MAE (₱/L) | RMSE (₱/L) |
|---|---:|---:|---:|
| Hybrid | 80.2% | 0.83 | 1.33 |
| Linear regression | 80.7% | 0.85 | 1.39 |
| k-NN | 73.7% | 1.11 | 1.76 |
| Persistence baseline | 53.3% | 2.22 | 3.46 |
| Majority-class baseline | 51.0% | 1.89 | 2.76 |

For the 20 weeks where we have DOE's official figures, we also scored the forecast against those alone:

| Model | Direction correct | MAE (₱/L) | RMSE (₱/L) |
|---|---:|---:|---:|
| Hybrid | 85.0% | 1.78 | 2.30 |
| Linear regression | 90.0% | 2.01 | 2.54 |
| k-NN | 80.0% | 1.88 | 2.52 |
| Persistence baseline | 65.0% | 4.64 | 5.97 |
| Majority-class baseline | 50.0% | 4.15 | 4.81 |

The direction is still right most of the time, but the average error is about twice as high as against our estimates. Our estimates tend to overshoot DOE's real figures in big weeks, so the all-weeks results above are optimistic. 20 weeks is also a small sample.

We also looked at where the model fails. Most of its misses happen when prices turn around later in the week, after our Tuesday forecast was made.

For shock-case stress testing, we distort the last 5 days of real prices (Brent +15%, Brent −20%, peso −4%, a diesel-only spike) and check that the forecast and the advice respond sensibly.

The full results are in `reports/report.md` and `reports/evaluation.md`, and in the dashboard.

## Differences from the proposal

- **Diesel only.** The proposal also lists gasoline and kerosene. We focused on diesel, which is in our title and is what transport operators and fleets use.
- **Limited DOE history.** DOE has no downloadable dataset, only weekly PDF reports, and its website only has them from July 2026 onward. We read those automatically. Earlier weeks are estimated, so the all-weeks accuracy is likely higher than it would be against official figures.
- **MOPS replaced by NYMEX diesel futures**, since MOPS is not free.
- **Not yet scheduled to run automatically** every week. It runs with one command.

## Project folders

```
src/fuelcast/
├── domain/           the AI: cleaning, features, models, evaluation, expert system
├── infrastructure/   getting data in and saving results (Yahoo Finance, DOE file, database)
├── application/      runs the steps in order
└── interface/        the command line, reports, and dashboard
tests/                automated tests
docs/                 progress update, demo script, code walkthrough
reports/              generated results
```
