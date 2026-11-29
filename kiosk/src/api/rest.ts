import { BACKEND_URL } from '../config';

/** Thin REST helper for future features (popups etc.). Not used by the light view yet. */
export async function getJson<T>(path: string, timeoutMs = 5_000): Promise<T> {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), timeoutMs);
  try {
    const res = await fetch(`${BACKEND_URL}${path}`, { signal: ctl.signal });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as T;
  } finally {
    clearTimeout(timer);
  }
}
