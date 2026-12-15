(() => {
  const initialized = new WeakSet();
  function setup(section) {
    if (section.closest('[data-preview="1"]')) return;
    if (initialized.has(section)) return;
    initialized.add(section);
    const groups = [...section.querySelectorAll('[data-related-group]')];
    const states = new WeakMap();
    let queue = Promise.resolve();
    function load(group, force=false) {
      const state = states.get(group) || {busy:false,done:false}; states.set(group,state);
      if (state.busy || (state.done && !force)) return;
      state.busy = true;
      const output = group.querySelector('[data-related-results]');
      output.textContent = 'Finding related stories…'; output.setAttribute('aria-busy','true');
      queue = queue.catch(()=>{}).then(async () => {
        let timer;
        try {
          if (!section.isConnected) return;
          const url = new URL(group.querySelector('[data-related-link]').href);
          url.searchParams.set('fragment','1');
          const controller = new AbortController(); timer = setTimeout(()=>controller.abort(),45000);
          const response = await (window.csRead || fetch)(url,{signal:controller.signal,headers:{Accept:'text/html'}});
          if (response.redirected) throw new Error('Session expired');
          if (!response.ok && response.status !== 503) throw new Error('HTTP ' + response.status);
          const doc = new DOMParser().parseFromString(await response.text(),'text/html');
          const wrapper = doc.querySelector('[data-related-response]');
          const error = wrapper?.querySelector('[data-related-error]');
          if (error) {
            if (section.isConnected) output.textContent = error.textContent + ' Select Explore / retry to try again.';
            return;
          }
          const rail = wrapper?.querySelector('.cs54-rail');
          if (!response.ok || !rail) throw new Error('Unexpected response');
          if (section.isConnected) { output.replaceChildren(rail); state.done=true; }
        } catch(e) {
          if (section.isConnected) output.textContent=(e.name==='AbortError'?'Request timed out.': 'Could not load this section (' + (e.message || 'network error') + ').') + ' Select Explore / retry to try again.';
        } finally { clearTimeout(timer); state.busy=false; output.removeAttribute('aria-busy'); }
      });
    }
    groups.forEach(group=>group.querySelector('[data-related-link]').addEventListener('click',e=>{
      if(e.ctrlKey||e.metaKey||e.shiftKey||e.altKey||e.button!==0)return;
      e.preventDefault();load(group,true);
    }));
    const start=()=>groups.forEach(group=>load(group));
    if ('IntersectionObserver' in window) {
      const observer = new IntersectionObserver(entries=>{
        if(entries.some(e=>e.isIntersecting)){observer.disconnect();start();}
      },{rootMargin:'200px'});observer.observe(section);
    } else start();
  }
  function scan(){document.querySelectorAll('[data-related]').forEach(setup);}
  window.csLoadRelated=scan; scan();
  const main=document.querySelector('main');if(main)new MutationObserver(scan).observe(main,{childList:true,subtree:true});
})();
