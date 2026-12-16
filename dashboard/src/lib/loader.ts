import fs from "fs";
import path from "path";

import type { DashboardBundle } from "@/types/bundle";

let cachedBundle: DashboardBundle | null = null;

export function loadDashboardBundle(bundlePath?: string): DashboardBundle {
  if (cachedBundle && !bundlePath) {
    return cachedBundle;
  }
  const resolvedPath =
    bundlePath ?? path.resolve(process.cwd(), "../artifacts/dashboard_bundle.json");
  const raw = fs.readFileSync(resolvedPath, "utf-8");
  const parsed = JSON.parse(raw) as DashboardBundle;
  if (!parsed || typeof parsed.schema_version !== "string" || !Array.isArray(parsed.matches)) {
    throw new Error("Invalid dashboard_bundle.json structure");
  }
  if (!bundlePath) {
    cachedBundle = parsed;
  }
  return parsed;
}
