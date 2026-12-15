/* One bounded automatic retry for read requests; never retry a write. */
(() => {
  const pause = ms => new Promise(resolve => setTimeout(resolve, ms));
  window.csRead = async function(url, options={}) {
    if (String(options.method || 'GET').toUpperCase() !== 'GET') return fetch(url, options);
    for (let attempt=0; attempt<2; attempt++) {
      if (options.signal?.aborted) throw new DOMException('Aborted','AbortError');
      let response;
      try { response = await fetch(url, options); }
      catch (error) {
        if (attempt || error.name === 'AbortError' || options.signal?.aborted || !(error instanceof TypeError)) throw error;
        await pause(650); continue;
      }
      if (attempt || response.redirected || options.signal?.aborted || !((response.status===503 && response.headers.get('X-CineStreak-Retry')==='1') || [502,504].includes(response.status))) return response;
      // Release the failed response body before the next request.
      try { await response.body?.cancel(); } catch (_) {}
      await pause(650);
    }
  };
})();
