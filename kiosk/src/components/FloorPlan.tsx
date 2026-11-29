import { AIR_COND_POINTS, LIGHT_POINTS, PLAN_H, PLAN_W, type FloorMapPoint } from '../floorPlanMap';
import type { AirCondState, LightState } from '../types';
import { AirCond } from './AirCond';
import { LightMarker, type MarkerState } from './LightMarker';

interface Props {
  lights: Record<string, LightState>;
  stale: boolean;
  airCond: Record<string, AirCondState>;
  airCondStale: boolean;
  onSelect?: (p: FloorMapPoint) => void;
}

const NO_READINGS: AirCondState = {};

function stateOf(p: FloorMapPoint, lights: Record<string, LightState>): MarkerState {
  const l = p.name ? lights[p.name] : undefined;
  return l ? (l.value ? 'on' : 'off') : 'unknown';
}

export function FloorPlan({ lights, stale, airCond, airCondStale, onSelect }: Props) {
  return (
    <svg className="plan" viewBox={`0 0 ${PLAN_W} ${PLAN_H}`} preserveAspectRatio="xMidYMid meet">
      <defs>
        <radialGradient id="glow">
          <stop offset="0" stopColor="#ffc857" stopOpacity="0.6" />
          <stop offset="0.45" stopColor="#ff9f2e" stopOpacity="0.2" />
          <stop offset="1" stopColor="#ff9f2e" stopOpacity="0" />
        </radialGradient>
      </defs>
      <image href={`${import.meta.env.BASE_URL}floorplan.png`} width={PLAN_W} height={PLAN_H} className="plan-img" />
      {LIGHT_POINTS.map((p) => (
        <LightMarker key={p.id} point={p} state={stateOf(p, lights)} stale={stale} onSelect={onSelect} />
      ))}
      {AIR_COND_POINTS.map((p) => (
        <AirCond
          key={p.id}
          point={p}
          state={(p.name && airCond[p.name]) || NO_READINGS}
          stale={airCondStale}
          onSelect={onSelect}
        />
      ))}
    </svg>
  );
}
