import { MatchesClient } from "@/components/MatchesClient";
import { loadDashboardBundle } from "@/lib/loader";

export default function MatchesPage() {
  const bundle = loadDashboardBundle();
  return (
    <MatchesClient
      matches={bundle.matches}
      testSeasons={bundle.metadata.test_seasons}
      headlineFamily={bundle.metadata.headline_model.family}
    />
  );
}
