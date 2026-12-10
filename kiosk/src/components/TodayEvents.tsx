import { calendarColor, eventsOnDay, type ParsedEvent } from '../calendarUtils';

interface Props {
  events: ParsedEvent[];
  now: Date;
  /** false until the first calendar message arrived */
  known: boolean;
}

/** Status panel content of the "Calendar" view: events of the current day. */
export function TodayEvents({ events, now, known }: Props) {
  const entries = eventsOnDay(events, now);
  const heading = !known
    ? 'No data yet'
    : entries.length === 0
      ? 'No events today'
      : entries.length === 1
        ? '1 event'
        : `${entries.length} events`;
  return (
    <>
      <h1 style={{'color': '#28a11c'}}>{now.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long' })}</h1>
      <div className="sub">{heading}</div>
      <ul className="events">
        {entries.map(({ event, timeLabel }) => {
          const state = event.end <= now ? ' past' : event.start <= now ? ' now' : '';
          return (
            <li
              key={event.id}
              className={`event${state}`}
              style={{ '--cal': calendarColor(event.calendar) } as React.CSSProperties}
            >
              <span className="ev-time">{timeLabel}</span>
              <span className="ev-title">{event.title}</span>
            </li>
          );
        })}
      </ul>
    </>
  );
}
