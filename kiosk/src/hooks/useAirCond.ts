import { useMemo } from 'react';
import { WS_AIRCONDITION_URL } from '../config';
import { isSensor, type AirCondMetric, type AirCondState, type ConnectionStatus, type SensorState } from '../types';
import { useFacet } from './useFacet';

/**
 * Temperature, humidity and pressure arrive on three separate sockets; merge them into
 * one record per device name. Health probing stays with the light socket only, so
 * these three don't multiply the REST probes.
 */
export function useAirCond() {
  const t = useFacet(WS_AIRCONDITION_URL.temperature, isSensor, false);
  const h = useFacet(WS_AIRCONDITION_URL.humidity, isSensor, false);
  const p = useFacet(WS_AIRCONDITION_URL.pressure, isSensor, false);

  const airCond = useMemo(() => {
    const out: Record<string, AirCondState> = {};
    const merge = (metric: AirCondMetric, entries: Record<string, SensorState>) => {
      for (const [name, e] of Object.entries(entries)) (out[name] ??= {})[metric] = e.value;
    };
    merge('temperature', t.entries);
    merge('humidity', h.entries);
    merge('pressure', p.entries);
    return out;
  }, [t.entries, h.entries, p.entries]);

  const statuses = [t.status, h.status, p.status];
  const status: ConnectionStatus = statuses.every((s) => s === 'open')
    ? 'open'
    : statuses.includes('closed') ? 'closed' : 'connecting';

  const stamps = [t.updatedAt, h.updatedAt, p.updatedAt].filter((d): d is Date => d !== null);
  const updatedAt = stamps.length ? new Date(Math.max(...stamps.map((d) => d.getTime()))) : null;

  return { status, airCond, updatedAt };
}
