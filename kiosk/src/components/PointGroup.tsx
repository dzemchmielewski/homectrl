import type { ReactNode } from 'react';
import { DEBUG } from '../config';
import type { FloorMapPoint } from '../floorPlanMap';

interface Props {
  point: FloorMapPoint;
  className: string;
  stale: boolean;
  onSelect?: (p: FloorMapPoint) => void;
  /** y offset of the ?debug name label, relative to the point */
  debugY: number;
  children: ReactNode;
}

/** Shared shell of every plan marker: positioning, stale dimming, tap handler, debug label. */
export function PointGroup({ point, className, stale, onSelect, debugY, children }: Props) {
  return (
    <g
      transform={`translate(${point.x} ${point.y})`}
      className={`${className}${stale ? ' stale' : ''}`}
      onClick={() => onSelect?.(point)}
    >
      {children}
      {DEBUG && (
        <text y={debugY} textAnchor="middle" className="dbg">
          {point.name ?? '?'}
        </text>
      )}
    </g>
  );
}
