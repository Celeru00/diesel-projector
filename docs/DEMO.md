# Demo Script

About 10 minutes. We go through the system in the same order as our proposal: data, model, expert system, evaluation, and stress testing.

## Before the demo

The day before, run:

```bash
make          # installs, downloads fresh data, runs everything, opens the dashboard
make test     # all tests should pass
```

On the day itself, open the dashboard with `make dashboard`. It uses the results we already ran, so the demo doesn't depend on Wi-Fi and the numbers match our rehearsal. If the window doesn't open, use `make dashboard-browser`.

---

## 1. The problem (1 min, no screen)

- DOE's fuel price adjustments take effect every Tuesday. Motorists, tricycle drivers, and fleet operators usually only hear about them a day or two before, so it's hard to plan a fuel budget.
- Our system forecasts next Tuesday's diesel adjustment one week ahead, then tells each type of user what to do about it.
- It has three parts, like in our proposal: data ingestion, a predictive model (k-NN and linear regression), and an expert system for the advice.

The dashboard is made for everyday users, so the first four tabs use plain language. The last tab, **Technical details**, is for our teachers.

## 2. The forecast (1 min, This week tab)

- Read the big sentence at the top. It says whether diesel will go up or down next Tuesday, by about how much, the likely range, and how sure we are.
- Under **What this means for you**, pick a user type (car, tricycle, or fleet). The decision and the peso amount on the right change to match.
- **Why we expect this** lists the market conditions behind the forecast, written so non-technical users can follow.

## 3. Data ingestion (1 min, Price trends tab)

- These are the three sources from the proposal: world diesel prices (our stand-in for MOPS), Brent crude, and the peso–dollar rate.
- Everything is cleaned and converted to pesos per liter.
- The shaded days on the diesel chart are the week that decides next Tuesday's price. On the day we forecast, we only know the first two days of it.

## 4. The predictive model (2 min, Technical details tab)

- **How k-NN and linear regression are combined:** what each model predicts and how they blend into the final forecast. The weights come from how accurate each model was on recent weeks.
- **The 7 most similar past weeks:** this is k-NN matching current conditions to history, as in our proposal.
- **Linear regression coefficients:** the biggest factor is how much diesel has already moved this week.

## 5. The expert system (2 min, This week, then What if? tab)

On the **This week** tab, switch between the three user types. The decision stays the same, but the peso amount changes, because the rules multiply the forecast by how much diesel each one uses (40 L, 25 L, or 5,000 L a week). Open **Why do we suggest this?** to see the rules that fired, in plain words.

Then go to the **What if?** tab and try these:

| Change | What happens |
|---|---|
| Set the price change to **+1.20**, "Very sure" | **Fill up before Tuesday** |
| Set it to **−1.20** | **Wait until Tuesday to fill up** |
| Choose **Not sure** | **Buy fuel as usual**. The system won't tell people to act on a coin flip. |
| Turn on **World crisis affecting oil** | The shock override fires and the advice becomes more cautious |

**How we decided** lists each rule that fired, in order. This is the forward-chaining engine at work.

## 6. Evaluation (2 min, Past weeks, then Technical details tab)

- **Checked against DOE's official announcements** (Past weeks tab): our system reads DOE's weekly Oil Monitor reports automatically. For the 20 weeks DOE has posted, our forecast got the direction right in 17, and was off by about ₱1.78 per liter on average. This is the "versus official DOE updates" evaluation from our proposal.
- **Past weeks** also shows the evaluation in plain terms: our forecast got the direction right about **8 out of 10** weeks, compared with about **5 out of 10** for both simple guesses (the persistence and majority-class baselines). On average, it was off by about **₱0.81 per liter**.
- **Our forecasts vs what actually happened:** the two lines stay close, and most actual values fall inside the shaded range.
- On **Technical details**, show the full table with directional accuracy, precision, recall, MAE, and RMSE, the significance tests, and the failure analysis. The weakest case is when prices turn around after Tuesday (9%), because our forecast is made before the rest of the week happens.

## 7. Stress tests (1 min, bottom of the What if? tab)

The table **What if world prices suddenly changed this week?** comes from re-running everything on distorted prices:

- **World oil price jumps 15% or falls 20%:** the forecast moves sharply, a shock is detected, and the advice switches to the cautious version.
- **Peso weakens by 4%:** the forecast moves toward a hike even though oil prices didn't change.
- **Only diesel prices jump 18%:** the forecast becomes a big hike. The model follows the diesel price, not just crude oil.

## 8. Limitations (1 min, no screen)

1. DOE's website only has its weekly reports from July 2026 onward, so only 20 weeks use official figures. Older weeks use our estimates, which tend to overshoot in big weeks, so the all-weeks accuracy is optimistic.
2. MOPS data is paid, so we used NYMEX diesel futures instead.
3. Because we forecast a week ahead, we can't see price reversals later in the week.

---

## If we get asked

| Question | Answer |
|---|---|
| Why forecast on Tuesday? | That's when DOE prices take effect, so users get a full week to plan. Forecasting on Thursday would be more accurate (about 94%), but would give users less time to act. |
| Why only diesel? | It's what transport operators and fleets use, and it's in our title. |
| Why does k-NN get less weight? | Linear regression was more accurate on recent weeks, so the blend favours it. |
| How is a shock week detected? | Brent moving 8% or more in 5 days, unusually high volatility, or a manual flag. |
| Is this financial advice? | No. It's a decision-support tool, and every piece of advice shows its confidence and range. |

## If something goes wrong

- If the dashboard won't open, run `make dashboard-browser`.
- If everything fails, show `reports/report.md` and `reports/evaluation.md`. They have the same results as tables.
