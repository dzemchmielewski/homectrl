/** One entry of the backend light list (see example.json). */
export interface LightState {
  id: number;
  name: string;
  create_at: string;
  value: boolean;
}

export type ConnectionStatus = 'connecting' | 'open' | 'closed';
