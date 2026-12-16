# MASTER PROMPT — Premier League Match Outcome Model + Dashboard

> Paste this whole file into Codex at the start of the project. Then save the "Operating protocol" and "Hard rules" sections into `AGENTS.md` in the repo root so every future session re-reads them.

---

## 0. Context

The human owner is a Risk & Data Scientist (Jakarta) building a **public portfolio project** about football analytics. Their strengths: Python, LightGBM, scikit-learn, DuckDB, Parquet, FastAPI, Next.js/TypeScript, credit-scoring methodology (calibration, out-of-time validation, Brier score). The portfolio site is arih.ai.id (English, clean, case-study style). The project must read like a credit-risk-grade modelling exercise applied to football: **honest evaluation over flashy accuracy**.

The owner works on this in spare time, in short irregular sessions. The project must therefore be resumable at any point from files alone.

## 1. Operating protocol (Codex = orchestrator, Antigravity = executor)

**Codex (orchestrator) responsibilities**
- Own the plan, task breakdown, acceptance criteria, and review. Do not write bulk implementation code yourself; delegate it.
- Create one task file per task in `tasks/` (`T-<phase>.<n>-<slug>.md`) containing: goal, inputs, exact files to create/modify, acceptance criteria, commands to verify. Each task must be small (one commit, roughly 1–2 hours of agent work).
- After the executor reports done: review the diff, run the verification commands, and either mark the task `DONE` or write specific rework instructions. Never mark DONE on the executor's word alone.
- Maintain `docs/PROGRESS.md`: current phase, task status table, decisions log (with date and rationale), open questions for the human, known issues.

**Antigravity (executor) responsibilities**
- Implement exactly one task file at a time. Stay inside the files listed in the task. If something requires going outside scope, stop and report back to the orchestrator instead of improvising.
- Run the verification commands yourself and paste real output in your report. Never claim a test passes without running it.
- Report format: what changed, how it was verified (commands + output summary), anything surprising, anything that deviates from the task.

**Session start ritual (both agents):** read `AGENTS.md`, `docs/PROGRESS.md`, and the current task file before doing anything.

**Stop and ask the human (do not guess) when:**
- a data source is unavailable, blocked, or its terms look restrictive;
- a modelling choice would change the evaluation protocol in section 5;
- results look too good (see leakage rules) — assume a bug first;
- anything involves publishing, deploying, or credentials.

**Human checkpoints (mandatory pauses):** end of Phase 2 (data review), end of Phase 5 (model results review), before Phase 8 (publishing).

## 2. Goal and non-goals

**Goal:** Predict English Premier League match outcomes (Home win / Draw / Away win) as **calibrated probabilities**, evaluate them rigorously out-of-time against bookmaker-implied probabilities, and present everything in a Next.js dashboard plus a written case study.

**Success is NOT "beat the bookmakers".** Matching the closing market is already a strong result; being worse but well-calibrated and honestly reported is acceptable. Overclaiming is the failure mode.

**Non-goals:** betting advice, tips, staking strategies, ROI claims, live betting, player-level or tracking-data modelling, xG modelling (planned as a *later* separate module, out of scope now). The dashboard and README must state clearly that this is an educational analysis and not betting advice.

## 3. Data

**Primary source:** football-data.co.uk, England / Premier League (`E0`) season CSVs. Confirm the real download URLs from the site's England page (`https://www.football-data.co.uk/englandm.php`) rather than hardcoding patterns blindly; the per-season CSV URL pattern is typically `https://www.football-data.co.uk/mmz4281/<SSYY>/E0.csv` (e.g. `2425`), but verify. Read the site's column notes file and terms/credit requirements and cite the source in the README and dashboard footer.

**Scope:** from 2005/06 (or earliest season with consistent columns) through the latest completed season, 2025/26. The 2026/27 season is in progress; keep it out of training/evaluation (optionally use for a clearly-labelled "recent matches" view later, as a stretch).

**Known gotchas to handle explicitly (verify each, do not assume):**
- Date format differs across seasons (2-digit vs 4-digit year); some seasons lack a `Time` column.
- Odds columns change over time (Bet365 `B365*`, Pinnacle `PS*`, closing `*C*` columns, averages/maxima). Build a **per-season column coverage matrix** and save it to `docs/data_coverage.md`.
- Possible encoding issues and trailing blank rows.
- Team names are abbreviated (e.g. "Man United", "Nott'm Forest"); build a canonical team-key mapping table, checked for completeness.

**Storage:** raw CSVs → `data/raw/` (never edited, gitignored if large but with a download script); cleaned → Parquet in `data/processed/`; query layer with DuckDB. Include a data dictionary (`docs/data_dictionary.md`) and automated quality checks (row counts per season = 380 matches except known exceptions, no duplicate fixtures, result consistent with goals, odds > 1.0, no future dates).

**Benchmark probabilities:** convert closing odds to implied probabilities and remove the overround. Start with proportional normalisation; document the method; optionally add Shin as a sensitivity check. Preference order for the benchmark odds: Pinnacle closing → market-average closing → Bet365 (document which was used per season and keep the choice constant within the headline comparison).

## 4. Repository structure

```
.
├── AGENTS.md
├── README.md
├── Makefile                  # make data | features | train | evaluate | export | test
├── pyproject.toml            # pinned deps
├── data/{raw,processed}/
├── src/pl_model/
│   ├── ingest/               # download, parse, validate
│   ├── features/             # as-of feature builders
│   ├── models/               # elo, poisson, logistic, gbm
│   ├── evaluation/           # metrics, calibration, backtest, benchmark
│   └── export/               # JSON artifacts for dashboard
├── tests/                    # incl. leakage tests
├── notebooks/                # EDA only, no logic that the pipeline depends on
├── artifacts/                # exported JSON/Parquet consumed by dashboard
├── tasks/                    # one file per task
├── docs/{PROGRESS.md,data_coverage.md,data_dictionary.md,methodology.md}
└── dashboard/                # Next.js app
```

## 5. Evaluation protocol (fixed — do not change without asking the human)

- **Time-based only.** No random splits anywhere.
- **Development period:** seasons up to 2021/22 (feature design, hyperparameter tuning, calibration fitting using inner time-ordered validation).
- **Final test period:** 2022/23 – 2025/26. For each test season, retrain on all prior seasons (walk-forward / expanding window) and predict that season. Never tune on the test period. Record any look at test-period results in the decisions log.
- **Metrics (all reported with the benchmark alongside):** ranked probability score (RPS, primary since outcomes are ordered), multiclass log-loss, multiclass Brier score, plus accuracy as a secondary, non-headline number.
- **Calibration:** reliability diagrams per outcome class (one-vs-rest) with bin counts, and expected calibration error. Calibrators (isotonic or Platt/temperature) are fitted only on time-ordered validation data, never on the test season.
- **Uncertainty:** bootstrap confidence intervals for metric differences vs the benchmark (resample matches, or blocks of matchweeks). State plainly when differences are within noise (~1,520 test matches is a small sample).
- **Model "with odds" variants** (odds as features) are allowed only as clearly separate, labelled experiments. The **main model must not use odds as inputs**, so that comparison with the market is meaningful.

## 6. Modelling plan

Baselines → complexity, each justified by the metrics:
1. Naive: historical home/draw/away frequencies.
2. Elo with home advantage and goal-difference scaling; season carry-over with regression to the mean.
3. Poisson goals model (team attack/defence strengths); Dixon–Coles adjustment as an optional extension.
4. Multinomial logistic regression on engineered features.
5. LightGBM and XGBoost (tuned with time-ordered CV), then calibrated.
6. **Stretch only, after everything else is done:** a small LSTM over team form sequences as an ablation. Report it honestly even if it does not help.

**Features (all strictly as-of kick-off):** pre-match Elo (home, away, diff); rolling and exponentially-weighted form (points, goals for/against, shots, shots on target) over several windows; home/away splits; rest days and fixture congestion proxies; season stage; handling of promoted teams and the first matches of a season (explicit, documented rule); head-to-head only if it demonstrably helps. Keep a feature registry (`docs/features.md`) with definition and the as-of rule for each feature.

## 7. Leakage rules (hard rules)

1. A feature for match *i* may use only information from matches strictly before match *i*'s kick-off.
2. Same-day matches: do not let one match's result inform another match on the same date unless kick-off order is verifiable; default to excluding same-day information.
3. Post-match statistics of the match being predicted (shots, cards, corners, etc.) are never features for that match.
4. **Mandatory automated leakage tests:** (a) removing or shuffling all rows after match *i* must not change match *i*'s features; (b) train/test season boundaries asserted in code; (c) a "shuffled labels" sanity run should give performance at baseline level.
5. If a model performs suspiciously well against the market, assume a leak and investigate before reporting anything.

## 8. Dashboard (Next.js + TypeScript + Tailwind)

**Architecture:** the Python pipeline exports static JSON/Parquet-derived artifacts to `artifacts/`; the dashboard reads those at build time (static export). No live backend required. A FastAPI endpoint is an optional stretch, not part of the core.

**Pages:**
1. **Overview** — headline metrics for the final test period: model vs benchmark (RPS, log-loss, Brier) with confidence intervals, and a plain-language verdict.
2. **Model comparison** — table of all models, walk-forward results by season, chart of metric by season.
3. **Calibration** — reliability diagrams per class for the main model and benchmark.
4. **Match explorer** — filter by season/team; for each match show predicted H/D/A probabilities, benchmark probabilities, actual result.
5. **Team view** — Elo trajectory and rolling form for a selected team.
6. **Methodology & limitations** — data source and attribution, evaluation protocol, leakage controls, what the model cannot know (injuries, lineups, transfers), not-betting-advice disclaimer.

**Design:** clean, restrained, consistent with a professional data-science portfolio (light theme, strong typography, no gimmicks). Responsive, accessible (contrast, labelled charts), fast. Charts via a lightweight library (e.g. Recharts or Visx). Provide a short English UI copy.

## 9. Quality bar

- Reproducible: `make data && make features && make train && make evaluate && make export` runs end-to-end from a clean checkout; fixed seeds; pinned dependencies.
- Tests with `pytest`, including the leakage tests; type hints on public functions; `ruff` for linting.
- Dashboard: `npm run build` passes with no type errors; basic component/data-loading tests.
- Small, meaningful commits, one per task, with clear messages.
- No secrets in the repo.

## 10. Phases

| Phase | Output | Human checkpoint |
|---|---|---|
| 1. Setup | repo skeleton, tooling, AGENTS.md, PROGRESS.md, Makefile | — |
| 2. Data | ingest, cleaning, team mapping, quality checks, coverage matrix, data dictionary, benchmark probabilities | **Yes** |
| 3. Baselines & Elo | naive, Elo, evaluation harness, first walk-forward results | — |
| 4. Features | as-of feature pipeline + leakage tests + feature registry | — |
| 5. Models | logistic, Poisson, LightGBM, XGBoost, calibration, bootstrap CIs, full comparison | **Yes** |
| 6. Export | JSON artifacts + schema docs | — |
| 7. Dashboard | all six pages, static build | — |
| 8. Documentation & publish | README, methodology doc, case-study draft for the portfolio, deployment | **Yes** (before publishing) |
| 9. Stretch | LSTM ablation, fixtures view, FastAPI endpoint | optional |

## 11. Definition of done

- Final-period results vs benchmark reported with CIs and an honest written interpretation (including limitations and negative findings).
- All leakage tests passing; calibration shown; protocol in section 5 followed with no deviations or with each deviation recorded in the decisions log.
- Dashboard builds and is deployable; README explains how to reproduce.
- A draft case study (problem, data, method, results, limitations, what I'd do next) written in the same style as the owner's existing credit-scoring case study, ready to paste into the portfolio.

## 12. Your first actions, Codex

1. Read this file fully. Do not write implementation code yet.
2. Create `AGENTS.md` (from sections 1 and 7 plus this file's rules), `docs/PROGRESS.md`, and the `tasks/` folder.
3. Break **Phase 1 and Phase 2** into task files with acceptance criteria and hand the first task to Antigravity.
4. Before starting, list any ambiguities or risks you see in this brief (especially around data availability and terms) and ask the human only what is genuinely blocking.
