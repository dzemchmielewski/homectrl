/** One entry of the backend light list (see example.json). */
export interface LightState {
  id: number;
  name: string;
  create_at: string;
  value: boolean;
}

/** One entry of a numeric sensor facet (/ws/temperature, /ws/humidity, /ws/pressure). */
export interface SensorState {
  id: number;
  name: string;
  create_at: string;
  value: number;
}

export type AirCondMetric = 'temperature' | 'humidity' | 'pressure';

/** Latest readings of one device (e.g. "kitchen"); a metric is undefined until it arrives. */
export type AirCondState = Partial<Record<AirCondMetric, number>>;

export type ConnectionStatus = 'connecting' | 'open' | 'closed';

const hasName = (x: unknown): x is { name: string; value: unknown } =>
  typeof x === 'object' && x !== null && typeof (x as { name?: unknown }).name === 'string';

export const isLight = (x: unknown): x is LightState =>
  hasName(x) && typeof x.value === 'boolean';

export const isSensor = (x: unknown): x is SensorState =>
  hasName(x) && typeof x.value === 'number' && Number.isFinite(x.value);
