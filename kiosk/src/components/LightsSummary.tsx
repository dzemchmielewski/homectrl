import type { LightState } from '../types';

interface Props {
  lights: Record<string, LightState>;
}

/** Status panel content of the "Home plan" view. */
export function LightsSummary({ lights }: Props) {
  const on = Object.values(lights).filter((l) => l.value).map((l) => l.name).sort();
  const known = Object.keys(lights).length > 0;
  return (
    <>
      <h1>{!known ? 'No data yet' : on.length ? `${on.length} on` : 'All lights off'}</h1>
      <ul>
        {on.map((n) => (
          <li key={n}>{n}</li>
        ))}
      </ul>
    </>
  );
}
