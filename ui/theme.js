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

document.addEventListener('DOMContentLoaded', () => {
  if (navigator.clipboard?.writeText) {
    document.querySelectorAll('.prose pre').forEach(pre => {
      const button = document.createElement('button');
      button.className = 'copy-code';
      button.textContent = '复制代码';
      button.onclick = async () => {
        try {
          await navigator.clipboard.writeText(pre.textContent);
          button.textContent = '已复制';
        } catch {
          button.textContent = '请手动复制';
        }
        setTimeout(() => { button.textContent = '复制代码'; }, 1800);
      };
      pre.before(button);
    });
  }
  const anchors = [...document.querySelectorAll('.toc a')];
  if (!anchors.length) return;
  const sections = anchors.map(a => document.getElementById(a.hash.slice(1)));
  function update() {
    let current = 0;
    sections.forEach((section, i) => {
      if (section.getBoundingClientRect().top <= 115) current = i;
    });
    anchors.forEach((a, i) => a.classList.toggle('current', i === current));
  }
  update();
  addEventListener('scroll', update, {passive: true});
});
