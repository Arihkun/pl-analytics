# Case Study: Honest Out-of-Time Premier League Outcome Modelling

## Overview
This project estimates calibrated probabilities for English Premier League match outcomes (Home win, Draw, Away win) and benchmarks them out-of-time against closing bookmaker-implied probabilities. Rather than optimizing for flashy headline accuracy or betting ROI, the pipeline follows credit-risk-grade evaluation: strict temporal separation, frozen development-based model selection, reliability calibration, and bootstrap uncertainty intervals.

## Data & Evaluation Protocol
- **Source:** 21 seasons (2005/06–2025/26, 7,980 matches, 44 canonical teams) from [Football-Data.co.uk](https://www.football-data.co.uk/englandm.php) (`E0.csv`). The project owner confirmed Football-Data.co.uk as the project data source on 2026-12-02 (without claiming separate legal redistribution rights).
- **Development vs. Holdout Split:**
  - **Development (`<= 2021/22`):** Elo tuning (`K=10`, `home_advantage=30`, `season_retention=1.00`, dev RPS `0.206773`), hyperparameter selection, and headline model selection were performed on expanding validation over `2019/20–2021/22` (1,140 fixtures).
  - **Holdout (`2022/23–2025/26`):** Walk-forward expanding retraining ending in the prior season across 1,520 fixtures, evaluated against proportional-normalized `market_average_closing` probabilities.
  - **Note on first holdout inspection:** Baseline historical-frequency and market-benchmark scores on `2022/23–2025/26` were first inspected on 2026-12-02 (recorded in `docs/PROGRESS.md`). All model choices and the headline model freeze were made strictly on development validation without using test-period scores.

## Headline Results (2022/23–2025/26, N = 1,520)

| Model | RPS | Log Loss | Brier | Accuracy | Macro ECE |
|---|---:|---:|---:|---:|---:|
| Market Benchmark (Avg Closing) | 0.194716 | 0.960310 | 0.570215 | 55.13% | 0.0163 |
| **Logistic Regression (Engineered, raw — Frozen Headline)** | **0.200953** | **0.982944** | **0.585486** | **52.96%** | **0.0198** |
| Logistic Regression (Engineered, calibrated) | 0.200804 | 0.982189 | 0.585053 | 52.96% | 0.0155 |
| LightGBM (raw) | 0.200759 | 0.983536 | 0.584846 | 53.49% | 0.0188 |
| XGBoost (raw) | 0.201563 | 0.985659 | 0.586089 | 53.49% | 0.0185 |
| Elo + Logistic (raw) | 0.202745 | 0.984711 | 0.587188 | 53.16% | 0.0164 |
| Poisson Goals (raw) | 0.216338 | 1.026066 | 0.613687 | 50.53% | 0.0254 |
| Historical Frequency (Naive) | 0.231494 | 1.067719 | 0.645830 | 44.47% | 0.0106 |

- **Paired Bootstrap Difference (Headline − Market, 2,000 replicates, seed 42):** RPS `+0.006237` (95% CI `[+0.003855, +0.008610]`).
- **Shuffled-Label Sanity Check (Dev):** Shuffling training labels degraded `logistic_engineered` RPS to `0.242003` (worse than the `0.238146` naive baseline).

## Limitations
1. **Information asymmetry:** Models use only pre-kickoff Elo, rolling match/shot form, rest days, and season stage—no lineups, injuries, suspensions, transfers, or market liquidity.
2. **Bootstrap independence assumption:** Match-level paired bootstrap resampling treats fixtures as independent rather than block-resampling by matchweek.
3. **Educational scope:** This analysis is strictly educational and is not betting advice.
