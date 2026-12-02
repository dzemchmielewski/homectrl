import { useEffect, useState } from 'react';
import { connectFacet } from '../api/facetSocket';
import { WS_CALENDAR_URL } from '../config';
import { isCalendarEvent, type CalendarEvent, type ConnectionStatus } from '../types';

/**
 * /ws/calendar: every message is treated as the complete current event list (a snapshot),
 * not as an incremental update - so deleted events disappear. `events` is null until
 * the first message arrives. Health probing stays with the light socket.
 */
export function useCalendar() {
  const [status, setStatus] = useState<ConnectionStatus>('connecting');
  const [events, setEvents] = useState<CalendarEvent[] | null>(null);
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  useEffect(
    () =>
      connectFacet(
        WS_CALENDAR_URL,
        isCalendarEvent,
        {
          onStatus: setStatus,
          onEntries: (list) => {
            setEvents(list);
            setUpdatedAt(new Date());
          },
        },
        false,
        true,
      ),
    [],
  );

  return { status, events, updatedAt };
}
