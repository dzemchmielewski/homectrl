import { addDays, calendarColor, eventsOnDay, startOfDay, type ParsedEvent } from '../calendarUtils';
import { CALENDAR_DAYS } from '../config';

interface Props {
  events: ParsedEvent[];
  now: Date;
  stale: boolean;
}

interface ColumnProps {
  day: Date;
  isToday: boolean;
  events: ParsedEvent[];
  now: Date;
}

function DayColumn({ day, isToday, events, now }: ColumnProps) {
  const entries = eventsOnDay(events, day);
  return (
    <div className={`cal-day${isToday ? ' today' : ''}`}>
      <header className="cal-head">
        <span className="cal-wd">{day.toLocaleDateString(undefined, { weekday: 'short' })}</span>
        <span className="cal-date">
          <b>{day.getDate()}</b> {day.toLocaleDateString(undefined, { month: 'short' })}
        </span>
      </header>
      <ul className="cal-events">
        {entries.map(({ event, timeLabel }) => {
          const state = event.end <= now ? ' past' : event.start <= now ? ' now' : '';
          return (
            <li
              key={event.id}
              className={`cal-event${state}`}
              style={{ '--cal': calendarColor(event.calendar) } as React.CSSProperties}
            >
              <span className="cal-time">{timeLabel}</span>
              <span className="cal-title">{event.title}</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}

/** Main panel of the "Calendar" view: today and the following days, with events per day. */
export function CalendarView({ events, now, stale }: Props) {
  const today = startOfDay(now);
  const days = Array.from({ length: CALENDAR_DAYS }, (_, i) => addDays(today, i));
  return (
    <section className={`calendar${stale ? ' stale' : ''}`} style={{ gridTemplateColumns: `repeat(${CALENDAR_DAYS}, minmax(0, 1fr))` }}>
      {days.map((day, i) => (
        <DayColumn key={day.getTime()} day={day} isToday={i === 0} events={events} now={now} />
      ))}
    </section>
  );
}
