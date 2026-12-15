(() => {
  const content = document.querySelector('#title-content');
  if (!content) return;
  function setupSeasons() {
    const form = content.querySelector('#season-form'), target = content.querySelector('#episode-content');
    if (!form || !target) return;
    const select = form.querySelector('#season');
    let sequence = 0, busy = false, pending = false;
    async function load() {
      if(busy){pending=true;sequence++;return;}busy=true;const id=++sequence;
      const url = new URL(location.href); url.search = ''; url.searchParams.set('season', select.value); url.searchParams.set('fragment','1');
      target.textContent = 'Loading episodes…'; target.setAttribute('aria-busy','true');
      try {
        const response = await (window.csRead || fetch)(url,{headers:{'Accept':'text/html'}});
        if (!response.ok || response.redirected) throw new Error('Unavailable');
        const html = await response.text(); if (id !== sequence) return;
        target.innerHTML = html;
        const visible = new URL(location.href); visible.search = ''; visible.searchParams.set('season',select.value); history.replaceState(null,'',visible);
      } catch(e) {
        if (id !== sequence || e.name === 'AbortError') return;
        target.textContent = 'Could not load episodes. Use Show episodes to retry.';
        const retry = document.createElement('button'); retry.type='button'; retry.className='nav-cta'; retry.textContent='Retry'; retry.addEventListener('click',load); target.append(' ',retry);
      } finally {busy=false;if(pending){pending=false;load();}else target.removeAttribute('aria-busy');}
    }
    select.addEventListener('change',load);
    form.addEventListener('submit',e=>{e.preventDefault();load();});
    if (target.dataset.autoload) load();
  }
  async function fullDetails() {
    const url = new URL(location.href); url.searchParams.set('quick','1'); url.searchParams.set('full','1');
    let timer;
    try {
      const controller=new AbortController(); timer=setTimeout(()=>controller.abort(),45000);
      const response = await (window.csRead || fetch)(url,{signal:controller.signal,headers:{'Accept':'text/html'},cache:'no-store'});
      if (!response.ok || response.redirected) throw new Error('Unavailable');
      const doc = new DOMParser().parseFromString(await response.text(),'text/html');
      const next = doc.querySelector('#title-content'); if (!next || next.dataset.fullDetail!=='1' || !next.querySelector('.cinematic-detail')) throw new Error('Unavailable');
      delete content.dataset.preview; content.dataset.fullDetail='1';
      content.replaceChildren(...next.childNodes); setupSeasons(); window.csEnhanceArtwork?.(); window.csLoadRelated?.();
      document.title=doc.title||document.title;
    } catch(e) { const status = document.querySelector('#detail-loading'); if(status) status.textContent='Full details are temporarily unavailable. Your preview remains visible; use Open full details to retry.'; delete content.dataset.preview; window.csLoadRelated?.(); } finally { clearTimeout(timer); }
  }
  if(content.dataset.preview) fullDetails(); else setupSeasons();
})();