(() => {
  'use strict';
  let pending = null;
  const standalone = () => window.matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
  const sync = () => {
    document.querySelectorAll('[data-pwa-prompt]').forEach(el => { el.hidden = standalone() || !pending; });
    document.querySelectorAll('[data-pwa-installed]').forEach(el => { el.hidden = !standalone(); });
    document.querySelectorAll('[data-pwa-instructions]').forEach(el => { el.hidden = standalone(); });
  };
  window.addEventListener('beforeinstallprompt', event => { event.preventDefault(); pending = event; sync(); });
  window.addEventListener('appinstalled', () => { pending = null; sync(); });
  document.addEventListener('click', async event => {
    if (!event.target.closest('[data-pwa-prompt]') || !pending) return;
    const prompt = pending; pending = null; sync();
    try { await prompt.prompt(); await prompt.userChoice; } catch (_) { /* manual instructions remain */ }
    sync();
  });
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', sync); else sync();
  if (window.isSecureContext && 'serviceWorker' in navigator) {
    navigator.serviceWorker.register('/sw.js', {scope:'/'}).catch(() => { /* normal site remains usable */ });
  }
})();
