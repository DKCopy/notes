'use strict';
(() => {
  const saved = () => {
    try { return localStorage.getItem('notes-color-mode'); }
    catch { return null; }
  };
  const root = document.documentElement;
  const preferred = window.matchMedia('(prefers-color-scheme: dark)');
  const mode = saved();
  if (mode === 'dark' || mode === 'light') root.dataset.theme = mode;
  document.addEventListener('DOMContentLoaded', () => {
    const toggle = document.querySelector('[data-theme-switch]');
    const dark = () => root.dataset.theme ? root.dataset.theme === 'dark' : preferred.matches;
    const sync = () => toggle.setAttribute('aria-pressed', String(dark()));
    toggle.hidden = false;
    sync();
    preferred.addEventListener('change', sync);
    toggle.addEventListener('click', () => {
      root.dataset.theme = dark() ? 'light' : 'dark';
      try { localStorage.setItem('notes-color-mode', root.dataset.theme); } catch {}
      sync();
    });
  });
})();
