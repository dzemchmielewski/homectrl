import { useEffect, useState } from 'react';
import { connectLights } from '../api/lightSocket';
import { WS_LIGHT_URL } from '../config';
import type { ConnectionStatus, LightState } from '../types';

export function useLights() {
  const [status, setStatus] = useState<ConnectionStatus>('connecting');
  const [lights, setLights] = useState<Record<string, LightState>>({});
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  useEffect(
    () =>
      connectLights(WS_LIGHT_URL, {
        onStatus: setStatus,
        onLights: (list) => {
          setLights((prev) => {
            const next = { ...prev };
            for (const l of list) {
                next[l.name] = l;
            }
            return next;
          });
          setUpdatedAt(new Date());
        },
      }),
    [],
  );

  return { status, lights, updatedAt };
}
