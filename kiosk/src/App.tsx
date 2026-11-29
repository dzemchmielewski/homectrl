import { FloorPlan } from './components/FloorPlan';
import { StatusPanel } from './components/StatusPanel';
import { useLights } from './hooks/useLights';
import type { FloorMapPoint } from './floorPlanMap';

export default function App() {
  const { status, lights, updatedAt } = useLights();

  // Extension point: open a popup for the tapped light/area here.
  const handleSelect = (_p: FloorMapPoint) => {};

  return (
    <main className="kiosk">
      <FloorPlan lights={lights} stale={status !== 'open'} onSelect={handleSelect} />
      <StatusPanel status={status} lights={lights} updatedAt={updatedAt} />
    </main>
  );
}
