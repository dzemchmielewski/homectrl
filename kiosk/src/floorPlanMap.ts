/**
 * Maps of positions on the floor plan.
 * Coordinates are pixels of public/floorplan.png (1024 x 600).
 */

export const PLAN_W = 750;
export const PLAN_H = 600;

export interface FloorMapPoint {
  id: string;
  name: string | null;
  x: number;
  y: number;
  small?: boolean;
}

export const LIGHT_POINTS: FloorMapPoint[] = [
  { id: 'backyard', name: 'backyard', x: 88, y: 12 },
  { id: 'lroom', name: 'lroom', x: 162, y: 149 },
  { id: 'froom1', name: 'froom1', x: 395, y: 152 },
  { id: 'froom2', name: 'froom2', x: 420, y: 153 },
  { id: 'jroom', name: 'jroom', x: 602, y: 152 },
  { id: 'droom', name: 'droom', x: 122, y: 303 },
  { id: 'uroom', name: 'uroom', x: 634, y: 303 },
  { id: 'shed', name: 'shed', x: 729, y: 347 },
  { id: 'kitchen', name: 'kitchen', x: 102, y: 465 },
  { id: 'pantry', name: 'pantry', x: 218, y: 500 },
  { id: 'hall', name: 'hall', x: 299, y: 466 },
  { id: 'bathroom', name: 'bathroom', x: 412, y: 459 },
  { id: 'bedroom', name: 'bedroom', x: 599, y: 465 },
  { id: 'c1', name: 'C1', x: 260, y: 575 },
  // Seven small lower-left points: not assigned yet.
  { id: 'small-1', name: null, x: 44, y: 414, small: true },
  { id: 'small-2', name: null, x: 79, y: 414, small: true },
  { id: 'small-3', name: null, x: 34, y: 441, small: true },
  { id: 'small-4', name: null, x: 34, y: 510, small: true },
  { id: 'small-5', name: null, x: 49, y: 531, small: true },
  { id: 'small-6', name: null, x: 94, y: 532, small: true },
  { id: 'small-7', name: null, x: 140, y: 532, small: true },
];

export const AIR_COND_POINTS: FloorMapPoint[] = [
  { id: 'hall', name: 'hall', x: 512, y: 250 },
];
