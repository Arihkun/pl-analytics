import { TeamsClient } from "@/components/TeamsClient";
import { loadDashboardBundle } from "@/lib/loader";

export default function TeamsPage() {
  const bundle = loadDashboardBundle();
  return (
    <TeamsClient
      teams={bundle.teams}
      trajectories={bundle.team_trajectories}
      eloParams={bundle.metadata.elo_parameters}
    />
  );
}
