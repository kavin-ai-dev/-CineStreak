(() => {
  const stage=document.querySelector('#discovery-stage'), results=document.querySelector('#search-results'), shelves=document.querySelector('#genre-shelves');
  if(!stage || !results || !shelves) return;
  const form=stage.querySelector('form'), input=form.querySelector('input');
  const art=document.querySelector('#discovery-art');
  window.csCatalog=[];
  // Only public title metadata; never persist account or watch history.
  const storageKey='cs-public-catalog-v1';
  function valid(r){try{const u=new URL(r.url,location.href);return u.origin===location.origin && /\/title\/(movie|tv)\/\d+\/$/.test(u.pathname) && typeof r.title==='string' && (!r.poster || /^https:\/\/image\.tmdb\.org\//.test(r.poster)) && (!r.backdrop || /^https:\/\/image\.tmdb\.org\//.test(r.backdrop));}catch(e){return false;}}
  try{const data=JSON.parse(localStorage.getItem(storageKey)||'null');if(data && Date.now()-data.time<86400000 && Array.isArray(data.rows))window.csCatalog=data.rows.filter(valid).slice(0,400);}catch(e){}
  window.csRememberCatalog=rows=>{const combined=new Map([...window.csCatalog,...rows.filter(valid)].map(r=>[r.url,r]));window.csCatalog=[...combined.values()].slice(-400);try{localStorage.setItem(storageKey,JSON.stringify({time:Date.now(),rows:window.csCatalog}));}catch(e){}};
  let searchController, searchSeq=0, artSeq=0;
  function backdrop(url){if(!url)return;const id=++artSeq;const im=new Image(); im.alt='';im.referrerPolicy='no-referrer';im.onload=()=>{if(id===artSeq)art.replaceChildren(im);};im.src=url;}
  function card(r){const a=document.createElement('a');a.className='lib-card cs-rail-card';a.href=r.url+'?quick=1';const poster=document.createElement('div');poster.className='lib-poster';if(r.poster){const img=document.createElement('img');img.alt='';img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';img.src=r.poster;poster.append(img);}else poster.textContent='▰';const name=document.createElement('strong');name.textContent=r.title;const meta=document.createElement('span');meta.className='account-muted';meta.textContent=[r.release_display||r.date||r.year,r.upcoming?'Scheduled':'',r.kind==='tv'?'Series':'Film'].filter(Boolean).join(' · ');a.append(poster,name,meta);return a;}
  let active=0;const queue=[];const queuedSections=new Set();const lastLoad=new WeakMap();
  function enqueue(section){if(queuedSections.has(section))return;queuedSections.add(section);queue.push(section);pump();}
  function pump(){if(shelves.hidden || (document.activeElement===input && input.value.trim()))return;while(active<2&&queue.length){const section=queue.shift();active++;load(section).finally(()=>{queuedSections.delete(section);active--;pump();});}}
  function renderRail(rail,rows,remember=true){const signature=JSON.stringify(rows.map(r=>[r.url,r.title,r.poster,r.release_display,r.date,r.year,r.upcoming]));if(rail.dataset.signature!==signature){rail.replaceChildren(...rows.map(card));rail.dataset.signature=signature;}if(!rows.length)rail.textContent='No titles available yet.';if(remember)window.csRememberCatalog(rows);if(!results.dataset.query&&!art.firstElementChild){const r=rows.find(x=>x.backdrop);if(r)backdrop(r.backdrop);}}
  function savedShelf(section){
    const key='cs-rail-v1:'+section.dataset.feed;
    try{const obj=JSON.parse(localStorage.getItem(key)||'null');const age=Date.now()-obj?.time;if(obj&&age>=0&&age<86400000&&Array.isArray(obj.rows)){const rows=obj.rows.filter(valid);return {time:obj.time,rows};}}catch(e){}
    return null;
  }
  function hydrate(section){
    const saved=savedShelf(section);
    if(saved?.rows.length)renderRail(section.querySelector('.cs-rail'),saved.rows,false);
    return saved;
  }
  async function load(section){lastLoad.set(section,Date.now());const rail=section.querySelector('.cs-rail'),key='cs-rail-v1:'+section.dataset.feed;const saved=hydrate(section);
    if(saved&&saved.rows.length){if(Date.now()-saved.time<(section.dataset.feed.includes('trending-')?900000:1800000))return;}else rail.textContent='Loading stories…';
    try{const data=await window.csBoundedRead(section.dataset.feed,{headers:{Accept:'application/json'},cache:'no-store'},async res=>{if(!res.ok||res.redirected)throw Error();return res.json();});const rows=(data.results||[]).filter(valid);renderRail(rail,rows);try{localStorage.setItem(key,JSON.stringify({time:Date.now(),rows}));}catch(e){} }
    catch(e){if(saved&&saved.rows.length)return;rail.replaceChildren();const button=document.createElement('button');button.type='button';button.className='nav-cta';button.textContent='Could not load · Retry';button.onclick=()=>enqueue(section);rail.append(button);}}

  const sections=[...shelves.querySelectorAll('.cs-shelf')];
  const motion=matchMedia('(prefers-reduced-motion: reduce)'), hover=matchMedia('(hover: hover)');
  // One animation loop, only visible rails. Keep fractional progress separately
  // from browser-rounded scrollLeft, and don't fight a user's manual scrolling.
  let last=null;
  const visibleRails=new Set();
  const states=sections.map(section=>{
    const rail=section.querySelector('.cs-rail');
    const st={rail,direction:1,position:null,applied:null,until:0,pressed:false};
    const rest=()=>{st.until=performance.now()+1400;st.position=null;};
    rail.addEventListener('pointerdown',()=>{st.pressed=true;rest();},{passive:true});
    window.addEventListener('pointerup',()=>{if(st.pressed){st.pressed=false;rest();}},{passive:true});
    window.addEventListener('pointercancel',()=>{if(st.pressed){st.pressed=false;rest();}},{passive:true});
    rail.addEventListener('wheel',rest,{passive:true});
    rail.addEventListener('scroll',()=>{if(st.applied===null||Math.abs(rail.scrollLeft-st.applied)>1)rest();},{passive:true});
    return st;
  });
  if('IntersectionObserver' in window){
    const visibility=new IntersectionObserver(items=>{for(const item of items){if(item.isIntersecting)visibleRails.add(item.target);else visibleRails.delete(item.target);}});
    states.forEach(st=>visibility.observe(st.rail));
  }else states.forEach(st=>visibleRails.add(st.rail));
  function tick(t){
    const dt=last===null?0:Math.min((t-last)/1000,.05);last=t;
    if(!motion.matches&&document.documentElement.dataset.reduceMotion!=='1'&&!document.hidden&&!shelves.hidden){
      const writes=[];
      for(const st of states){
        const r=st.rail;
        if(!visibleRails.has(r)||st.pressed||t<st.until||(hover.matches&&r.matches(':hover'))||r.contains(document.activeElement)){st.position=null;continue;}
        const max=r.scrollWidth-r.clientWidth, current=r.scrollLeft;
        if(max<2){st.position=null;continue;}
        if(st.position===null||st.applied===null||Math.abs(st.applied-current)>1){st.position=current;st.applied=current;}
        if(st.position>=max-.5)st.direction=-1;
        if(st.position<=.5)st.direction=1;
        st.position=Math.max(0,Math.min(max,st.position+st.direction*28*dt));
        // Read geometry for all visible rails before writing to any rail.
        if(Math.abs(st.position-current)>=.5)writes.push(st);
      }
      for(const st of writes){st.rail.scrollLeft=st.position;st.applied=st.position;}
    }else{for(const st of states)st.position=null;}
    requestAnimationFrame(tick);
  }
  requestAnimationFrame(tick);
  if('IntersectionObserver' in window){const observer=new IntersectionObserver(items=>{for(const item of items)if(item.isIntersecting){observer.unobserve(item.target);hydrate(item.target);enqueue(item.target);}pump();},{rootMargin:'300px'});sections.forEach(s=>observer.observe(s));}else{sections.forEach(s=>{hydrate(s);enqueue(s);});}
  function refreshTrends(){if(document.hidden||shelves.hidden||document.activeElement===input)return;for(const section of sections){if(!section.dataset.feed.includes('trending-'))continue;const rail=section.querySelector('.cs-rail'),r=section.getBoundingClientRect();if(r.bottom<=0||r.top>=innerHeight||rail.contains(document.activeElement)||(hover.matches&&rail.matches(':hover')))continue;if(Date.now()-(lastLoad.get(section)||0)>=900000)enqueue(section);}}
  setInterval(refreshTrends,60000);document.addEventListener('visibilitychange',refreshTrends);
  input.addEventListener('blur',()=>setTimeout(pump,250));
  form.addEventListener('submit',async e=>{e.preventDefault();const q=input.value.trim();if(!q)return;searchController?.abort();searchController=new AbortController();const id=++searchSeq;const u=new URL(location.href);u.search='';u.searchParams.set('q',q);const status=document.createElement('p');status.className='lib-notice';status.setAttribute('role','status');status.textContent='Finding matching titles…';const cached=window.csCatalog.filter(r=>r.title.toLowerCase().includes(q.toLowerCase())).slice(0,20);results.replaceChildren(status);if(cached.length){const grid=document.createElement('div');grid.className='lib-grid';grid.append(...cached.map(card));results.append(grid);status.textContent='Showing saved matches · checking live results…';}shelves.hidden=true;results.dataset.query=q;stage.querySelector('h1').textContent=`Discover “${q}”`;const hit=window.csCatalog.find(r=>r.title.toLowerCase()===q.toLowerCase()&&r.backdrop);if(hit)backdrop(hit.backdrop);else {artSeq++;art.replaceChildren();}try{if(id!==searchSeq)return;const html=await window.csBoundedRead(u,{signal:searchController.signal,headers:{Accept:'text/html'}},async res=>{if(!res.ok||res.redirected)throw Error();return res.text();},15000);const doc=new DOMParser().parseFromString(html,'text/html');if(id!==searchSeq)return;const next=doc.querySelector('#search-results');if(!next)throw Error();if(next.querySelector('[role=alert]')&&cached.length){status.textContent='Showing saved matches · live search temporarily unavailable. Press Search to retry.';return;}results.replaceChildren(...next.childNodes);const image=doc.querySelector('#discovery-art img');if(image)backdrop(image.getAttribute('src'));else {artSeq++;art.replaceChildren();}history.pushState(null,'',u);}catch(err){if(id!==searchSeq||err.name==='AbortError')return;status.textContent=cached.length?'Showing saved matches · live search unavailable. Press Search to retry.':'Connection interrupted. Press Search to retry.';}});
  window.addEventListener('popstate',()=>location.reload());
})();
