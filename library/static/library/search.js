(() => {
  const root = document.querySelector('.live-search');
  if (!root) return;
  const input = root.querySelector('#query'), panel = root.querySelector('#search-suggestions'), status = root.querySelector('#search-status');
  let timer, generation = 0, running = null, queued = null;
  const memo = new Map();
  let lastRows = [];
  const localMatches = key => (window.csCatalog || []).filter(r=>r.title.toLowerCase().includes(key)).slice(0,7);
  function close() { panel.hidden = true; panel.replaceChildren(); }
  function cancel() { clearTimeout(timer); queued = null; generation++; }
  function message(text) { panel.replaceChildren(); const p = document.createElement('p'); p.className = 'suggest-message'; p.textContent = text; panel.append(p); panel.hidden = false; status.textContent = text; }
  function show(rows, provisional = false) {
    lastRows = rows;
    panel.replaceChildren();
    if (!rows.length) { message('No matching titles. Try another search.'); return; }
    for (const item of rows) {
      const a = document.createElement('a'); a.className = 'suggest-row'; a.href = item.url + '?quick=1';
      if (item.poster) { const img = document.createElement('img'); img.src = item.poster; img.alt = ''; img.width = 38; img.height = 55; a.append(img); }
      const info = document.createElement('span'), title = document.createElement('strong'), meta = document.createElement('small');
      title.textContent = item.title; meta.textContent = [item.release_display||item.year, item.upcoming?'Scheduled':'', item.kind === 'tv' ? 'Series' : 'Film', item.rank93 ? `#${item.rank93} · TMDB chart snapshot` : ''].filter(Boolean).join(' · ');
      info.append(title, meta); a.append(info); panel.append(a);
    }
    if (provisional) { const p = document.createElement('p'); p.className='suggest-message'; p.textContent='Updating suggestions…'; panel.append(p); }
    panel.hidden = false; status.textContent = `${rows.length} suggestions available. Use Tab or down arrow to browse.`;
  }
  function run(work) {
    running = work().finally(() => { running=null; const next=queued; queued=null; if(next)run(next); });
  }
  window.csWaitForSuggestions = () => running || Promise.resolve();
  input.addEventListener('input', () => {
    cancel(); close(); lastRows=[]; status.textContent = '';
    const q = input.value.trim(), key = q.toLowerCase();
    if (!q.length) return;
    const cached = memo.get(key);
    if (cached && Date.now() - cached.time < 120000) { show(cached.rows); return; }
    const previous = [...memo.entries()].filter(([prefix, v]) => key.startsWith(prefix) && Date.now()-v.time<120000).sort((a,b)=>b[0].length-a[0].length)[0];
    const candidates = [...new Map([...(previous ? previous[1].rows.filter(item => item.title.toLowerCase().includes(key)) : []), ...localMatches(key)].map(r=>[r.url,r])).values()].slice(0,7);
    if (candidates.length) show(candidates,true); else message('Searching…');
    const id = generation;
    timer = setTimeout(() => {
      const work = async () => {
      try {
        const url = new URL(root.dataset.suggestUrl, location.href); url.searchParams.set('q', q);
        const {response, data} = await window.csBoundedRead(url, {headers: {'Accept':'application/json'}}, async response => {
          if (response.redirected) throw new Error('Sign in again to search.');
          if (response.status === 429) return {response, data:{error:'Too many searches. Please try again shortly.'}};
          const data = await response.json();
          if (response.ok && !Array.isArray(data.results)) throw new Error('Invalid search response');
          return {response, data};
        }, 12000, false);
        if (response.ok) { window.csRememberCatalog?.(data.results); }
        if (generation !== id) return;
        if (!response.ok) { if(lastRows.length){show(lastRows,true);status.textContent='Showing saved matches. Live search is temporarily unavailable.';panel.lastElementChild.textContent='Saved matches · live search unavailable';}else message(data.error || 'Search unavailable. Try again.'); return; }
        if (memo.size >= 40) memo.delete(memo.keys().next().value);
        memo.set(key, {rows:data.results, time:Date.now()}); if(data.results.length || !candidates.length) show(data.results); else {show(candidates,true); panel.lastElementChild.textContent='Saved matches · no live matches returned';}
      } catch (error) {
        if (generation === id && error.name !== 'AbortError') {if(lastRows.length){show(lastRows,true);panel.lastElementChild.textContent='Saved matches · live search unavailable';}else message('Connection interrupted. Press Search to retry.');}
      }
      };
      if (running) queued = work; else run(work);
    }, q.length === 1 ? 450 : 230);
  });
  document.addEventListener('click', e => { const a=e.target.closest('a.suggest-row, a.lib-card'); if(a && !e.ctrlKey && !e.metaKey && !e.shiftKey && !e.altKey && e.button===0) { a.classList.add('is-opening'); status.textContent='Opening title…'; } });
  root.addEventListener('keydown', e => {
    if (e.key === 'Escape') { cancel(); close(); input.focus(); return; }
    const links = [...panel.querySelectorAll('a')];
    if (panel.hidden || !links.length || !['ArrowDown','ArrowUp'].includes(e.key)) return;
    e.preventDefault(); const i = links.indexOf(document.activeElement);
    if (e.key === 'ArrowDown') links[Math.min(i + 1, links.length-1)].focus();
    else if (i <= 0) input.focus(); else links[i-1].focus();
  });
  document.addEventListener('click', e => { if (!root.contains(e.target)) { cancel(); close(); } });
  root.querySelector('form').addEventListener('submit', () => { cancel(); close(); });
})();
