import type { CalendarEvent } from './types';

export interface ParsedEvent {
  id: string;
  title: string;
  calendar: string;
  start: Date;
  /** Exclusive end. */
  end: Date;
  allDay: boolean;
  /** Local midnight (ms) of the first and last day the event touches. */
  firstDay: number;
  lastDay: number;
}

export interface DayEntry {
  event: ParsedEvent;
  /** "08:00–09:00", "from 22:00", "until 09:00" or "All day" - relative to the given day. */
  timeLabel: string;
}

const DATE_ONLY = /^\d{4}-\d{2}-\d{2}$/;

const timeFmt = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' });
export const fmtTime = (d: Date) => timeFmt.format(d);

export const startOfDay = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate());
export const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n);

/** Date-only strings (all-day events) are local dates, not UTC midnight. */
function parseWhen(s: string): { date: Date; allDay: boolean } | null {
  if (DATE_ONLY.test(s)) {
    const [y, m, d] = s.split('-').map(Number);
    return { date: new Date(y, m - 1, d), allDay: true };
  }
  const date = new Date(s);
  return Number.isNaN(date.getTime()) ? null : { date, allDay: false };
}

export function parseEvent(e: CalendarEvent): ParsedEvent | null {
  const s = parseWhen(e.start);
  if (!s) return null;
  const f = parseWhen(e.end);
  let end = f && f.date.getTime() > s.date.getTime() ? f.date : s.date;
  if (s.allDay && end.getTime() <= s.date.getTime()) end = addDays(s.date, 1); // all-day end is exclusive
  // The last instant the event covers: an event ending exactly at midnight does not touch that day.
  const last = end.getTime() > s.date.getTime() ? new Date(end.getTime() - 1) : s.date;
  return {
    id: e.id,
    title: e.summary?.trim() || '(no title)',
    calendar: e.calendar ?? '',
    start: s.date,
    end,
    allDay: s.allDay,
    firstDay: startOfDay(s.date).getTime(),
    lastDay: startOfDay(last).getTime(),
  };
}

/** Dedupes by id (the last one wins) and sorts by start time. */
export function parseEvents(list: CalendarEvent[]): ParsedEvent[] {
  const byId = new Map<string, CalendarEvent>();
  for (const e of list) byId.set(e.id, e);
  return [...byId.values()]
    .map(parseEvent)
    .filter((e): e is ParsedEvent => e !== null)
    .sort((a, b) => a.start.getTime() - b.start.getTime());
}

function timeLabel(e: ParsedEvent, day: number): string {
  if (e.allDay) return 'All day';
  const startsToday = e.firstDay === day;
  const endsToday = e.lastDay === day;
  if (startsToday && endsToday) {
    return e.end.getTime() > e.start.getTime() ? `${fmtTime(e.start)}–${fmtTime(e.end)}` : fmtTime(e.start);
  }
  if (startsToday) return `from ${fmtTime(e.start)}`;
  if (endsToday) return `until ${fmtTime(e.end)}`;
  return 'All day';
}

/** Events touching the given day. A multi-day event shows up on every day it spans. */
export function eventsOnDay(events: ParsedEvent[], dayDate: Date): DayEntry[] {
  const day = startOfDay(dayDate).getTime();
  // all-day and continuing-from-earlier events first, then by start time
  const rank = (e: ParsedEvent) => (e.allDay || e.firstDay < day ? 0 : e.start.getTime());
  return events
    .filter((e) => e.firstDay <= day && day <= e.lastDay)
    .sort((a, b) => rank(a) - rank(b) || a.title.localeCompare(b.title))
    .map((event) => ({ event, timeLabel: timeLabel(event, day) }));
}

const calendarColorMap = {
  'DZEMOWO': `rgb(255,0,50)`,
  'samolej@gmail.com': `hsl(45, 65%, 65%)`,
  'filip.chmielewski.007@gmail.com': `hsl(90, 65%, 65%)`,
  'Astrokalendarz': `hsl(135, 65%, 65%)`,
  'Familijne': `hsl(180, 65%, 65%)`,
  'dzemchmielewski@gmail.com': `hsl(225, 65%, 65%)`,
  '--skip--': `hsl(270, 65%, 65%)`,
  'jacek.chmielewski.07@gmail.com': `hsl(315, 65%, 65%)`,
}

/** Stable accent color per calendar name. */
export function calendarColor(name: string): string {
  if (calendarColorMap.hasOwnProperty(name)) {
    return calendarColorMap[name as keyof typeof calendarColorMap];
  }
  let h = 0;
  for (const ch of name) h = (h * 31 + ch.charCodeAt(0)) % 360;
  return `hsl(${h} 65% 62%)`;
}
