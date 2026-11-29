import { DEBUG } from '../config';
import {FloorMapPoint} from "../floorPlanMap";


interface MarkerState {
  temperature: number;
  humidity: number;
  pressure: number;
}


interface Props {
  point: FloorMapPoint;
  state: MarkerState;
  stale: boolean;
  onSelect?: (p: FloorMapPoint) => void;
}

export function AirCond({ point, state, stale, onSelect }: Props) {
  return (
      <g>TODO</g>
  );
}
