import { CalibrationClient } from "@/components/CalibrationClient";
import { loadDashboardBundle } from "@/lib/loader";

export default function CalibrationPage() {
  const bundle = loadDashboardBundle();
  return <CalibrationClient calibration={bundle.calibration} />;
}
