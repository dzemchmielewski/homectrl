import { WS_LIGHT_URL } from '../config';
import { isLight } from '../types';
import { useFacet } from './useFacet';

export function useLights() {
  const { status, entries, updatedAt } = useFacet(WS_LIGHT_URL, isLight);
  return { status, lights: entries, updatedAt };
}
