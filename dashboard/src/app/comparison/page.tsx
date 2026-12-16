import { ComparisonClient } from "@/components/ComparisonClient";
import { loadDashboardBundle } from "@/lib/loader";

export default function ComparisonPage() {
  const bundle = loadDashboardBundle();
  return (
    <ComparisonClient
      testSeasons={bundle.metadata.test_seasons}
      headlineFamily={bundle.metadata.headline_model.family}
      headlineVariant={bundle.metadata.headline_model.variant}
      evaluation={bundle.evaluation}
      bootstrapCis={bundle.bootstrap_cis}
    />
  );
}
