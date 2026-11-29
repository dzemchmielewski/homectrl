import { DEBUG } from '../config';
import type {FloorMapPoint} from '../floorPlanMap';

export type MarkerState = 'on' | 'off' | 'unknown';

interface Props {
  point: FloorMapPoint;
  state: MarkerState;
  stale: boolean;
  onSelect?: (p: FloorMapPoint) => void;
}

export function LightMarker({ point, state, stale, onSelect }: Props) {
  const r = point.small ? 4 : 8;
  return (
    <g
      transform={`translate(${point.x} ${point.y})`}
      className={`light ${state}${stale ? ' stale' : ''}`}
      onClick={() => onSelect?.(point)}
    >
      {state === 'on' && <circle r={r * 4} fill="url(#glow)" />}
      <circle r={r + 3} className="cover" />
      <circle r={r - 2} className="core" />
      {/* enlarged invisible touch target */}
      <circle r={r + 14} fill="transparent" />
      {DEBUG && (
        <text y={r + 14} textAnchor="middle" className="dbg">
          {point.name ?? '?'}
        </text>
      )}
    </g>
  );
}
