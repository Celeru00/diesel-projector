# Code Walkthrough

This is how we explain the code, file by file, following the three parts of our proposal. It takes about 10 minutes. Open the files in VS Code and keep a terminal beside it.

## How the code is organized (1 min)

```
src/fuelcast/
├── domain/           the AI part: cleaning, features, models, evaluation, expert system
├── infrastructure/   getting data in and saving results
├── application/      runs every step in order
├── interface/        the command line, reports, and dashboard
└── config.py         all settings in one place
```

The AI code in `domain/` doesn't download or save anything itself, so we can test it on fake data without internet.

Everything starts from `run_all()` in [application/pipeline.py](../src/fuelcast/application/pipeline.py) (line 139). It calls each step in order:

```
ingest → clean → features → evaluate → train and forecast → advise → stress test
```

Each step saves its output to `data/fuelcast.db`, so we can show any step's result:

```bash
sqlite3 data/fuelcast.db ".tables"
```

## Settings: `config.py` (30 s)

[config.py](../src/fuelcast/config.py) holds every setting in one place:

- **The three data sources** (line 14): Brent `BZ=F`, diesel futures `HO=F`, and USD/PHP `PHP=X`.
- **Forecast timing:** the forecast runs on Tuesday (`asof_weekday = 1`).
- **k-NN setting:** k = 7.
- **Shock thresholds:** an 8% Brent move, or a volatility z-score of 2.5.

---

## Part 1: Data ingestion

### Getting the data (1 min)

- [market_data.py](../src/fuelcast/infrastructure/market_data.py): `fetch_yahoo()` (line 12) downloads one daily price series. `fetch_market()` (line 31) downloads all three and saves a copy, so we can run offline.
- [doe_scraper.py](../src/fuelcast/infrastructure/doe_scraper.py): downloads DOE's weekly Oil Monitor PDFs from doe.gov.ph and saves the official diesel changes to `data/doe_adjustments.csv`. Run it alone with `make doe`. It also runs automatically on an online `make run`.
- [doe_parser.py](../src/fuelcast/domain/doe_parser.py): reads the diesel figure out of each report's text. DOE words it a few different ways ("Php 2.60/L for diesel", "Php10.00 – Php10.68/L for diesel", "Meanwhile, … diesel decreased by…"), and the parser handles all of them.
- [doe.py](../src/fuelcast/infrastructure/doe.py): `load_doe()` (line 6) reads the saved file and checks that every date is a Tuesday and every value is a number. Weeks with official figures replace our estimates; older weeks keep the estimates.

### Cleaning (1 min)

[cleaning.py](../src/fuelcast/domain/cleaning.py):

- `clean_market()` (line 7) removes weekends, bad prices, and one-day spikes, then fills holiday gaps with the previous day's price.
- `normalize_units()` (line 28) converts barrels and gallons to liters, and dollars to pesos. From here on, every price is in ₱/L, like DOE's announcements.

### Features (2 min)

[features.py](../src/fuelcast/domain/features.py) turns daily prices into one row per Tuesday adjustment.

- `pricing_window()` (line 26): the adjustment on Tuesday T depends on prices from the Monday to Friday before it.
- `cycle_features()` (line 41) builds the inputs using only data up to the forecast day, so the model never sees the future:
  - the 5-day trends of Brent, diesel, and USD/PHP (from the proposal);
  - how much diesel has moved so far this week;
  - Brent volatility.

  It also computes the estimated adjustment: the change in the weekly average diesel price × 1.12 VAT.
- `fuel_frame()` (line 81) sets the training target (official DOE values if we have them, estimates if not) and adds the last 3 weeks' adjustments as lag features.

To show the result:

```bash
sqlite3 -header -column data/fuelcast.db "SELECT substr(effective_date,1,10) AS tuesday, round(implied_partial,2) AS moved_so_far, round(brent_trend5_pct,2) AS brent_5d, round(lag1,2) AS last_week, round(target,2) AS actual FROM features_diesel ORDER BY effective_date DESC LIMIT 5"
```

The top row has no `actual` yet, because that's the week we're forecasting.

---

## Part 2: Predictive model (2 min)

[models.py](../src/fuelcast/domain/models.py):

- `KNNModel` (line 45) finds the 7 most similar past weeks and averages their adjustments. Closer weeks count more.
- `LinearModel` (line 74) is linear regression on the same inputs.
- `HybridModel` (line 93) combines the two. It checks how accurate each one was on the last 26 weeks of training data and gives the more accurate one more weight. It also notes whether the two agree on direction.
- `PersistenceBaseline` (line 128) and `MajorityBaseline` (line 140) are the two baselines from the proposal.

All models return the same things: the forecast, its direction, a confidence level, and an 80% range.

To show inside the model:

```bash
make explain
```

---

## Part 3: Expert system (2 min)

[advisor.py](../src/fuelcast/domain/advisor.py):

- `PERSONAS` (line 4): motorist (40 L/week), tricycle (25 L/week), and fleet (5,000 L/week).
- `BASE_RULES` (line 70): the production rules. Each one has a name, a priority, an IF condition, and a THEN action. They run in this order:
  1. Rate the confidence and the size of the move.
  2. Lower the confidence if the two models disagree.
  3. **Shock override** for geopolitical shock weeks.
  4. Compute the peso impact.
  5. Decide whether the signal is strong enough to act on.
  6. Decide the timing: buy before Tuesday, wait, or buy as usual.
- `PERSONA_RULES` (line 117): the advice wording for each persona.
- `infer()` (line 157) is the forward-chaining engine. It repeatedly fires the highest-priority rule whose condition matches until no rule matches, and it records each rule it fires. That record is the "Reasoning" line shown with each piece of advice.
- `detect_shock()` (line 172) flags a shock week from Brent's movement.

To show the rules responding:

```bash
make advise PERSONA=fleet PRED=-4.95 CONFIDENCE=0.99
uv run fuelcast advise --persona fleet --pred 2.5 --confidence 0.9 --shock "Strait of Hormuz closure"
```

In the second run, the shock override fires and the advice becomes more cautious.

---

## Evaluation (1 min)

[evaluation.py](../src/fuelcast/domain/evaluation.py): `walk_forward()` (line 17) goes through the weeks one by one. For each week, it trains on all earlier weeks and predicts that week, just like the system would be used for real. `metrics()` (line 54) computes the proposal's metrics: directional accuracy, precision/recall, MAE, and RMSE.

[analysis.py](../src/fuelcast/domain/analysis.py) compares the models against the baselines and finds the weeks where the hybrid fails, with a likely cause for each.

The shock stress tests are in [stress.py](../src/fuelcast/application/stress.py). They distort the last 5 days of prices and run everything again.

## Output (30 s)

[interface/](../src/fuelcast/interface/) shows the results three ways: in the terminal, as reports in `reports/`, and in the dashboard (`make dashboard`). None of them contain AI logic. They only display what the pipeline produced.

## Tests (30 s)

```bash
make test
```

The tests check the cleaning, the features (including that the model never sees future data), the models and baselines, the expert system for every persona and situation, bad inputs like a broken DOE file or no internet, and the dashboard charts.
