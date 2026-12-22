/*
 * Metro design: the alternative look of the site (public/metro/metro.css), switched on and off by the visitor.
 *
 * Plain script (no build step), loaded in the <head> so the choice applies before the first paint, on the React app and on
 * the generated catalog pages alike. The stylesheet and its font are only requested once the design is on.
 *
 *   localStorage "12axes:ui" = "metro" | absent (classic)
 *   <html data-ui="metro">   every rule of metro.css hangs from this attribute
 *   ?ui=metro / ?ui=classic  in a link picks the design (handy for sharing it)
 *   window.axesUi            { get(), set(name), toggle() }; fires "axes-ui-change"
 *
 * Nya mode (public/cute/) brings its own theme, drawn on the classic layout: while it is on, this design steps aside and
 * comes back when nya mode is turned off.
 */
(function () {
  'use strict';
  if (window.axesUi) return;

  var KEY = '12axes:ui';
  var EVENT = 'axes-ui-change';
  var root = document.documentElement;
  var script = document.currentScript;
  var BASE = script && script.src ? script.src.replace(/[^/]*$/, '') : '/metro/';
  var FONT = 'https://fonts.googleapis.com/css2?family=Overpass:wght@400..900&display=swap';

  function read() {
    try {
      return window.localStorage.getItem(KEY) === 'metro' ? 'metro' : 'classic';
    } catch (e) {
      return 'classic';
    }
  }
  function save(name) {
    try {
      if (name === 'metro') window.localStorage.setItem(KEY, 'metro');
      else window.localStorage.removeItem(KEY);
    } catch (e) {
      // Storage blocked: the choice lasts until the page is reloaded.
    }
  }

  var choice = read();
  var fromUrl = /[?&]ui=(metro|classic)\b/.exec(location.search);
  if (fromUrl) {
    choice = fromUrl[1];
    save(choice);
  }

  var loaded = false;
  function link(href, blocking) {
    var el = document.createElement('link');
    el.rel = 'stylesheet';
    el.href = href;
    // Scripts insert stylesheets without holding the paint; this asks for it, so the classic look does not flash first.
    if (blocking) el.setAttribute('blocking', 'render');
    document.head.appendChild(el);
    return el;
  }

  function apply() {
    var on = choice === 'metro' && !root.hasAttribute('data-nya');
    if (!on) {
      root.removeAttribute('data-ui');
    } else if (loaded) {
      root.setAttribute('data-ui', 'metro');
    } else {
      loaded = true;
      link(FONT, false);
      link(BASE + 'metro.css?v=1', document.readyState === 'loading');
      root.setAttribute('data-ui', 'metro');
    }
    paintButtons();
  }

  function set(name) {
    var next = name === 'metro' ? 'metro' : 'classic';
    if (next === choice) return;
    choice = next;
    save(choice);
    apply();
    window.dispatchEvent(new CustomEvent(EVENT, { detail: choice }));
  }

  window.axesUi = {
    get: function () { return choice; },
    set: set,
    toggle: function () { set(choice === 'metro' ? 'classic' : 'metro'); }
  };

  new MutationObserver(apply).observe(root, { attributes: true, attributeFilter: ['data-nya'] });
  // Another tab changed the design.
  window.addEventListener('storage', function (event) {
    if (event.key !== KEY && event.key !== null) return;
    choice = read();
    apply();
    window.dispatchEvent(new CustomEvent(EVENT, { detail: choice }));
  });

  // ---------- button on pages whose header is generated HTML (catalogs, profiles, tree) ----------
  // The React screens have their own (src/components/UiDesignToggle.tsx).
  var LABELS = {
    pt: 'Design de mapa do metrô',
    en: 'Metro map design',
    es: 'Diseño de mapa de metro',
    de: 'U-Bahn-Plan-Design',
    it: 'Design a mappa della metro',
    fr: 'Design plan de métro',
    ru: 'Дизайн в стиле схемы метро',
    zh: '地铁图设计',
    hi: 'मेट्रो मैप डिज़ाइन'
  };
  var ICON =
    '<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M3 18h5l8-12h5"/><path d="M3 6h5l2.5 3.75M13.5 14.25 16 18h5"/><circle cx="12" cy="12" r="2.5"/></svg>';

  function paintButtons() {
    var list = document.querySelectorAll('[data-ui-toggle]');
    for (var i = 0; i < list.length; i++) list[i].setAttribute('aria-checked', String(choice === 'metro'));
  }
  function mountButton() {
    var actions = document.querySelector('.sh .sh-actions');
    if (!actions || actions.querySelector('[data-ui-toggle]')) return;
    var lang = (root.getAttribute('lang') || 'pt').slice(0, 2).toLowerCase();
    var button = document.createElement('button');
    button.type = 'button';
    button.className = 'ui-toggle';
    button.setAttribute('data-ui-toggle', '');
    button.setAttribute('role', 'switch');
    button.setAttribute('aria-label', LABELS[lang] || LABELS.en);
    button.title = LABELS[lang] || LABELS.en;
    button.innerHTML = ICON;
    button.addEventListener('click', window.axesUi.toggle);
    actions.appendChild(button);
    paintButtons();
  }
  // The button's own look is inline: it has to show on the classic design, where metro.css is not loaded.
  var style = document.createElement('style');
  style.textContent =
    '.ui-toggle{display:inline-grid;place-items:center;flex:none;width:36px;height:36px;padding:0;border:1.5px solid #D2CEC2;border-radius:50%;' +
    'background:transparent;color:#5B5A55;cursor:pointer}' +
    '.ui-toggle svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round;stroke-linejoin:round}' +
    '.ui-toggle:hover{background:#ECE8DC;color:#102E24}' +
    '.ui-toggle:focus-visible{outline:3px solid #880912;outline-offset:2px}' +
    'html[data-quiz-theme="dark"] .ui-toggle{border-color:#3A3F3B;color:#B5B3A8}' +
    'html[data-quiz-theme="dark"] .ui-toggle:hover{background:#232824;color:#F4F1E8}' +
    '.e-nav .e-wrap>.ui-toggle{margin-left:auto}' +
    '.is-tinted .ui-toggle{color:#fff;border-color:rgba(255,255,255,.35)}';
  document.head.appendChild(style);

  apply();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', mountButton);
  else mountButton();
})();
