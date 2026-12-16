# Premier League Match Outcome Model & Dashboard

An out-of-time calibrated probability modelling pipeline and static Next.js dashboard evaluating English Premier League match outcomes (Home win / Draw / Away win) against closing bookmaker-implied probabilities.

> **Educational analysis only:** This project is a statistical and machine-learning portfolio exercise. It does **not** provide betting advice, tips, or staking strategies.

## Data Attribution
Match results, shot statistics, and closing market-average odds (`E0.csv`, seasons 2005/06–2025/26) are sourced from [Football-Data.co.uk](https://www.football-data.co.uk/englandm.php), confirmed by the project owner as the primary data source.

## Reproducible Local Commands

### Python Environment & Checks (PowerShell)
```powershell
python -m pip install -r requirements.lock
python -m pip install --no-deps --no-build-isolation -e .
python -m ruff check .
python -m pytest -q
```

### Pipeline Stages
With `make` (Linux/macOS/WSL) or PowerShell:
```powershell
# Using Make
make data
make features
make train
make evaluate
make export

# Or directly in PowerShell
python phase2_data.py build --benchmark-source market_average_closing
$env:PYTHONPATH = "src"
python -m pl_model.pipeline --stage all
```

### Static Dashboard (`dashboard/`)
```powershell
Set-Location dashboard
npm ci
npm run lint
npm run typecheck
npm run test
npm run build
```

## Documentation
- [Progress Log](docs/PROGRESS.md)
- [Feature Registry](docs/features.md)
- [Artifact Schema](docs/artifact_schema.md)
- [Case Study](docs/case_study.md)
- [Deployment & CI/CD](docs/deployment.md)
