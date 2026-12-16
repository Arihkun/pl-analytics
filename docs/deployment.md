# Deployment & CI/CD Setup Guide

This project uses GitHub Actions for continuous integration and Cloudflare Pages Direct Upload for static hosting of `dashboard/out/`.

> **Current status:** CI/CD workflows and static build verification have been prepared locally. Live GitHub Actions execution and Cloudflare Pages deployment have **not** yet been run or verified against a remote repository.

## 1. CI/CD Workflow (`.github/workflows/ci-cd.yml`)

- **Pull requests & pushes to `main`:**
  - `python-ci`: Installs `requirements.lock` + editable package on Python 3.10, runs `python -m ruff check .` and fixture-only `python -m pytest -q` (does not download source CSVs or retrain models).
  - `dashboard-ci`: Runs `npm ci`, `npm run lint`, `npm run typecheck`, `npm run test`, and `npm run build` in `dashboard/`, then uploads `dashboard/out` as a workflow artifact.
- **Pushes to `main` only (`deploy` job):**
  - Requires both `python-ci` and `dashboard-ci` to pass.
  - Gated by the GitHub `production` environment.
  - Downloads `dashboard/out` and deploys using pinned `wrangler@4.173.1`.

## 2. Manual Setup Required Before First Push

1. **Create Cloudflare Pages project:**
   - In the Cloudflare dashboard, open **Workers & Pages → Create → Pages → Direct Upload**.
   - Record your **Account ID** and **Project Name**.
2. **Create Cloudflare API token:**
   - Create a token with permission **Account → Cloudflare Pages → Edit**.
3. **Configure GitHub repository settings:**
   - Create a GitHub Environment named `production` (optionally with required reviewers).
   - Under **Settings → Secrets and variables → Actions**:
     - Secret: `CLOUDFLARE_API_TOKEN`
     - Variable: `CLOUDFLARE_ACCOUNT_ID`
     - Variable: `CLOUDFLARE_PAGES_PROJECT`
4. **Commit static artifacts:** Ensure `artifacts/dashboard_bundle.json` (and supporting `artifacts/` files) are committed so `dashboard-ci` can build `dashboard/out` without retraining.
