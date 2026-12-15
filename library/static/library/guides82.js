(() => {
  'use strict';
  const form = document.querySelector('[data-guide-search]');
  if (!form) return;
  const input = form.querySelector('input[name=q]');
  const list = document.getElementById('guide-suggestions');
  const status = document.getElementById('guide-suggestion-status');
  const category = form.querySelector('input[name=category]').value;
  let timer, controller, revision = 0;
  function clear() { list.replaceChildren(); list.hidden=true; status.textContent=''; }
  function display(payload) {
    list.replaceChildren();
    for (const item of payload.results || []) {
      const url = new URL(item.url, window.location.origin);
      if (url.origin !== window.location.origin) continue;
      const li=document.createElement('li'), a=document.createElement('a'), title=document.createElement('strong'), sub=document.createElement('small');
      a.href=url.pathname+url.search; title.textContent=item.title; sub.textContent=item.subtitle;
      a.append(title,sub); li.append(a); list.append(li);
    }
    list.hidden=!list.children.length;
    status.textContent=payload.catalogue_unavailable?'Catalogue temporarily unavailable; showing available guide matches.':(list.children.length?`${list.children.length} suggestions`:'No suggestions. Try searching all titles.');
  }
  async function fetchSuggestions(q, remote, token, signal) {
    const url = new URL(form.dataset.suggestions,window.location.origin);
    url.searchParams.set('q',q); url.searchParams.set('category',category);
    if(remote)url.searchParams.set('remote','1');
    const response=await fetch(url,{signal,credentials:'same-origin',headers:{Accept:'application/json'}});
    if(!response.ok)throw Error('Unavailable');
    const payload=await response.json();
    if(token===revision)display(payload);
  }
  input.addEventListener('input',()=>{
    clearTimeout(timer); if(controller)controller.abort(); revision++;
    const q=input.value.trim(); clear(); if(!q)return;
    const token=revision; controller=new AbortController(); const signal=controller.signal;
    timer=setTimeout(async()=>{
      try {
        await fetchSuggestions(q,false,token,signal);
        if(token===revision && !['anime','directors'].includes(category)) await fetchSuggestions(q,true,token,signal);
      } catch(e) { if(token===revision && e.name!=='AbortError') status.textContent='Suggestions temporarily unavailable. You can still submit your search.'; }
    },350);
  });
  form.addEventListener('keydown',e=>{if(e.key==='Escape'){clearTimeout(timer);if(controller)controller.abort();revision++;clear();input.focus();}});
  form.addEventListener('submit',()=>{clearTimeout(timer);if(controller)controller.abort();revision++;});
})();
