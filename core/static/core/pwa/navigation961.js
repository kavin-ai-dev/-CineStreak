/* Native same-origin navigation. No private page caching or custom URL history. */
(() => {
  'use strict';
  const bar = document.querySelector('[data-cs961-nav]');
  if (!bar) return;
  const back = bar.querySelector('[data-cs961-back]');
  const forward = bar.querySelector('[data-cs961-forward]');
  const label = bar.querySelector('[data-cs961-location]');
  const appURL = value => {
    try {
      const url = new URL(value, location.href);
      return url.origin === location.origin && /^https?:$/.test(url.protocol) &&
        (url.pathname === '/' || url.pathname === '/install/' ||
         url.pathname.startsWith('/accounts/') || url.pathname.startsWith('/cinema/'));
    } catch (_) { return false; }
  };
  const nav = window.navigation;
  const nativeHistory = !!(nav && typeof nav.entries === 'function' && typeof nav.traverseTo === 'function');
  const neighbor = direction => {
    if (!nativeHistory) return null;
    try {
      const entries = nav.entries();
      const index = entries.findIndex(entry => entry.key === nav.currentEntry?.key);
      const entry = index < 0 ? null : entries[index + direction];
      return entry && entry.url && appURL(entry.url) ? entry : null;
    } catch (_) { return null; }
  };
  // Older browsers: only offer Back when an internal referrer was observed on
  // a fresh navigation. Never infer a safe history entry from history.length alone.
  const marker = 'csNavigation961Back';
  if (!nativeHistory) {
    try {
      const type = performance.getEntriesByType('navigation')[0]?.type;
      const state = history.state;
      if (type === 'navigate' && history.length > 1 && document.referrer &&
          appURL(document.referrer) && (state === null || Object.getPrototypeOf(state) === Object.prototype)) {
        history.replaceState({...state, [marker]: true}, '');
      }
    } catch (_) { /* Discover/Home is always available. */ }
  }
  const fallbackBack = () => !nativeHistory && history.length > 1 && history.state?.[marker] === true;
  const sync = () => {
    const canBack = !!neighbor(-1) || fallbackBack();
    const description = canBack ? 'Go back' : 'Back to ' + (bar.querySelector('.cs961-start').textContent.trim());
    back.title = description;
    back.setAttribute('aria-label', description);
    forward.disabled = !neighbor(1);
    forward.title = forward.disabled ? 'No known forward page' : 'Go forward';
    label.textContent = document.title.replace(/\s*[|·—–-]\s*CineStreak\s*$/i, '').trim();
  };
  const traverse = entry => {
    // Do not navigate to a guessed URL if the browser rejects a history traversal.
    try { const result = nav.traverseTo(entry.key); result.committed.catch(() => {}); result.finished.catch(() => {}); }
    catch (_) { sync(); }
  };
  const plainClick = event => event.button === 0 && !event.ctrlKey && !event.metaKey && !event.shiftKey && !event.altKey;
  back.addEventListener('click', event => {
    if (!plainClick(event)) return;
    const entry = neighbor(-1);
    if (entry) { event.preventDefault(); traverse(entry); }
    else if (fallbackBack()) { event.preventDefault(); history.back(); }
    // Otherwise the real link safely opens Discover/Home in this window.
  });
  forward.addEventListener('click', () => { const entry = neighbor(1); if (entry) traverse(entry); });
  // Only normalize unmodified clicks on internal links. External links, explicit
  // downloads and intentional Ctrl/Command-clicks retain their native behavior.
  document.addEventListener('click', event => {
    if (!plainClick(event)) return;
    const link = event.target.closest?.('a[href]');
    if (link && link.target.toLowerCase() === '_blank' && !link.hasAttribute('download') && appURL(link.href)) {
      link.target = '_self';
    }
  }, true);
  window.addEventListener('pageshow', sync);
  window.addEventListener('popstate', sync);
  window.addEventListener('hashchange', sync);
  if (nativeHistory) nav.addEventListener('currententrychange', sync);
  sync();
})();
