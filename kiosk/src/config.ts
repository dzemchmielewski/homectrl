const env = import.meta.env;

export const BACKEND_URL: string = (
  env.VITE_BACKEND_URL ?? 'http://status.home:8000/homectrl/v1'
).replace(/\/+$/, '');

export const WS_LIGHT_URL: string =
    `${BACKEND_URL.replace(/^http/, 'ws')}/ws/light`;

export const WS_CALENDAR_URL: string =
    `${BACKEND_URL.replace(/^http/, 'ws')}/ws/calendar`;

/** Calendar view: today plus the following days (7 = today + next 6). */
export const CALENDAR_DAYS = 6;

export const WS_AIRCONDITION_URL: {[id: string] : string} = {
    "temperature": `${BACKEND_URL.replace(/^http/, 'ws')}/ws/temperature`,
    "humidity": `${BACKEND_URL.replace(/^http/, 'ws')}/ws/humidity`,
    "pressure": `${BACKEND_URL.replace(/^http/, 'ws')}/ws/pressure`,
}

export const RECONNECT_MIN_MS = 1_000;
export const RECONNECT_MAX_MS = 15_000;

/** Open the kiosk with ?debug to print the light name next to every point. */
export const DEBUG = new URLSearchParams(window.location.search).has('debug');

/** While the socket is open, probe the REST health endpoint to detect a dead server
 *  (browsers cannot see protocol-level WebSocket pings). */
export const HEALTH_PATH = '/health/live';
export const HEALTH_INTERVAL_MS = 30_000;
export const HEALTH_MAX_FAILURES = 2;
