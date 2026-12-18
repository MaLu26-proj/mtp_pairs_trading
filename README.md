# Dynamic MTP Entry for Cointegration-Based Pairs Trading

A research project on optimal trade entry in pairs trading: a validated numerical
implementation of the *Minimum Total Profit* (MTP) criterion, a computationally cheap
way to re-calibrate the MTP entry to changing spread dynamics, and a simulation study
on when such re-calibration pays off.

## Summary

- **Method.** The MTP-optimal entry is computed by solving Fredholm integral equations
  for the expected trade and inter-trade durations with a Nyström method. Using a
  validated entry table over φ and an exact σ-scaling property, re-calibrating the
  entry to new AR(1) parameters reduces to a single spline evaluation instead of
  re-solving the integral equations, with an entry error of at most 7·10⁻⁴ (relative)
  and an MTP loss of at most 4·10⁻⁷ compared with a reference solution on a finer grid.
- **Validation.** The solver is validated against closed-form solutions and Monte Carlo
  simulation; all error sources of the production entry (discretisation, sampling,
  localisation, interpolation, scaling, truncation) are quantified separately.
- **Simulation study.** On 200 simulated cointegrated pairs per experiment with regime
  changes in the spread parameters, frequent re-calibration significantly outperforms a
  never re-calibrated strategy in CAGR and Sharpe ratio and realises about two thirds to
  three quarters of the advantage of an oracle with perfect parameter knowledge. The
  benefit stems mainly from volatility
  regimes; it is statistically robust but economically moderate. Its value relative to
  realistic re-calibration schedules remains open (see [Conclusion](#conclusion)).

## Background: the MTP criterion

The spread of a cointegrated pair, S_t = log Y_t − β log X_t − α, is modelled as a
stationary AR(1) process, S_{t+1} = φ S_t + σ ε_{t+1}. A trade is opened when |S_t|
exceeds a threshold U and closed when the spread returns to 0, so each trade yields a
minimum profit of U in units of the spread. The MTP criterion (Lin, McCrae & Gulati,
2006; Puspaningrum, Lin & Gulati, 2010) chooses U to maximise the minimum total profit
over a horizon of T days,

    MTP(U) = ( T / (TD(U) + ITD(U)) − 1 ) · U,

where TD(U) is the expected trade duration (time from U to 0) and ITD(U) the expected
inter-trade duration (time from 0 to U). A higher threshold means more profit per trade
but fewer trades.

## Method

**Nyström solver.** TD and ITD are expected first-passage times of the AR(1) process and
satisfy Fredholm integral equations of the second kind. They are discretised with the
trapezoidal rule (Nyström method) on [0, hi] and [−hi, U] respectively. The optimal entry
is located by quadratic interpolation through the best grid point and its neighbours,
which raises the convergence order of the entry from O(h) to O(h²). The analytic
derivatives of TD, ITD and MTP with respect to φ and σ are a remnant of an earlier stage
of the project; they are not used by the strategy and not covered by the validation, but
may be useful for sensitivity analysis.

**σ-scaling.** Starting from S_0 = x, the spread is a finite sum of the innovations,
S_t = φᵗ x + σ Σ_{k=0}^{t−1} φᵏ ε_{t−k}. With the same innovations, the standardised process
Z_{t+1} = φ Z_t + ε_{t+1} started at x/σ satisfies Z_t = S_t/σ, and its law does not depend
on σ. So on every path S leaves an interval (a, b) exactly when Z leaves (a/σ, b/σ). Hence
TD_σ(U) = TD_1(U/σ), ITD_σ(U) = ITD_1(U/σ) and MTP_σ(U) = σ · MTP_1(U/σ), so the optimal
entry scales linearly: U*(σ, φ) = σ · U*(1, φ).

**Production entry.** The optimal entry for σ = 1 is tabulated on a φ-grid (step 0.02,
|φ| ≤ 0.95) with grid width h = σ/20 and integration bound hi = 5 spread standard
deviations, rounded up to a multiple of h so that h is identical for all φ. The production entry for arbitrary parameters is σ · S(φ), where S is a
cubic spline through the table.

## Validation of the solver and the production entry

Results and detailed description: [`reports/validation_results.ipynb`](reports/validation_results.ipynb);
code: [`experiments/validation.ipynb`](experiments/validation.ipynb).

As benchmark (*reference*) we use the exact maximum of the Nyström MTP curve on a finer grid
(h = σ/40); it is exact up to its own discretisation error. The production entry is
considered sufficiently accurate if its relative MTP loss against the reference is below
10⁻⁴.

| Test | What is tested | Result |
|---|---|---|
| 1. Analytical case φ = 0 | discretisation error against closed form | O(h²) convergence (factor ≈ 4 per halving); relative error at h = σ/20: 3·10⁻⁹ (TD), 5·10⁻³ (ITD) |
| 2. Monte Carlo, φ ≠ 0 | TD/ITD against 10,000-path simulations | max \|error\|/SE between 0.95 and 2.48, no censored paths |
| 3. Optimal entry | sampling, localisation and discretisation error | sampling error O(h), after quadratic interpolation O(h²); production entry (h = σ/20) vs. reference: relative error ≤ 7.5·10⁻⁴, MTP loss ≤ 4.6·10⁻⁷, i.e. well within the criterion |
| 4. Spline over φ | interpolation error between grid nodes | relative entry error ≤ 4.3·10⁻⁴, MTP loss ≤ 7.3·10⁻⁸ |
| 5. σ-scaling | invariance across σ ∈ [0.001, 0.05] | relative MTP losses agree to 8 significant digits |
| 6. End-to-end | full pipeline at mixed (σ, φ) | relative entry error ≤ 7.0·10⁻⁴, MTP loss ≤ 3.7·10⁻⁷ |
| 7. Truncation | choice of hi (φ = 0 analytical, φ = 0.95 numerical against hi = 8 spread std) | at hi = 5 spread std: relative entry error 1.6·10⁻⁵, MTP loss 9.2·10⁻¹¹ |

## Simulation study: static vs. dynamic entry

Results and detailed description: [`reports/backtest_results.ipynb`](reports/backtest_results.ipynb);
code: [`experiments/backtest.ipynb`](experiments/backtest.ipynb).

**Setup.** Each path simulates two log-prices over 2,520 business days with a spread that
follows an AR(1) process (α = 0, β = 0.9). At three random times φ and/or σ switch to
another value of a given set, in random order. After a calibration period (2010–2011) the
strategies are backtested from 2012 to 2019 in an event-driven backtester with fees of
3 bp of traded notional. All strategies use the true α and β, so cointegration estimation
error is excluded.

| Experiment | φ | σ |
|---|---|---|
| Control | 0.9 | 0.01 |
| A: σ-regimes | 0.9 | {0.0064, 0.0078, 0.011, 0.0156} |
| B: φ-regimes | {0.80, 0.85, 0.90, 0.95} | 0.01 |
| C: both | {0.80, 0.85, 0.90, 0.95} | {0.0064, 0.0078, 0.011, 0.0156} |

Four strategies form a 2 × 2 design:

|  | parameters estimated | true parameters (oracle) |
|---|---|---|
| **static** | *naive*: AR(1) fit on the last 250 days before the backtest, entry never updated | *oracle naive*: true parameters at the end of calibration |
| **dynamic** | *dynamic*: AR(1) refit every 50 days on a rolling 250-day window | *oracle dynamic*: true parameters on every day |

Performance is measured by CAGR and Sharpe ratio. All strategies run on the same 200 paths
per experiment, so two strategies are compared path by path. For each comparison and both
measures we report the mean of these paired differences with a 95% confidence interval and
the win rate, i.e. the share of paths on which the first strategy performs better.

**Main result: dynamic − naive**

| Experiment | ΔCAGR (pp) [95% CI] | ΔSharpe [95% CI] | Win rate CAGR / Sharpe | Share of oracle advantage CAGR / Sharpe |
|---|---|---|---|---|
| Control | 0.01 [−0.07, 0.09] | −0.003 [−0.011, 0.005] | 51% / 45% | – |
| A: σ-regimes | 0.40 [0.14, 0.67] | 0.056 [0.039, 0.072] | 56% / 68% | 72% / 65% |
| B: φ-regimes | 0.23 [0.10, 0.37] | 0.014 [0.004, 0.025] | 60% / 58% | 92% / 71% |
| C: both | 0.73 [0.36, 1.10] | 0.092 [0.067, 0.116] | 56% / 73% | 79% / 75% |

Share of oracle advantage = (dynamic − naive) / (oracle dynamic − naive). The absolute
level of returns (CAGR ≈ 24%) reflects the perfectly cointegrated simulation; only the
differences are of interest.

**Interpretation**

- *No artefact of the framework.* Without regime changes all strategies are statistically
  indistinguishable in CAGR and Sharpe.
- *Re-calibration improves return and risk-adjusted return.* In all regime experiments the
  dynamic strategy beats the naive one significantly in both CAGR (+0.23 to +0.73 pp) and
  Sharpe ratio (+0.014 to +0.092). It realises 72–92% of the oracle advantage in CAGR and
  65–75% in Sharpe. In A and C the improvement is more consistent for the Sharpe ratio
  (win rates 68% and 73%) than for CAGR (56%).
- *Volatility matters, mean-reversion speed hardly.* Across the φ-regimes the optimal entry
  changes only by a factor of ≈ 1.3 (see the entry curve in Test 3), across the σ-regimes
  by ≈ 2.4, since σ enters the entry linearly. Accordingly, in B the oracle gains little
  from tracking φ (oracle dynamic − oracle naive), and the dynamic strategy is
  statistically indistinguishable from the oracle (oracle dynamic − dynamic).
- *Where the losses come from.* The one-off estimate at calibration costs nothing
  significant (oracle naive − naive is not significant in any experiment). The gap to the
  oracle arises while tracking changing parameters: oracle dynamic − dynamic is
  significant in A and C, where σ changes.

## Conclusion

- Re-calibrating the MTP entry becomes computationally almost free through the validated
  entry table and the σ-scaling property, without measurable loss of accuracy.
- Against a strategy that is never re-calibrated, frequent re-calibration realises about
  two thirds to three quarters of the oracle advantage, mainly through volatility regimes.
  The effect is significant but moderate: a few tenths of a percentage point of CAGR and
  up to 0.09 in Sharpe ratio, at a Sharpe level of about 3.
- The comparison is against a static strategy over roughly eight years without
  re-calibration. Since regimes in the simulation do not recur, the yearly benefit likely
  grows with the horizon, so the CAGR difference does not transfer to other horizons.
  The benefit of frequent re-calibration relative to realistic schedules (e.g. annual)
  has not been tested.

## Limitations

- Simulated data with a perfectly cointegrated pair and known α, β; no test on real prices.
  Breakdowns of the cointegration relation (changes in α or β, loss of stationarity) are
  not modelled.
- Regime changes are a fixed number of breaks without recurrence, not a stationary process.
- The MTP entry assumes constant AR(1) parameters; if φ or σ change while a trade is open,
  the expected durations underlying the entry no longer apply to that trade.
- The MTP criterion ignores transaction costs; fees are applied only in the backtest.
  Signals and execution use the same daily close; no borrowing costs, margin or
  rebalancing of the legs.

## Outlook

- Compare re-calibration frequencies (50 days, half-yearly, yearly, never) to quantify the
  value of frequent updates against realistic schedules.
- Model parameter dynamics as a stationary process, e.g. mean-reverting around a base regime, and study how the value of
  re-calibration depends on how long parameter deviations last compared with the
  re-calibration window: short-lived deviations cannot be tracked by a rolling window.
- Apply the pipeline to real pairs, including estimation of α and β.

## Repository structure

```
mtp_pairs/                  Python package
    mtp.py                  Nyström solver for TD, ITD and MTP (incl. derivatives)
    simulation.py           simulation of cointegrated pairs with regime changes
    montecarlo.py           Monte Carlo first-passage times of an AR(1) process
    market/                 market and asset containers, returns
    backtest/               events, data handler, execution, portfolio, backtest engine
    risk/                   risk metrics and performance report
    strategies/             pairs trading strategies (static, dynamic, oracle)
data/
    mtp_entry_table.csv     optimal MTP entry for σ = 1 on a φ-grid
experiments/                notebooks that compute and store all results
    validation.ipynb        solver validation (Tests 1–7) and entry table
    backtest.ipynb          simulation study
reports/                    notebooks that present the stored results
    validation_results.ipynb
    backtest_results.ipynb
results/
    validation/             results of Tests 1–7
    backtest/               results of the four experiments
```

## Reproducing the results

```
pip install -r requirements.txt
```

1. Run `experiments/validation.ipynb` to compute all solver tests and the entry table
   (`data/mtp_entry_table.csv`); results are written to `results/validation/`.
2. Run `experiments/backtest.ipynb` to run the four experiments; results are written to
   `results/backtest/`.
3. Open `reports/validation_results.ipynb` and `reports/backtest_results.ipynb`, which only
   load the stored results.

All notebooks are run from their own folder and add the project root to the Python path.

## References

- Lin, Y.-X., McCrae, M., & Gulati, C. (2006). Loss protection in pairs trading through
  minimum profit bounds: A cointegration approach. *Journal of Applied Mathematics and
  Decision Sciences*, 2006, 1–14.
- Puspaningrum, H., Lin, Y.-X., & Gulati, C. M. (2010). Finding the optimal pre-set
  boundaries for pairs trading strategy based on cointegration technique. *Journal of
  Statistical Theory and Practice*, 4(3), 391–419.

## Origin of ideas and use of AI tools

**From the literature** (see References): the MTP criterion and the computation of the
expected trade and inter-trade durations of a stationary AR(1) spread with constant φ
and σ via integral equations.

**Developed in this project:** the extension to time-varying φ and σ, i.e. re-calibrating
the MTP entry when the spread parameters change; the analytic derivatives of TD, ITD and
MTP as a first approach to it; the re-calibration via the entry table and the σ-scaling
property; the validation of the solver and the production entry; and the simulation study
with static, dynamic and oracle strategies in an event-driven backtester. The project
focused on implementation, validation and a controlled simulation study; a systematic
literature review was out of scope.

**Use of AI tools.** AI assistants were used as a sparring partner throughout the project:
for discussing mathematical questions (derivations, error analysis, statistical
evaluation), for code review, for designing tests and experiments, and for writing the
texts. All results were run, checked and interpreted by the author.