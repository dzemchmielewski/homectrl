import type { FloorMapPoint } from '../floorPlanMap';
import { PointGroup } from './PointGroup';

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
    <PointGroup point={point} className={`light ${state}`} stale={stale} onSelect={onSelect} debugY={r + 14}>
      {state === 'on' && <circle r={r * 4} fill="url(#glow)" />}
      <circle r={r + 3} className="cover" />
      <circle r={r - 2} className="core" />
      {/* enlarged invisible touch target */}
      <circle r={r + 14} fill="transparent" />
    </PointGroup>
  );
}
