/* Network-only worker. No CacheStorage, no offline writes, no private response storage. */
const offline = `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#101015"><title>CineStreak | Offline</title><style>body{background:#101015;color:#f5f2ee;font:16px system-ui;margin:0;min-height:100vh;display:grid;place-items:center}main{max-width:28rem;padding:2rem}h1{font-size:2rem}a{display:inline-block;color:#101015;background:#edab79;padding:.85rem 1.25rem;border-radius:.75rem;text-decoration:none;font-weight:700}p{line-height:1.6;color:#c5c2c5}</style></head><body><main><h1>cine<span style="color:#edab79">streak.</span></h1><h2>You're offline or the server is unreachable.</h2><p>Your viewing history and messages need a connection. Nothing has been queued or marked as watched. Reconnect and try again.</p><a href="/">Return to CineStreak</a></main></body></html>`;
self.addEventListener('install', event => event.waitUntil(self.skipWaiting()));
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
  const request = event.request;
  const url = new URL(request.url);
  if (request.method !== 'GET' || request.mode !== 'navigate' || url.origin !== self.location.origin) return;
  if (!(url.pathname === '/' || url.pathname === '/install/' || url.pathname.startsWith('/accounts/') || url.pathname.startsWith('/cinema/'))) return;
  event.respondWith(fetch(request).catch(() => new Response(offline, {
    status: 503, headers: {'Content-Type':'text/html; charset=utf-8','Cache-Control':'no-store'}
  })));
});
