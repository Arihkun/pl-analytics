import { MODEL_LABELS } from "@/lib/bundle";
import { loadDashboardBundle } from "@/lib/loader";

export default function MethodologyPage() {
  const bundle = loadDashboardBundle();
  const { elo_parameters, headline_model, shuffled_label_sanity, n_total_fixtures, n_test_fixtures } =
    bundle.metadata;

  return (
    <div className="space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-xl font-semibold text-slate-900">Methodology &amp; Limitations</h1>
        <p className="mt-2 text-sm leading-relaxed text-slate-600">
          This project applies credit-scoring-grade out-of-time validation and probability
          calibration to English Premier League match outcomes (Home win / Draw / Away win).
          Success is measured by honest, well-calibrated probability estimates rather than beating
          closing bookmaker odds.
        </p>
      </section>

      <div className="grid gap-6 md:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">1. Data Source &amp; Benchmark</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
            <li>
              <strong>Source:</strong>{" "}
              <a
                href="https://www.football-data.co.uk/englandm.php"
                target="_blank"
                rel="noreferrer"
                className="font-medium text-slate-800 underline underline-offset-2"
              >
                Football-Data.co.uk
              </a>{" "}
              Premier League (<code className="rounded bg-slate-100 px-1 text-xs">E0</code>) CSVs
              from 2005/06 through 2025/26 ({n_total_fixtures.toLocaleString()} matches, 44
              canonical team keys).
            </li>
            <li>
              <strong>Market benchmark:</strong> Market-average closing odds (
              <code className="rounded bg-slate-100 px-1 text-xs">AvgCH/AvgCD/AvgCA</code>)
              normalized proportionally to remove the overround across all{" "}
              {n_test_fixtures.toLocaleString()} holdout fixtures.
            </li>
            <li>
              <strong>No odds in main models:</strong> Bookmaker odds are strictly excluded from
              model inputs so the comparison against the market remains meaningful.
            </li>
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">2. Out-of-Time Protocol</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
            <li>
              <strong>Development window (≤ 2021/22):</strong> Elo grid search (selected{" "}
              <code className="rounded bg-slate-100 px-1 text-xs">
                K={elo_parameters.k_factor}, home={elo_parameters.home_advantage}, retention=
                {elo_parameters.season_retention.toFixed(2)}
              </code>
              ), model hyperparameter selection, and headline model freeze (
              <strong>{MODEL_LABELS[headline_model.family]}</strong>, {headline_model.variant}, dev
              RPS <span className="tabular-nums">{headline_model.dev_rps.toFixed(6)}</span>) were
              finalized on expanding validation over 2019/20–2021/22.
            </li>
            <li>
              <strong>Holdout test period (2022/23–2025/26):</strong> Walk-forward expanding
              retraining ending in the prior season. Temperature scaling is fitted only on
              strictly earlier out-of-sample predictions.
            </li>
            <li>
              <strong>Uncertainty:</strong> 95% confidence intervals use 2,000 paired match-level
              bootstrap replicates (seed 42), treating fixtures as independent.
            </li>
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">3. Leakage Controls</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
            <li>
              <strong>Daily as-of batching:</strong> Features for all matches on a given{" "}
              <code className="rounded bg-slate-100 px-1 text-xs">match_date</code> are read before
              any same-day results or post-match statistics are applied to team state.
            </li>
            <li>
              <strong>Automated unit checks:</strong> Tests assert invariance to removing or
              changing future matches, input row ordering, and same-day match outcomes.
            </li>
            <li>
              <strong>Shuffled-label sanity check:</strong> Shuffling training labels on
              development data degrades{" "}
              <code className="rounded bg-slate-100 px-1 text-xs">
                {shuffled_label_sanity.family}
              </code>{" "}
              RPS to{" "}
              <span className="tabular-nums font-medium">
                {shuffled_label_sanity.metrics.rps.toFixed(6)}
              </span>{" "}
              (worse than the{" "}
              <span className="tabular-nums">
                {shuffled_label_sanity.baseline_dev_rps.toFixed(6)}
              </span>{" "}
              historical-frequency baseline).
            </li>
          </ul>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">4. Limitations &amp; Disclaimer</h2>
          <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-slate-600">
            <li>
              <strong>Unobserved information:</strong> The pipeline has no access to starting
              lineups, player injuries, suspensions, transfer activity, managerial changes, or
              tactical matchups—all of which are priced into closing bookmaker odds.
            </li>
            <li>
              <strong>Promoted teams:</strong> Newly promoted clubs start at Elo 1500.0 with
              explicit cold-start indicators and missingness flags until match history accumulates.
            </li>
            <li>
              <strong>Not betting advice:</strong> This dashboard is an educational statistical
              and machine-learning portfolio study. It does not provide betting tips, staking
              strategies, or financial/wagering recommendations.
            </li>
          </ul>
        </section>
      </div>
    </div>
  );
}
