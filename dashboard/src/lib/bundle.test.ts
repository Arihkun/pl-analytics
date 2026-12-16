import path from "path";
import { describe, expect, it } from "vitest";

import {
  computeMatchRps,
  filterMatches,
  filterTeamTrajectory,
  formatTeamName,
} from "./bundle";
import { loadDashboardBundle } from "./loader";

describe("dashboard bundle loader and filters", () => {
  const bundlePath = path.resolve(process.cwd(), "../artifacts/dashboard_bundle.json");

  it("loads the exported dashboard bundle with 1520 test fixtures", () => {
    const bundle = loadDashboardBundle(bundlePath);
    expect(bundle.schema_version).toBe("1.0.0");
    expect(bundle.metadata.headline_model.family).toBe("logistic_engineered");
    expect(bundle.metadata.headline_model.variant).toBe("raw");
    expect(bundle.matches).toHaveLength(1520);
    expect(bundle.teams.length).toBeGreaterThanOrEqual(44);
  });

  it("filters matches by season, team, and result", () => {
    const bundle = loadDashboardBundle(bundlePath);
    const s2223 = filterMatches(bundle.matches, { season: "2223" });
    expect(s2223).toHaveLength(380);

    const arsenal2223 = filterMatches(bundle.matches, {
      season: "2223",
      team: "arsenal",
    });
    expect(arsenal2223).toHaveLength(38);

    const arsenalHomeWins = filterMatches(bundle.matches, {
      season: "2223",
      team: "arsenal",
      result: "H",
    });
    expect(arsenalHomeWins.every((m) => m.result === "H")).toBe(true);
  });

  it("filters team trajectories by season and formats team names", () => {
    const bundle = loadDashboardBundle(bundlePath);
    const arsenalAll = bundle.team_trajectories["arsenal"];
    expect(arsenalAll.length).toBeGreaterThan(700);
    const arsenal2526 = filterTeamTrajectory(arsenalAll, "2526");
    expect(arsenal2526).toHaveLength(38);
    expect(formatTeamName("manchester_united")).toBe("Manchester United");
  });

  it("computes match RPS accurately", () => {
    expect(computeMatchRps([1, 0, 0], "H")).toBeCloseTo(0);
    expect(computeMatchRps([0, 0, 1], "H")).toBeCloseTo(1);
    expect(computeMatchRps([0.5, 0.3, 0.2], "D")).toBeCloseTo(
      ((0.5 - 0) ** 2 + (0.8 - 1) ** 2) / 2
    );
  });
});
