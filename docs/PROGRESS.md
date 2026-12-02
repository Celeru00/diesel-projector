# Progress Update (as of November 25, 2026)

**Project:** Weekly Fuel (Diesel) Price Adjustment Predictor and Advisor
**Proponents:** Arranguez, Francis Reid N. & Guillermo, Roslyn Faith U.
**Current phase:** Week 5 (Evaluate) is done. We are now on Week 6 (report, README, demo, log).

## Summary

Our system now runs from start to finish with one command. It downloads the market data, builds the features, trains k-NN and linear regression, forecasts next Tuesday's diesel adjustment, and gives advice for motorists, tricycle operators, and fleets through the expert system. We have also finished the evaluation against the two baselines.

Our main open issue is that we still don't have the official DOE adjustment history, so we are training and testing on estimated adjustments for now.

## Status by week

| Week | Planned | Status |
|---|---|---|
| Oct 22–28 | Proposal | ✅ Done |
| Oct 29–Nov 4 | Data, repository, baseline | ✅ Done (with changes, see below) |
| Nov 5–11 | Core technique | ✅ Done |
| Nov 12–18 | Second technique, end to end | ✅ Done |
| Nov 19–25 | Evaluation: test cases, baseline comparison, failure cases | ✅ Done |
| Nov 26–Dec 2 | Report, README, demo rehearsal, log | 🔄 In progress |

**Oct 29–Nov 4.** We set up the data pipeline using daily Brent, diesel futures, and USD/PHP data from 2018 onward. We clean the data, convert it to ₱/L, and store it in a SQLite database. We also built the two baselines from the proposal: persistence and majority class.

**Nov 5–11.** We implemented k-NN (k = 7) on 10 features: the 5-day trends from the proposal, how much diesel has moved so far in the pricing week, Brent volatility, and the last 3 weeks' adjustments. It predicts the direction, the size in ₱/L, a confidence level, and a range.

**Nov 12–18.** We added linear regression and combined both models into a hybrid. We also built the expert system, with production rules for each persona and an override for geopolitical shock weeks. The whole pipeline now runs with `make`.

**Nov 19–25.** We tested the models on 352 past weeks, compared them with both baselines, looked at the weeks where the model fails, and ran shock stress tests. We wrote 76 automated tests.

**Nov 26–Dec 2.** So far, we have written the README, generated reports, written the demo script, and built a dashboard that shows the forecast, charts, evaluation, and advice in one window. We still need to finish the final report, rehearse the demo, and fill in the log.

## Results so far

| Model | Direction correct | MAE (₱/L) | RMSE (₱/L) |
|---|---:|---:|---:|
| Hybrid | 80.1% | 0.81 | 1.29 |
| Linear regression | 80.4% | 0.81 | 1.32 |
| k-NN | 73.0% | 1.12 | 1.76 |
| Persistence baseline | 52.8% | 2.26 | 3.53 |
| Majority-class baseline | 51.1% | 1.89 | 2.77 |

- The hybrid has 57–64% less error than the baselines, and the difference is statistically significant.
- Linear regression alone is about as accurate as the hybrid. k-NN still helps: when the two disagree, the advisor lowers its confidence, and k-NN lets us show the similar past weeks behind a forecast.
- **Where it fails:** the model gets the direction right only 9% of the time when prices turn around after Tuesday, since it only sees 2 of the 5 pricing days. It also struggles when the actual change is tiny (44%).
- **Confidence is useful:** when the model is confident, it is right 94% of the time, compared with 54% otherwise. That is why the advisor says "buy as usual" when confidence is low.

We forecast on Tuesday because that is when DOE's new prices take effect, which gives users a full week to plan. Forecasting later in the week would be more accurate (about 94% on Thursday), but would give users less time to act.

## Changes from the proposal

1. **Diesel only.** The proposal also mentions gasoline and kerosene. We kept to diesel, which matches our title.
2. **DOE history.** DOE has no downloadable dataset, so we estimate past adjustments from market prices for now. The system already uses the official figures once we add them to `data/doe_adjustments.csv`.
3. **MOPS.** MOPS quotes are paid, so we use NYMEX diesel futures instead.
4. **Weekly automation.** The pipeline runs with one command but is not yet scheduled.
5. **Shock detection** is based on market moves or a manual flag, not news.

## Next steps (Nov 26–Dec 2)

1. Collect at least 1–2 years of official DOE diesel adjustments and re-run the evaluation. Our current accuracy is measured against estimates, so it is probably too optimistic.
2. Write the final report.
3. Rehearse the demo (`docs/DEMO.md`).
4. Fill in the log.
5. If there is time: schedule the pipeline to run every Tuesday.
