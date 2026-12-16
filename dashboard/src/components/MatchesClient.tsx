"use client";

import { useMemo, useState } from "react";

import {
  MODEL_LABELS,
  SEASON_LABELS,
  computeMatchRps,
  filterMatches,
  formatTeamName,
} from "@/lib/bundle";
import type { MatchPredictionRecord, ModelFamily, Outcome } from "@/types/bundle";

interface MatchesProps {
  matches: MatchPredictionRecord[];
  testSeasons: string[];
  headlineFamily: ModelFamily;
}

const MODEL_OPTIONS: ModelFamily[] = [
  "logistic_engineered",
  "lightgbm",
  "xgboost",
  "elo_logistic",
  "poisson",
  "historical_freq",
];

const PAGE_SIZE = 50;

export function MatchesClient({ matches, testSeasons, headlineFamily }: MatchesProps) {
  const [season, setSeason] = useState<string>("ALL");
  const [team, setTeam] = useState<string>("ALL");
  const [resultFilter, setResultFilter] = useState<Outcome | "ALL">("ALL");
  const [modelFamily, setModelFamily] = useState<ModelFamily>(headlineFamily);
  const [variant, setVariant] = useState<"raw" | "cal">("raw");
  const [page, setPage] = useState<number>(1);

  const testTeams = useMemo(() => {
    const set = new Set<string>();
    for (const m of matches) {
      set.add(m.home_team);
      set.add(m.away_team);
    }
    return Array.from(set).sort();
  }, [matches]);

  const filtered = useMemo(
    () =>
      filterMatches(matches, {
        season,
        team,
        result: resultFilter,
      }),
    [matches, season, team, resultFilter]
  );

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageRows = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h1 className="text-xl font-semibold text-slate-900">Match Explorer</h1>
        <p className="mt-1 text-sm text-slate-600">
          Inspect pre-kickoff model probabilities against closing market probabilities across all{" "}
          {matches.length.toLocaleString()} holdout fixtures.
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          <label className="block text-xs font-medium text-slate-600">
            Season
            <select
              aria-label="Filter by season"
              value={season}
              onChange={(e) => {
                setSeason(e.target.value);
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              <option value="ALL">All Test Seasons (1,520)</option>
              {testSeasons.map((s) => (
                <option key={s} value={s}>
                  {SEASON_LABELS[s] ?? s}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs font-medium text-slate-600">
            Team
            <select
              aria-label="Filter by team"
              value={team}
              onChange={(e) => {
                setTeam(e.target.value);
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              <option value="ALL">All Teams</option>
              {testTeams.map((t) => (
                <option key={t} value={t}>
                  {formatTeamName(t)}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs font-medium text-slate-600">
            Outcome
            <select
              aria-label="Filter by outcome"
              value={resultFilter}
              onChange={(e) => {
                setResultFilter(e.target.value as Outcome | "ALL");
                setPage(1);
              }}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              <option value="ALL">All Outcomes</option>
              <option value="H">Home Win (H)</option>
              <option value="D">Draw (D)</option>
              <option value="A">Away Win (A)</option>
            </select>
          </label>

          <label className="block text-xs font-medium text-slate-600">
            Model
            <select
              aria-label="Select model family"
              value={modelFamily}
              onChange={(e) => setModelFamily(e.target.value as ModelFamily)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              {MODEL_OPTIONS.map((fam) => (
                <option key={fam} value={fam}>
                  {MODEL_LABELS[fam]}
                </option>
              ))}
            </select>
          </label>

          <label className="block text-xs font-medium text-slate-600">
            Probability Variant
            <select
              aria-label="Select probability variant"
              value={variant}
              onChange={(e) => setVariant(e.target.value as "raw" | "cal")}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs text-slate-900"
            >
              <option value="raw">Raw</option>
              <option value="cal">Temperature Calibrated</option>
            </select>
          </label>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-600">
          <span>
            Showing <strong>{filtered.length.toLocaleString()}</strong> matching fixtures (page{" "}
            {safePage} of {totalPages})
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="rounded border border-slate-300 px-2.5 py-1 font-medium disabled:opacity-40"
            >
              Previous
            </button>
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="rounded border border-slate-300 px-2.5 py-1 font-medium disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">Date</th>
                <th className="py-2 pr-3">Fixture</th>
                <th className="py-2 pr-3 text-center">Score</th>
                <th className="py-2 pr-3 text-right">Model (H / D / A)</th>
                <th className="py-2 pr-3 text-right">Market (H / D / A)</th>
                <th className="py-2 pr-3 text-right">Model RPS</th>
                <th className="py-2 text-right">Market RPS</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {pageRows.map((m) => {
                const mProbs = m.models[modelFamily][variant];
                const mRps = computeMatchRps(mProbs, m.result);
                const mkRps = computeMatchRps(m.market, m.result);
                return (
                  <tr key={m.fixture_id} className="hover:bg-slate-50">
                    <td className="py-2 pr-3 whitespace-nowrap text-slate-500">{m.match_date}</td>
                    <td className="py-2 pr-3 font-medium text-slate-900">
                      {formatTeamName(m.home_team)} vs {formatTeamName(m.away_team)}
                    </td>
                    <td className="py-2 pr-3 text-center font-medium text-slate-800">
                      {m.home_goals}–{m.away_goals} ({m.result})
                    </td>
                    <td className="py-2 pr-3 text-right text-teal-800">
                      {(mProbs[0] * 100).toFixed(1)}% / {(mProbs[1] * 100).toFixed(1)}% /{" "}
                      {(mProbs[2] * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-3 text-right text-slate-700">
                      {(m.market[0] * 100).toFixed(1)}% / {(m.market[1] * 100).toFixed(1)}% /{" "}
                      {(m.market[2] * 100).toFixed(1)}%
                    </td>
                    <td className="py-2 pr-3 text-right font-medium text-slate-900">
                      {mRps.toFixed(4)}
                    </td>
                    <td className="py-2 text-right text-slate-600">{mkRps.toFixed(4)}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
