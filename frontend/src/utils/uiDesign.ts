import { useSyncExternalStore } from 'react';

/**
 * Which design the site wears: the classic one or the "metro" alternative. The choice lives in public/metro/metro.js, a
 * plain script that index.html loads before React and that the generated catalog pages share.
 */
export type UiDesign = 'classic' | 'metro';

interface UiApi {
  get(): UiDesign;
  set(design: UiDesign): void;
}

const EVENT = 'axes-ui-change';

function api(): UiApi | null {
  if (typeof window === 'undefined') return null;
  return (window as unknown as { axesUi?: UiApi }).axesUi ?? null;
}

function subscribe(onChange: () => void) {
  window.addEventListener(EVENT, onChange);
  return () => window.removeEventListener(EVENT, onChange);
}

const read = (): UiDesign => api()?.get() ?? 'classic';

export function setUiDesign(design: UiDesign): void {
  api()?.set(design);
}

export function useUiDesign(): UiDesign {
  return useSyncExternalStore(subscribe, read, () => 'classic');
}
