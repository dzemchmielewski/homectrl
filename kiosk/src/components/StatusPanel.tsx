import type { ReactNode } from 'react';
import type { ConnectionStatus } from '../types';
import { VIEWS, type ViewId } from '../views';

interface Props {
  /** connection state / last update of the active view's data source */
  status: ConnectionStatus;
  updatedAt: Date | null;
  active: ViewId;
  onSelect: (view: ViewId) => void;
  /** panel content of the active view; slides down whenever the view changes */
  children: ReactNode;
}

const LABEL: Record<ConnectionStatus, string> = {
  open: 'Connected',
  connecting: 'Connecting…',
  closed: 'Backend unreachable, retrying',
};

export function StatusPanel({ status, updatedAt, active, onSelect, children }: Props) {
  return (
    <aside className="panel">
      <div className={`conn ${status}`}>
        <span className="dot" />
        {LABEL[status]}
      </div>
      <nav className="nav">
        {VIEWS.map((v) => (
          <button
            key={v.id}
            type="button"
            className={`nav-btn${v.id === active ? ' active' : ''}`}
            aria-pressed={v.id === active}
            onClick={() => onSelect(v.id)}
          >
            {v.label}
          </button>
        ))}
      </nav>
      <div className="panel-body" key={active}>
        {children}
      </div>
      <footer>
        {updatedAt ? `Updated ${updatedAt.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second: '2-digit' })}` : ''}
      </footer>
    </aside>
  );
}
