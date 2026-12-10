import { useMemo, useState } from 'react';
import { CalendarView } from './components/CalendarView';
import { FloorPlan } from './components/FloorPlan';
import { LightsSummary } from './components/LightsSummary';
import { StatusPanel } from './components/StatusPanel';
import { TodayEvents } from './components/TodayEvents';
import { parseEvents } from './calendarUtils';
import { useAirCond } from './hooks/useAirCond';
import { useCalendar } from './hooks/useCalendar';
import { useLights } from './hooks/useLights';
import { useNow } from './hooks/useNow';
import type { FloorMapPoint } from './floorPlanMap';
import type { ViewId } from './views';

export default function App() {
  const [view, setView] = useState<ViewId>('plan');
  const { status, lights, updatedAt } = useLights();
  const { status: airStatus, airCond } = useAirCond();
  const calendar = useCalendar();
  const now = useNow();
  const events = useMemo(() => parseEvents(calendar.events ?? []), [calendar.events]);

  // Extension point: open a popup for the tapped light/area here.
  const handleSelect = (_p: FloorMapPoint) => {};

  // The panel header shows the connection of the active view's data source.
  const active = view === 'calendar' ? calendar : { status, updatedAt };

  // New view: add it to VIEWS (views.ts) and render its main + panel content below.
  return (
    <main className="kiosk">
      <StatusPanel status={active.status} updatedAt={active.updatedAt} active={view} onSelect={setView}>
        {view === 'plan' && <LightsSummary lights={lights} />}
        {view === 'calendar' && <TodayEvents events={events} now={now} known={calendar.events !== null} />}
      </StatusPanel>
      {view === 'plan' && (
        <FloorPlan
          lights={lights}
          stale={status !== 'open'}
          airCond={airCond}
          airCondStale={airStatus !== 'open'}
          onSelect={handleSelect}
        />
      )}
      {view === 'calendar' && <CalendarView events={events} now={now} stale={calendar.status !== 'open'} />}
    </main>
  );
}
