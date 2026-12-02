import {
  HEALTH_INTERVAL_MS, HEALTH_MAX_FAILURES, HEALTH_PATH, RECONNECT_MAX_MS, RECONNECT_MIN_MS,
} from '../config';
import type { ConnectionStatus } from '../types';
import { getJson } from './rest';

export interface FacetHandlers<T> {
  onStatus: (s: ConnectionStatus) => void;
  onEntries: (entries: T[]) => void;
}

/**
 * Accepts {status,result:[...]}, a bare array, or a single entry object. Nested arrays
 * (e.g. result: [[...]]) are flattened. Returns [] for a well-formed list with no matching
 * entries, null when the payload is not a list and nothing matched.
 */
export function parseEntries<T>(raw: unknown, guard: (x: unknown) => x is T): T[] | null {
  try {
    const data: unknown = typeof raw === 'string' ? JSON.parse(raw) : raw;
    const isList = Array.isArray(data) || Array.isArray((data as { result?: unknown })?.result);
    const list = Array.isArray(data) ? data
      : Array.isArray((data as { result?: unknown })?.result) ? (data as { result: unknown[] }).result
      : [data];
    const entries = list.flat(2).filter(guard);
    return entries.length || isList ? entries : null;
  } catch {
    return null;
  }
}

/**
 * Self-healing WebSocket for one backend facet (light, temperature, ...):
 * exponential backoff + jitter, plus an optional health probe that drops a half-open
 * connection. The probe hits a shared REST endpoint, so only one socket needs it.
 * `allowEmpty`: also deliver an empty list (needed for snapshot feeds such as the calendar,
 * where "no events" is a valid state). Returns a disposer.
 */
export function connectFacet<T>(
  url: string,
  guard: (x: unknown) => x is T,
  h: FacetHandlers<T>,
  healthCheck = true,
  allowEmpty = false,
): () => void {
  let ws: WebSocket | null = null;
  let reconnectTimer: number | undefined;
  let healthTimer: number | undefined;
  let attempt = 0;
  let failures = 0;
  let stopped = false;

  const detach = () => {
    window.clearInterval(healthTimer);
    if (ws) {
      ws.onopen = ws.onmessage = ws.onerror = ws.onclose = null;
      ws.close();
      ws = null;
    }
  };

  const scheduleReconnect = () => {
    detach();
    if (stopped) return;
    h.onStatus('closed');
    const delay = Math.min(RECONNECT_MAX_MS, RECONNECT_MIN_MS * 2 ** attempt++);
    reconnectTimer = window.setTimeout(open, delay * (0.8 + Math.random() * 0.4));
  };

  const checkHealth = async () => {
    const sock = ws;
    try {
      await getJson(HEALTH_PATH);
      failures = 0;
    } catch {
      if (++failures >= HEALTH_MAX_FAILURES && ws === sock && !stopped) scheduleReconnect();
    }
  };

  function open() {
    h.onStatus('connecting');
    const sock = new WebSocket(url);
    ws = sock;
    sock.onopen = () => {
      attempt = 0;
      failures = 0;
      h.onStatus('open');
      if (healthCheck) healthTimer = window.setInterval(checkHealth, HEALTH_INTERVAL_MS);
    };
    sock.onmessage = (e) => {
      const entries = parseEntries(e.data, guard);
      if (entries && (entries.length > 0 || allowEmpty)) h.onEntries(entries);
    };
    sock.onerror = scheduleReconnect;
    sock.onclose = scheduleReconnect;
  }

  open();

  return () => {
    stopped = true;
    window.clearTimeout(reconnectTimer);
    detach();
  };
}
