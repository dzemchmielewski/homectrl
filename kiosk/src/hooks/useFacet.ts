import { useEffect, useState } from 'react';
import { connectFacet } from '../api/facetSocket';
import type { ConnectionStatus } from '../types';

/**
 * Subscribes to one backend facet and keeps the latest entry per device name.
 * `guard` must be a stable reference (a module-level function), not an inline lambda.
 */
export function useFacet<T extends { name: string }>(
  url: string,
  guard: (x: unknown) => x is T,
  healthCheck = true,
) {
  const [status, setStatus] = useState<ConnectionStatus>('connecting');
  const [entries, setEntries] = useState<Record<string, T>>({});
  const [updatedAt, setUpdatedAt] = useState<Date | null>(null);

  useEffect(
    () =>
      connectFacet(
        url,
        guard,
        {
          onStatus: setStatus,
          onEntries: (list) => {
            setEntries((prev) => {
              const next = { ...prev };
              for (const e of list) next[e.name] = e;
              return next;
            });
            setUpdatedAt(new Date());
          },
        },
        healthCheck,
      ),
    [url, guard, healthCheck],
  );

  return { status, entries, updatedAt };
}
