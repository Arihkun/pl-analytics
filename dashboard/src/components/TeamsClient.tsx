"use client";

import { useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { filterTeamTrajectory, formatSeasonCode, formatTeamName } from "@/lib/bundle";
import type { TeamTrajectoryPoint } from "@/types/bundle";

interface TeamsProps {
  teams: string[];
  trajectories: Record<string, TeamTrajectoryPoint[]>;
  eloParams: {
    k_factor: number;
    home_advantage: number;
    season_retention: number;
  };
}

export function TeamsClient({ teams, trajectories, eloParams }: TeamsProps) {
  const defaultTeam = teams.includes("arsenal") ? "arsenal" : teams[0];
  const [selectedTeam, setSelectedTeam] = useState<string>(defaultTeam);
  const [seasonFilter, setSeasonFilter] = useState<string>("ALL");

  const allPoints = useMemo(
    () => trajectories[selectedTeam] ?? [],
    [trajectories, selectedTeam]
  );

  const teamSeasons = useMemo(
    () => Array.from(new Set(allPoints.map((p) => p.season))),
    [allPoints]
  );

  const filteredPoints = useMemo(
    () => filterTeamTrajectory(allPoints, seasonFilter),
    [allPoints, seasonFilter]
  );

  const latest = filteredPoints[filteredPoints.length - 1];
  const peakElo = filteredPoints.reduce((acc, p) => Math.max(acc, p.elo), -Infinity);
  const minElo = filteredPoints.reduce((acc, p) => Math.min(acc, p.elo), Infinity);
  const recentRows = [...filteredPoints].reverse().slice(0, 20);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Team Elo &amp; Prior Form</h1>
          <p className="mt-1 text-sm text-slate-600">
            Strictly pre-kickoff Elo (K={eloParams.k_factor}, Home={eloParams.home_advantage},
            Retention={eloParams.season_retention.toFixed(2)}) and rolling prior-match form.
          </p>
        </div>

        <div className="flex flex-wrap gap-3">
          <label className="text-xs font-medium text-slate-600">
            Team
            <select
              aria-label="Select team"
              value={selectedTeam}
              onChange={(e) => {
                setSelectedTeam(e.target.value);
                setSeasonFilter("ALL");
              }}
              className="ml-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-900"
            >
              {teams.map((t) => (
                <option key={t} value={t}>
                  {formatTeamName(t)}
                </option>
              ))}
            </select>
          </label>

          <label className="text-xs font-medium text-slate-600">
            Season
            <select
              aria-label="Filter team season"
              value={seasonFilter}
              onChange={(e) => setSeasonFilter(e.target.value)}
              className="ml-2 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-900"
            >
              <option value="ALL">All Seasons ({allPoints.length})</option>
              {teamSeasons.map((s) => (
                <option key={s} value={s}>
                  {formatSeasonCode(s)}
                </option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {latest && (
        <section className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <p className="text-xs text-slate-500">Matches Shown</p>
            <p className="mt-1 tabular-nums text-2xl font-semibold text-slate-900">
              {filteredPoints.length}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <p className="text-xs text-slate-500">Latest Pre-Match Elo</p>
            <p className="mt-1 tabular-nums text-2xl font-semibold text-teal-800">
              {latest.elo.toFixed(1)}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <p className="text-xs text-slate-500">Elo Range (Min / Peak)</p>
            <p className="mt-1 tabular-nums text-lg font-semibold text-slate-900">
              {minElo.toFixed(0)} – {peakElo.toFixed(0)}
            </p>
          </div>
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
            <p className="text-xs text-slate-500">Latest Roll-5 Pts / Match</p>
            <p className="mt-1 tabular-nums text-2xl font-semibold text-slate-900">
              {latest.roll5_points !== null ? latest.roll5_points.toFixed(2) : "—"}
            </p>
          </div>
        </section>
      )}

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">
            Pre-Match Elo Trajectory — {formatTeamName(selectedTeam)}
          </h2>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={filteredPoints} margin={{ top: 5, right: 15, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="match_date"
                  tick={{ fontSize: 11, fill: "#475569" }}
                  minTickGap={35}
                />
                <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip />
                <Line
                  type="monotone"
                  dataKey="elo"
                  name="Pre-Match Elo"
                  stroke="#0f766e"
                  strokeWidth={2}
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
          <h2 className="text-base font-semibold text-slate-900">
            Prior Rolling Form (Points / Match) — {formatTeamName(selectedTeam)}
          </h2>
          <div className="mt-4 h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={filteredPoints} margin={{ top: 5, right: 15, left: 0, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis
                  dataKey="match_date"
                  tick={{ fontSize: 11, fill: "#475569" }}
                  minTickGap={35}
                />
                <YAxis domain={[0, 3]} tick={{ fontSize: 11, fill: "#475569" }} />
                <Tooltip />
                <Legend wrapperStyle={{ fontSize: "12px" }} />
                <Line
                  type="monotone"
                  dataKey="roll5_points"
                  name="Roll-5 Points"
                  stroke="#2563eb"
                  strokeWidth={1.75}
                  dot={false}
                  connectNulls
                />
                <Line
                  type="monotone"
                  dataKey="roll10_points"
                  name="Roll-10 Points"
                  stroke="#0f172a"
                  strokeWidth={1.5}
                  dot={false}
                  connectNulls
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </section>

      <section className="rounded-xl border border-slate-200 bg-white p-6 shadow-xs">
        <h2 className="text-base font-semibold text-slate-900">
          Recent 20 Fixtures ({formatTeamName(selectedTeam)})
        </h2>
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase tracking-wider text-slate-500">
                <th className="py-2 pr-3">Date</th>
                <th className="py-2 pr-3">Season</th>
                <th className="py-2 pr-3">Venue</th>
                <th className="py-2 pr-3">Opponent</th>
                <th className="py-2 pr-3 text-center">Score</th>
                <th className="py-2 pr-3 text-right">Pre-Match Elo</th>
                <th className="py-2 pr-3 text-right">Roll-5 Pts</th>
                <th className="py-2 text-right">Roll-5 GF / GA</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 tabular-nums">
              {recentRows.map((p) => (
                <tr key={p.fixture_id} className="hover:bg-slate-50">
                  <td className="py-2 pr-3 text-slate-500">{p.match_date}</td>
                  <td className="py-2 pr-3 text-slate-600">{formatSeasonCode(p.season)}</td>
                  <td className="py-2 pr-3 text-slate-600">{p.venue}</td>
                  <td className="py-2 pr-3 font-medium text-slate-900">
                    {formatTeamName(p.opponent)}
                  </td>
                  <td className="py-2 pr-3 text-center font-medium text-slate-800">
                    {p.goals_for}–{p.goals_against} ({p.result})
                  </td>
                  <td className="py-2 pr-3 text-right font-medium text-teal-800">
                    {p.elo.toFixed(1)}
                  </td>
                  <td className="py-2 pr-3 text-right text-slate-700">
                    {p.roll5_points !== null ? p.roll5_points.toFixed(2) : "—"}
                  </td>
                  <td className="py-2 text-right text-slate-700">
                    {p.roll5_goals_for !== null ? p.roll5_goals_for.toFixed(2) : "—"} /{" "}
                    {p.roll5_goals_against !== null ? p.roll5_goals_against.toFixed(2) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
