import {
  HEALTH_INTERVAL_MS, HEALTH_MAX_FAILURES, HEALTH_PATH, RECONNECT_MAX_MS, RECONNECT_MIN_MS,
} from '../config';
import type { ConnectionStatus, LightState } from '../types';
import { getJson } from './rest';

interface Handlers {
  onStatus: (s: ConnectionStatus) => void;
  onLights: (lights: LightState[]) => void;
}

const isLight = (x: unknown): x is LightState =>
  typeof x === 'object' && x !== null &&
  typeof (x as LightState).name === 'string' &&
  typeof (x as LightState).value === 'boolean';

/** Accepts {status,result:[...]}, a bare array, or a single light object. */
export function parseLights(raw: unknown): LightState[] | null {
  try {
    console.log("==============================");
    console.log(raw);
    console.log("==============================");
    const data: unknown = typeof raw === 'string' ? JSON.parse(raw) : raw;
    const list = Array.isArray(data) ? data
      : Array.isArray((data as { result?: unknown })?.result) ? (data as { result: unknown[] }).result
      : [data];
    const lights = list.filter(isLight);
    return lights.length ? lights : null;
  } catch {
    return null;
  }
}

/**
 * Single self-healing WebSocket: exponential backoff + jitter, plus a health probe
 * that drops a half-open connection. Returns a disposer.
 */
export function connectLights(url: string, h: Handlers): () => void {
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
      healthTimer = window.setInterval(checkHealth, HEALTH_INTERVAL_MS);
    };
    sock.onmessage = (e) => {
      const lights = parseLights(e.data);
      if (lights) h.onLights(lights);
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
