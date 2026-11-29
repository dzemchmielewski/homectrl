import { FloorPlan } from './components/FloorPlan';
import { StatusPanel } from './components/StatusPanel';
import { useAirCond } from './hooks/useAirCond';
import { useLights } from './hooks/useLights';
import type { FloorMapPoint } from './floorPlanMap';

export default function App() {
  const { status, lights, updatedAt } = useLights();
  const { status: airStatus, airCond } = useAirCond();

  // Extension point: open a popup for the tapped light/area here.
  const handleSelect = (_p: FloorMapPoint) => {};

  return (
    <main className="kiosk">
      <FloorPlan
        lights={lights}
        stale={status !== 'open'}
        airCond={airCond}
        airCondStale={airStatus !== 'open'}
        onSelect={handleSelect}
      />
      <StatusPanel status={status} lights={lights} updatedAt={updatedAt} />
    </main>
  );
}
