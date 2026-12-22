import { t } from '../i18n';
import { setUiDesign, useUiDesign } from '../utils/uiDesign';

/** Header button that switches between the classic design and the metro one. The look comes from public/metro/metro.js. */
export function UiDesignToggle() {
  const isMetro = useUiDesign() === 'metro';
  return (
    <button
      className="ui-toggle"
      type="button"
      role="switch"
      aria-checked={isMetro}
      aria-label={t.settings.metroDesign}
      title={t.settings.metroDesign}
      onClick={() => setUiDesign(isMetro ? 'classic' : 'metro')}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M3 18h5l8-12h5" />
        <path d="M3 6h5l2.5 3.75M13.5 14.25 16 18h5" />
        <circle cx="12" cy="12" r="2.5" />
      </svg>
    </button>
  );
}
