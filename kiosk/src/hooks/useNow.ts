import { useEffect, useMemo, useState } from 'react';

/** Current time, truncated to the minute; re-renders at most once a minute (the kiosk runs 24/7). */
export function useNow(checkEveryMs = 15_000): Date {
  const [minute, setMinute] = useState(() => Math.floor(Date.now() / 60_000));
  useEffect(() => {
    const t = window.setInterval(() => setMinute(Math.floor(Date.now() / 60_000)), checkEveryMs);
    return () => window.clearInterval(t);
  }, [checkEveryMs]);
  return useMemo(() => new Date(minute * 60_000), [minute]);
}
