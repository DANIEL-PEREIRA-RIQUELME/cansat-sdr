/* CanSat Web Suite — Utilidades compartidas (tema 3 modos con 1 botón icono + helpers) */
window.CanSatUI = (() => {
  const THEMES = ['light', 'warm', 'dark'];
  const THEME_META = {
    light: { icon: '☀', label: 'Claro', title: 'Tema: Claro (clic → Arena)' },
    warm:  { icon: '◑', label: 'Arena', title: 'Tema: Arena marrón claro (clic → Oscuro)' },
    dark:  { icon: '☾', label: 'Oscuro', title: 'Tema: Oscuro (clic → Claro)' },
  };

  let currentTheme = 'light';
  const listeners = new Set();

  function readCssTokens() {
    const cs = getComputedStyle(document.documentElement);
    const get = (k) => cs.getPropertyValue(k).trim();
    const parseHex = (hex) => {
      const m = hex.match(/^#([0-9a-f]{6})$/i);
      if (!m) return [16, 20, 28];
      const n = parseInt(m[1], 16);
      return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
    };
    const scopeBg = get('--scope-bg') || '#10141c';
    return {
      bg: get('--bg'),
      surface: get('--surface'),
      surface2: get('--surface-2'),
      ink: get('--ink'),
      muted: get('--muted'),
      scopeBg,
      scopeBgRgb: parseHex(scopeBg),
      scopeGrid: get('--scope-grid'),
      scopeText: get('--scope-text'),
      stageBg: get('--stage-bg'),
      cAlim: get('--c-alim'),
      cRadio: get('--c-radio'),
      cI2c: get('--c-i2c'),
      cSat: get('--c-sat'),
      cAviso: get('--c-aviso'),
      tRadio: get('--t-radio'),
      tI2c: get('--t-i2c'),
    };
  }

  let cachedTokens = null;

  function applyTheme(theme) {
    if (!THEMES.includes(theme)) theme = 'light';
    currentTheme = theme;
    document.documentElement.dataset.theme = theme;
    try { localStorage.setItem('cansat-theme', theme); } catch {}
    cachedTokens = readCssTokens();

    const btn = document.getElementById('btnTheme');
    if (btn) {
      const meta = THEME_META[theme];
      btn.textContent = meta.icon;
      btn.title = meta.title;
      btn.setAttribute('aria-label', meta.title);
    }
    listeners.forEach((fn) => fn(theme, cachedTokens));
  }

  function initTheme(urlParams) {
    const saved = (() => { try { return localStorage.getItem('cansat-theme'); } catch { return null; } })();
    const initial = (urlParams && urlParams.get('theme'))
      || saved
      || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
    applyTheme(initial);

    const btn = document.getElementById('btnTheme');
    if (btn) {
      btn.onclick = () => {
        const idx = (THEMES.indexOf(currentTheme) + 1) % THEMES.length;
        applyTheme(THEMES[idx]);
      };
    }
  }

  function onThemeChange(fn) {
    listeners.add(fn);
  }

  function tokens() {
    if (!cachedTokens) cachedTokens = readCssTokens();
    return cachedTokens;
  }

  function observeHeaderHeight() {
    const hdr = document.querySelector('header');
    if (!hdr || typeof ResizeObserver === 'undefined') return;
    new ResizeObserver(() => {
      document.documentElement.style.setProperty('--hdr-h', hdr.offsetHeight + 'px');
    }).observe(hdr);
  }

  function downloadBlob(blob, filename) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function csvCell(v) {
    return '"' + String(v ?? '').replaceAll('"', '""') + '"';
  }

  function escapeHtml(s) {
    return String(s ?? '').replace(/[&<>"']/g, (c) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;',
    }[c]));
  }

  return { initTheme, applyTheme, onThemeChange, tokens, observeHeaderHeight, downloadBlob, csvCell, escapeHtml };
})();
