(() => {
  'use strict';
  const form = document.querySelector('[data-chat-compose]');
  if (!form) return;
  const input = form.querySelector('textarea'), button = form.querySelector('button[type=submit]');
  const list = document.querySelector('[data-chat-list]'), status = document.querySelector('[data-chat-status]');
  const older = document.querySelector('[data-chat-older]');
  if (!input || !button || !list || !status) return;
  input.addEventListener('keydown', e => {
    if (e.key !== 'Enter' || e.shiftKey || e.ctrlKey || e.altKey || e.metaKey || e.isComposing || e.keyCode === 229 || e.repeat) return;
    e.preventDefault(); if (!button.disabled && input.value.trim()) form.requestSubmit();
  });
  if (form.dataset.live !== 'yes' || !window.fetch) return;
  const url = new URL(form.action, location.href); url.searchParams.set('live', '1');
  let timer, pending = false, sending = false, generation = 0, stopped = false, delay = 6000, failures = 0, uncertain = false;
  let ids = Array.from(list.querySelectorAll('[data-message-id]'), n => Number(n.dataset.messageId));
  const say = text => { if (status.textContent !== text) status.textContent = text; };
  const schedule = (ms=delay) => { clearTimeout(timer); if (!stopped && !document.hidden) timer = setTimeout(poll, ms); };
  const draw = (data, force=false) => {
    if (!data || !Array.isArray(data.messages)) throw Error('Invalid response');
    if (older) older.hidden = !data.has_older;
    const next = data.messages.map(m => m.id);
    if (ids.length === next.length && ids.every((id,i) => id === next[i])) { if(force) list.scrollTop=list.scrollHeight; return; }
    const atBottom = list.scrollHeight-list.scrollTop-list.clientHeight < 80;
    const anchor = Array.from(list.querySelectorAll('[data-message-id]')).find(n => n.getBoundingClientRect().bottom > list.getBoundingClientRect().top);
    const offset = anchor ? anchor.getBoundingClientRect().top - list.getBoundingClientRect().top : 0;
    const fragment = document.createDocumentFragment();
    for (const m of data.messages) {
      const article = document.createElement('article'); article.dataset.messageId=String(m.id);
      article.className='cs70-message'+(m.mine?' cs70-mine':'');
      const label = document.createElement('small'); label.textContent=m.sender+' · '+m.time;
      const body = document.createElement('p'); body.textContent=m.body; article.append(label,body); fragment.append(article);
    }
    if (!next.length) { const empty=document.createElement('p'); empty.className='account-muted'; empty.textContent='Start with a movie recommendation or say hello.'; fragment.append(empty); }
    list.replaceChildren(fragment); ids=next;
    if (force || atBottom) list.scrollTop=list.scrollHeight;
    else if (anchor) { const replacement=Array.from(list.children).find(n=>n.dataset.messageId===anchor.dataset.messageId); if(replacement) list.scrollTop+=replacement.getBoundingClientRect().top-list.getBoundingClientRect().top-offset; }
  };
  const request = async options => {
    const controller = new AbortController(); const timeout=setTimeout(()=>controller.abort(),30000);
    try {
      const response=await fetch(url,{credentials:'same-origin',cache:'no-store',signal:controller.signal,...options});
      if (response.redirected || [401,403,404].includes(response.status)) {
        stopped=true; clearTimeout(timer); list.replaceChildren(); button.disabled=true;
        say('Conversation unavailable or session expired. Return to Messages or sign in again.'); throw Error('Access ended');
      }
      if (response.status === 429) {
        const error = Error('Rate limited');
        error.rateLimited = true;
        throw error;
      }
      if (!response.ok) throw Error('Request failed');
      return await response.json();
    } finally { clearTimeout(timeout); }
  };
  async function poll() {
    if (pending || sending || stopped || document.hidden) return;
    pending=true; const revision=generation;
    try {
      const data=await request({method:'GET'});
      if (revision===generation && !stopped) { draw(data); failures=0; delay=6000; if(!uncertain) say('Live chat · checks for replies every 6 seconds while open.'); }
    } catch (_) { if(!stopped && revision===generation) { failures++; delay=Math.min(60000,6000*Math.pow(2,Math.min(failures,4))); if(!uncertain) say('Connection interrupted. Retrying automatically.'); } }
    finally { pending=false; schedule(); }
  }
  form.addEventListener('submit',async e=>{
    e.preventDefault(); if (sending || stopped || !input.value.trim()) return;
    const body=input.value; const data=new FormData(form); sending=true; generation++; clearTimeout(timer); button.disabled=true; input.readOnly=true; say('Sending…');
    try { const result=await request({method:'POST',body:data}); if(!stopped){draw(result,true);input.value='';uncertain=false;say('Sent · live chat is on.');delay=6000;failures=0;} }
    catch (error) { if(!stopped){uncertain=true;say(error.rateLimited?'Message rate limit reached. Your draft is kept; try again shortly.':'Send not confirmed. Check the conversation before retrying; your draft is kept.');} }
    finally { sending=false; input.readOnly=false; if(!stopped){button.disabled=false;input.focus();schedule(1000);} }
  });
  document.addEventListener('visibilitychange',()=>{ if(document.hidden) clearTimeout(timer); else schedule(0); });
  window.addEventListener('online',()=>schedule(0));
  window.addEventListener('pagehide',()=>clearTimeout(timer));
  window.addEventListener('pageshow',()=>schedule(0));
  list.scrollTop=list.scrollHeight; schedule(0);
})();
