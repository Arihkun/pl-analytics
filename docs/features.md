# Feature Registry and Artifact Schemas

All features are computed strictly **as-of kick-off** in daily batches (`match_date` grouped). Every pre-match feature for all fixtures on a given date is read **before** any result or post-match statistic from that date is applied to team state.

No bookmaker odds columns are used as model inputs.

## 1. Feature Registry (`data/processed/features.parquet`)

| Feature group | Columns | Definition | Cold start / missingness rule |
|---|---|---|---|
| Identifiers | `fixture_id`, `season`, `match_date` | Unique match key, 4-char season code, date | Non-null |
| Elo ratings | `home_elo`, `away_elo`, `elo_difference` | Pre-match Elo (`K=10.0`, `home_advantage=30.0`, `season_retention=1.00`), `elo_difference = home_elo + 30.0 - away_elo` | New teams start at `1500.0` |
| Sample counts & flags | `home_prior_matches`, `away_prior_matches`, `home_is_cold_start`, `away_is_cold_start`, `home_venue_prior_matches`, `away_venue_prior_matches`, `home_has_rest_days`, `away_has_rest_days` | Prior match counts and binary cold-start / missingness indicators | `0` or `1` integer |
| Rolling 5 / 10 form | `{home,away}_roll{5,10}_{points,goals_for,goals_against,shots_for,shots_against,sot_for,sot_against}` | Mean over team's last 5 or 10 prior matches across both venues | `NaN` when `prior_matches == 0` (tree models handle natively; logistic pipeline uses train-fold median imputation) |
| Exponential form | `{home,away}_ewm_{points,goals_for,goals_against,shots_for,sot_for}` | Exponentially weighted moving average (`alpha = 0.20`) initialized on first completed match | `NaN` when `prior_matches == 0` |
| Venue-specific rolling 5 | `home_venue_roll5_{points,goals_for,goals_against}`, `away_venue_roll5_{points,goals_for,goals_against}` | Mean over home team's last 5 prior home matches / away team's last 5 prior away matches | `NaN` when `venue_prior_matches == 0` |
| Rest & congestion | `home_rest_days`, `away_rest_days`, `rest_days_diff`, `home_matches_14d`, `away_matches_14d` | Days since previous match and count of matches in strictly preceding 14 days | `rest_days` and `rest_days_diff` are `NaN` when no prior match; `matches_14d` is `0` |
| Season stage | `home_season_matches`, `away_season_matches`, `season_stage` | Matches played in current season prior to `match_date`; `season_stage = (home + away) / 76.0` | `0` at start of season |

## 2. Artifact Schemas (`artifacts/`)

- `artifacts/elo_trajectories.json`: Array of `{fixture_id, season, match_date, home_team, away_team, result, home_elo, away_elo, elo_difference}`.
- `artifacts/model_selection.json`: Development (`<= 2122`) tuning results on expanding validation (`1920`, `2021`, `2122`), selected hyperparameters per family, raw and temperature-calibrated development metrics, frozen `headline_model`, and `shuffled_label_sanity` metrics.
- `artifacts/predictions.parquet`: One row per `(fixture_id, model_family)` across the 1,520 test fixtures (`2223`–`2526`) with `raw_{home,draw,away}`, `cal_{home,draw,away}`, `market_{home,draw,away}`, and `result`.
- `artifacts/evaluation_summary.json`: Seasonal (`2223`–`2526`) and overall (`1,520` fixtures) RPS, log-loss, Brier, and accuracy for `market_benchmark` and every model family (`raw` and `calibrated`).
- `artifacts/calibration.json`: One-vs-rest 10-bin reliability diagrams (`bin_lower`, `bin_upper`, `count`, `mean_pred`, `observed_freq`), per-class ECE, and `macro_ece` for `H`, `D`, `A`.
- `artifacts/bootstrap_cis.json`: Paired seeded match bootstrap (2,000 replicates, `seed=42`) 95% confidence intervals (`mean_diff`, `ci_low`, `ci_high`) for `(model - market)` across `rps`, `log_loss`, `brier`, and `accuracy`.
- `artifacts/run_manifest.json`: Run timestamp, Python/package versions, frozen Elo and headline model configuration, test fixture count, and artifact inventory.
