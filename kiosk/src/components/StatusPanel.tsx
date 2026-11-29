import type { ConnectionStatus, LightState } from '../types';

interface Props {
  status: ConnectionStatus;
  lights: Record<string, LightState>;
  updatedAt: Date | null;
}

const LABEL: Record<ConnectionStatus, string> = {
  open: 'Connected',
  connecting: 'Connecting…',
  closed: 'Backend unreachable, retrying',
};

export function StatusPanel({ status, lights, updatedAt }: Props) {
  const on = Object.values(lights).filter((l) => l.value).map((l) => l.name).sort();
  const known = Object.keys(lights).length > 0;
  return (
    <aside className="panel">
      <div className={`conn ${status}`}>
        <span className="dot" />
        {LABEL[status]}
      </div>
      <h1>{!known ? 'No data yet' : on.length ? `${on.length} on` : 'All lights off'}</h1>
      <ul>
        {on.map((n) => (
          <li key={n}>{n}</li>
        ))}
      </ul>
      <footer>
        {updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}` : ''}
      </footer>
    </aside>
  );
}
