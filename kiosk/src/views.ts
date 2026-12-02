/**
 * Views selectable with the buttons in the right status panel.
 * To add one: add an entry here, then render its main content and its panel content in App.tsx.
 */
export const VIEWS = [
  { id: 'plan', label: 'Home plan' },
  { id: 'calendar', label: 'Calendar' },
] as const;

export type ViewId = (typeof VIEWS)[number]['id'];
