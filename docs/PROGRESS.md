# Project progress

Current work is dashboard and CI/CD preparation. The owner approved proceeding with frozen model results and deferred additional tuning. Codex verified editable installation, CLI loading, 32 passing tests and a clean Ruff check.

## Phase 1 · Setup

- [x] Create the folder scaffold and initial documentation.
- [ ] [T-1.1 Python tooling](../tasks/T-1.1-python-tooling.md). Ready for handoff.

## Phase 2 · Data

- [x] Download and check 21 season CSVs from 2005/06 through 2025/26. Each folder contains `E0.csv` with 380 matches, for 7,980 matches total. Basic checks found no duplicate home/away fixtures within a season and no rows outside division E0. The 2019/20 season includes 66 matches in July 2020 and ends on 26 July. [Premier League season review](https://www.premierleague.com/en/news/1751648)
- [x] Save [`notes.txt`](https://football-data.co.uk/notes.txt) in `data/raw/`.
- [x] Document [season coverage](data_coverage.md), the [Parquet schema](data_dictionary.md), and the [benchmark method](methodology.md).
- [x] Verify generated Parquet files. The match file has 7,980 unique fixtures. The benchmark has 1,520 matching test fixtures, and the probabilities sum to 1 within floating-point tolerance.
- [x] Confirm the project data source with the owner. The owner confirmed Football-Data.co.uk on 2026-12-02.
- [x] [T-2.1 Source and coverage](../tasks/T-2.1-source-and-coverage.md). Coverage and column definitions are documented, and the owner confirmed the source.
- [x] [T-2.2 Ingest and validation](../tasks/T-2.2-ingest-and-validation.md). The rebuilt Parquet contains 7,980 unique fixtures and 44 team keys.
- [x] [T-2.3 Market benchmark](../tasks/T-2.3-market-benchmark.md). All 1,520 benchmark fixtures match the test-period fixtures. The build uses market-average closing odds, and each probability triplet sums to 1 within floating-point tolerance.
- [x] Verify ingest and benchmark tests. The owner ran both test files and reported 11 passed with two warnings.
- [x] Owner approved the verified data and benchmark for Phase 3.

## Phase 3 · Baselines and Elo

- [x] [T-3.1 Historical-frequency baseline](../tasks/T-3.1-historical-frequency-baseline.md). Benchmark ID guards are present. The owner's repeat run scored 1,520 fixtures with unchanged metrics.
- [x] Record first walk-forward results for the historical-frequency baseline and market.
- [x] T-3.2 Elo tuning and evaluation. Development grid selected K=10, home advantage=30, retention=1.00, RPS=0.206773. Raw test RPS=0.202745.

## Phases 4 and 5

- [x] Daily as-of feature builder and feature registry.
- [x] Compare historical frequency, Elo, Poisson, engineered logistic, LightGBM and XGBoost using development-only selection.
- [x] Export raw/calibrated predictions, reliability bins, ECE and paired match-bootstrap confidence intervals.
- [x] Development shuffled-label sanity run. RPS 0.242003 compared with historical baseline 0.238146.
- [x] Owner model-results review. Proceed with frozen results and defer additional tuning.

## Remaining deliverables

- [x] Validate dashboard artifact schemas and build all six static pages. Codex reran 40 Python tests, Ruff, frontend lint/typecheck, 4 Vitest tests, and Next static build.
- [x] Verify editable Python installation and local CLI execution. Build dependencies wheel and setuptools are pinned. Fresh-machine full retraining remains unverified.
- [x] Prepare GitHub Actions CI and gated Cloudflare Pages CD. Live workflow and deployment remain unverified.
- [x] Complete README, artifact schema, deployment guide and portfolio case-study draft.
- [x] Browser smoke checks on the latest build. Six routes returned HTTP 200, no JavaScript errors, mobile width 390 had no page overflow, and season filter 2223 returned 380 fixtures.
- [ ] Owner publication checkpoint.

## Decisions

- 2026-12-15. Owner authorized direct code edits and local execution with Codex supervising Antigravity. Antigravity implemented model pipeline and Codex independently ran pytest and Ruff. First review of the new final-period model scores selected engineered logistic raw using development RPS 0.206168. Test RPS 0.200953 versus market 0.194716; paired match-bootstrap difference 0.006237, 95% CI [0.003855, 0.008610]. The selected model remains fixed despite LightGBM's slightly lower test RPS. Match bootstrap assumes independent resampled fixtures.
- 2026-12-02. First inspection of final-period scores from the owner's baseline run. Each test season scored 380 fixtures using an expanding training window ending in the previous season. Across 1,520 fixtures, baseline vs market scores were RPS 0.231494 vs 0.194716, log loss 1.067719 vs 0.960310, Brier 0.645830 vs 0.570215, and accuracy 44.47% vs 55.13%.
- 2026-11-27. Keep the initial setup documentation-only and defer implementation to scoped tasks.
- 2026-11-27. Plan GitHub Actions for checks and Cloudflare Pages Direct Upload for deployment after CI passes. Enable publication after the owner checkpoint.

## Before connecting GitHub

- [x] Remote returned no refs. Initialized local Git main with origin https://github.com/Arihkun/pl-analytics.git. No commit or push performed. Remote visibility remains unverified.

## Deployment handoff

- [ ] Owner approval to publish.
- [ ] Cloudflare Pages project, account ID, and scoped API token configured through account settings.
- [ ] GitHub production environment and repository secrets/variables configured.
- [ ] Commit/push and verify actual GitHub CI and Cloudflare deployment.

Production npm audit reports zero vulnerabilities. Antigravity reported one remaining high advisory in a transitive development-only tar dependency. Full clean-machine retraining and live CI/CD have not been verified. Orca browser use is disabled; Codex used headless Edge through Playwright for local browser checks.
