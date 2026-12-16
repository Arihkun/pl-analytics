import Link from "next/link";
import { MODEL_LABELS, SEASON_LABELS } from "@/lib/bundle";
import { loadDashboardBundle } from "@/lib/loader";

export default function OverviewPage() {
  const bundle = loadDashboardBundle();
  const { headline_model, shuffled_label_sanity, elo_parameters, n_test_fixtures } =
    bundle.metadata;

  const headlineEval = bundle.evaluation[headline_model.family][headline_model.variant];
  const marketEval = bundle.evaluation.market_benchmark;
  const baselineEval = bundle.evaluation.historical_freq.raw;

  const headlineOverall = headlineEval.overall;
  const marketOverall = marketEval.overall;
  const baselineOverall = baselineEval.overall;

  const headlineBoot =
    bundle.bootstrap_cis[headline_model.family][`${headline_model.variant}_vs_market`];

  const headlineEce =
    bundle.calibration[headline_model.family][headline_model.variant].macro_ece;
  const marketEce = bundle.calibration.market_benchmark.macro_ece;

  const kpis = [
    {
      label: "Ranked Probability Score (Primary)",
      model: headlineOverall.rps.toFixed(6),
      market: marketOverall.rps.toFixed(6),
      diff: `${headlineBoot.rps.mean_diff >= 0 ? "+" : ""}${headlineBoot.rps.mean_diff.toFixed(6)}`,
      ci: `[${headlineBoot.rps.ci_low >= 0 ? "+" : ""}${headlineBoot.rps.ci_low.toFixed(6)}, ${headlineBoot.rps.ci_high >= 0 ? "+" : ""}${headlineBoot.rps.ci_high.toFixed(6)}]`,
      note: "Lower is better",
    },
    {
      label: "Multiclass Log Loss",
      model: headlineOverall.log_loss.toFixed(6),
      market: marketOverall.log_loss.toFixed(6),
      diff: `${headlineBoot.log_loss.mean_diff >= 0 ? "+" : ""}${headlineBoot.log_loss.mean_diff.toFixed(6)}`,
      ci: `[${headlineBoot.log_loss.ci_low >= 0 ? "+" : ""}${headlineBoot.log_loss.ci_low.toFixed(6)}, ${headlineBoot.log_loss.ci_high >= 0 ? "+" : ""}${headlineBoot.log_loss.ci_high.toFixed(6)}]`,
      note: "Lower is better",
    },
    {
      label: "Multiclass Brier Score",
      model: headlineOverall.brier.toFixed(6),
      market: marketOverall.brier.toFixed(6),
      diff: `${headlineBoot.brier.mean_diff >= 0 ? "+" : ""}${headlineBoot.brier.mean_diff.toFixed(6)}`,
      ci: `[${headlineBoot.brier.ci_low >= 0 ? "+" : ""}${headlineBoot.brier.ci_low.toFixed(6)}, ${headlineBoot.brier.ci_high >= 0 ? "+" : ""}${headlineBoot.brier.ci_high.toFixed(6)}]`,
      note: "Lower is better",
    },
    {
      label: "Match Outcome Accuracy (Secondary)",
      model: `${(headlineOverall.accuracy * 100).toFixed(2)}%`,
      market: `${(marketOverall.accuracy * 100).toFixed(2)}%`,
      diff: `${headlineBoot.accuracy.mean_diff >= 0 ? "+" : ""}${(headlineBoot.accuracy.mean_diff * 100).toFixed(2)} pp`,
      ci: `[${(headlineBoot.accuracy.ci_low * 100).toFixed(2)}, ${(headlineBoot.accuracy.ci_high * 100).toFixed(2)}] pp`,
      note: "Higher is better",
    },
  ];

  return (
    <div className="space-y-8">
      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-3xl space-y-2">
            <span className="inline-block rounded-full bg-teal-50 px-3 py-1 text-xs font-medium text-teal-800">
              Final Holdout Evaluation · {n_test_fixtures.toLocaleString()} Fixtures (2022/23–2025/26)
            </span>
            <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
              Honest Out-of-Time Evaluation Against Closing Market Odds
            </h1>
            <p className="text-sm leading-relaxed text-slate-600">
              Frozen headline model:{" "}
              <strong className="text-slate-900">
                {MODEL_LABELS[headline_model.family]} ({headline_model.variant})
              </strong>{" "}
              with <code className="rounded bg-slate-100 px-1 py-0.5 text-xs">C={headline_model.params.C}</code>,
              selected strictly on development validation (2019/20–2021/22, RPS{" "}
              <span className="tabular-nums font-medium">{headline_model.dev_rps.toFixed(6)}</span>)
              before inspecting any test-period scores.
            </p>
          </div>
          <div className="flex gap-2">
            <Link
              href="/comparison"
              className="rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
            >
              All Models
            </Link>
            <Link
              href="/matches"
              className="rounded-lg bg-slate-900 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-800"
            >
              Explore {n_test_fixtures.toLocaleString()} Matches
            </Link>
          </div>
        </div>
      </section>

      <section aria-label="Headline performance metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi) => (
          <div
            key={kpi.label}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs"
          >
            <p className="text-xs font-medium text-slate-500">{kpi.label}</p>
            <div className="mt-3 flex items-baseline justify-between">
              <div>
                <p className="text-[11px] uppercase tracking-wider text-teal-700">Headline Model</p>
                <p className="tabular-nums text-2xl font-semibold text-slate-900">{kpi.model}</p>
              </div>
              <div className="text-right">
                <p className="text-[11px] uppercase tracking-wider text-slate-500">Market</p>
                <p className="tabular-nums text-lg font-medium text-slate-700">{kpi.market}</p>
              </div>
            </div>
            <div className="mt-3 border-t border-slate-100 pt-2.5 text-xs text-slate-600">
              <p className="tabular-nums">
                Diff (Model − Market): <span className="font-medium text-slate-900">{kpi.diff}</span>
              </p>
              <p className="tabular-nums text-slate-500">95% CI: {kpi.ci}</p>
              <p className="mt-1 text-[11px] text-slate-400">{kpi.note}</p>
            </div>
          </div>
        ))}
      </section>

      <section className="grid gap-6 lg:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs lg:col-span-2">
          <h2 className="text-base font-semibold text-slate-900">Plain-Language Verdict</h2>
          <div className="mt-3 space-y-3 text-sm leading-relaxed text-slate-600">
            <p>
              Across 1,520 out-of-time Premier League fixtures from 2022/23 through 2025/26, the
              frozen <strong className="text-slate-900">Logistic Regression (Engineered)</strong>{" "}
              model reduces Ranked Probability Score by{" "}
              <span className="tabular-nums font-medium text-slate-900">
                {(baselineOverall.rps - headlineOverall.rps).toFixed(6)}
              </span>{" "}
              relative to the historical-frequency baseline (
              <span className="tabular-nums">{baselineOverall.rps.toFixed(6)}</span> →{" "}
              <span className="tabular-nums">{headlineOverall.rps.toFixed(6)}</span>) and achieves
              a macro Expected Calibration Error of{" "}
              <span className="tabular-nums font-medium text-slate-900">
                {headlineEce.toFixed(4)}
              </span>{" "}
              (market:{" "}
              <span className="tabular-nums">{marketEce.toFixed(4)}</span>).
            </p>
            <p>
              However, the closing market average remains significantly sharper (RPS{" "}
              <span className="tabular-nums font-medium text-slate-900">
                {marketOverall.rps.toFixed(6)}
              </span>
              ; 95% paired bootstrap CI for Model − Market is{" "}
              <span className="tabular-nums">
                [+{headlineBoot.rps.ci_low.toFixed(6)}, +{headlineBoot.rps.ci_high.toFixed(6)}]
              </span>
              ). This gap is expected: the model uses only pre-kickoff Elo ratings, rolling
              match/shot form, rest days, and season stage, whereas closing odds reflect team
              lineups, injuries, suspensions, and market liquidity.
            </p>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">Controls &amp; Sanity Checks</h2>
          <dl className="mt-4 space-y-3 text-xs">
            <div className="flex justify-between border-b border-slate-100 pb-2">
              <dt className="text-slate-500">Elo Tuning (Dev)</dt>
              <dd className="tabular-nums font-medium text-slate-900">
                K={elo_parameters.k_factor}, Home={elo_parameters.home_advantage}, Ret=
                {elo_parameters.season_retention.toFixed(2)}
              </dd>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-2">
              <dt className="text-slate-500">Shuffled-Label Sanity</dt>
              <dd className="tabular-nums font-medium text-slate-900">
                RPS {shuffled_label_sanity.metrics.rps.toFixed(6)} (vs{" "}
                {shuffled_label_sanity.baseline_dev_rps.toFixed(6)} baseline)
              </dd>
            </div>
            <div className="flex justify-between border-b border-slate-100 pb-2">
              <dt className="text-slate-500">Benchmark Source</dt>
              <dd className="font-medium text-slate-900">Market Average Closing</dd>
            </div>
            <div className="flex justify-between">
              <dt className="text-slate-500">Odds as Model Inputs</dt>
              <dd className="font-medium text-teal-700">Excluded (0 odds features)</dd>
            </div>
          </dl>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="text-base font-semibold text-slate-900">
          Walk-Forward Season Breakdown (Headline vs. Market)
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase tracking-wider text-slate-500">
                <th className="py-2.5 pr-4">Season</th>
                <th className="py-2.5 pr-4 text-right">N</th>
                <th className="py-2.5 pr-4 text-right">Model RPS</th>
                <th className="py-2.5 pr-4 text-right">Market RPS</th>
                <th className="py-2.5 pr-4 text-right">Model Log Loss</th>
                <th className="py-2.5 pr-4 text-right">Market Log Loss</th>
                <th className="py-2.5 text-right">Model Acc</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {bundle.metadata.test_seasons.map((season) => {
                const mRow = headlineEval.by_season[season];
                const mkRow = marketEval.by_season[season];
                return (
                  <tr key={season} className="hover:bg-slate-50">
                    <td className="py-2.5 pr-4 font-medium text-slate-900">
                      {SEASON_LABELS[season] ?? season}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-600">{mRow.n}</td>
                    <td className="py-2.5 pr-4 text-right font-medium text-teal-800">
                      {mRow.rps.toFixed(6)}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-700">
                      {mkRow.rps.toFixed(6)}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-700">
                      {mRow.log_loss.toFixed(6)}
                    </td>
                    <td className="py-2.5 pr-4 text-right text-slate-700">
                      {mkRow.log_loss.toFixed(6)}
                    </td>
                    <td className="py-2.5 text-right text-slate-700">
                      {(mRow.accuracy * 100).toFixed(2)}%
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
