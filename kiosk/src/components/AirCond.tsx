import type { FloorMapPoint } from '../floorPlanMap';
import type { AirCondState } from '../types';
import { PointGroup } from './PointGroup';

interface Props {
  point: FloorMapPoint;
  state: AirCondState;
  stale: boolean;
  onSelect?: (p: FloorMapPoint) => void;
}

const W = 144;
const H = 68;

const fmt = (v: number | undefined, digits: number) => (v === undefined ? '–' : v.toFixed(digits));

/** Temperature band drives the accent color (see .aircond.* in styles.css). */
function band(t: number | undefined): 'unknown' | 'cold' | 'ok' | 'warm' | 'hot' {
  if (t === undefined) return 'unknown';
  if (t < 19) return 'cold';
  if (t <= 24) return 'ok';
  if (t <= 27) return 'warm';
  return 'hot';
}

export function AirCond({ point, state, stale, onSelect }: Props) {
  const { temperature, humidity, pressure } = state;
  return (
    <PointGroup
      point={point}
      className={`aircond ${band(temperature)}`}
      stale={stale}
      onSelect={onSelect}
      debugY={H / 2 + 14}
    >
      <rect className="ac-card" x={-W / 2} y={-H / 2} width={W} height={H} rx={10} />

      <text className="ac-temp" y={-6} textAnchor="middle">
        {fmt(temperature, 1)}
        <tspan className="ac-unit" dx={3}>°C</tspan>
      </text>

      <line className="ac-sep" x1={-W / 2 + 12} x2={W / 2 - 12} y1={4} y2={4} />

      {/* humidity: droplet icon + value */}
      <path
        className="ac-icon ac-drop"
        transform={`translate(${-W / 2 + 14} 12.5)`}
        d="M5 0 C5 0 0 6 0 8.5 A5 5 0 0 0 10 8.5 C10 6 5 0 5 0 Z"
      />
      <text className="ac-sub" x={-W / 2 + 30} y={24}>
        {fmt(humidity, 0)}
        <tspan className="ac-unit" dx={2}>%</tspan>
      </text>

      {/* pressure: gauge icon + value */}
      <g className="ac-icon" transform="translate(4 18.5)">
        <circle r={5.5} />
        <line x1={0} y1={0} x2={3} y2={-3.2} />
      </g>
      <text className="ac-sub" x={15} y={24}>
        {fmt(pressure, 0)}
        <tspan className="ac-unit" dx={2}>hPa</tspan>
      </text>

      {/* enlarged invisible touch target */}
      <rect x={-W / 2 - 8} y={-H / 2 - 8} width={W + 16} height={H + 16} fill="transparent" />
    </PointGroup>
  );
}
