(() => {
  'use strict';
  const link = document.querySelector('[data-unread-url]');
  if (!link || !window.fetch) return;
  const badge = link.querySelector('[data-unread-badge]');
  let timer, busy = false, stopped = false;
  function schedule(ms = 30000) { clearTimeout(timer); if (!document.hidden && !stopped) timer = setTimeout(refresh, ms); }
  async function refresh() {
    if (busy || document.hidden || stopped) return;
    busy = true;
    const controller = new AbortController(); const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(link.dataset.unreadUrl, {credentials:'same-origin',cache:'no-store',signal:controller.signal});
      if (response.redirected || [401,403].includes(response.status)) { stopped = true; badge.hidden = true; return; }
      if (!response.ok) return;
      const data = await response.json();
      if (!Number.isSafeInteger(data.count) || data.count < 0) return;
      badge.textContent = data.count > 99 ? '99+' : String(data.count);
      badge.hidden = data.count === 0;
      link.setAttribute('aria-label', data.count ? `Open messages, ${data.count} unread` : 'Open messages');
    } catch (_) { /* Keep last known count on a temporary connection failure. */ }
    finally { clearTimeout(timeout); busy = false; schedule(); }
  }
  document.addEventListener('visibilitychange', () => { if (document.hidden) clearTimeout(timer); else schedule(0); });
  window.addEventListener('pagehide', () => clearTimeout(timer));
  window.addEventListener('pageshow', () => schedule(0));
  schedule(0);
})();
