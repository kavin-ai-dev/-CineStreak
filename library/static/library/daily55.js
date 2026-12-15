(() => {
  const host=document.querySelector('#daily55-edition'); if(!host)return;
  const interval=15*60*1000; let active=false,lastAttempt=0,loaded=false,lastHTML='';
  function visible(){const r=host.getBoundingClientRect();return !document.hidden&&!host.closest('[hidden]')&&r.bottom>0&&r.top<innerHeight;}
  async function load(){if(active)return;active=true;lastAttempt=Date.now();try{
    const res=await (window.csRead || fetch)(host.dataset.url,{headers:{Accept:'text/html'},cache:'no-store'});
    if(!res.ok||res.redirected)throw Error();
    const html=await res.text();
    if(loaded&&html.includes('Daily picks are not available'))return;
    if(html!==lastHTML){const doc=new DOMParser().parseFromString(html,'text/html');host.replaceChildren(...doc.body.childNodes);lastHTML=html;}
    loaded=true;
  }catch(e){if(loaded)return;const p=document.createElement('p');p.textContent='Daily edition temporarily unavailable. ';const b=document.createElement('button');b.type='button';b.className='nav-cta';b.dataset.dailyRetry='';b.textContent='Retry';p.append(b);host.replaceChildren(p);}finally{active=false;}}
  function refresh(){if(visible()&&!host.contains(document.activeElement)&&Date.now()-lastAttempt>=interval)load();}
  host.addEventListener('click',e=>{if(e.target.closest('[data-daily-retry]'))load();});
  if('IntersectionObserver' in window){const io=new IntersectionObserver(entries=>{if(entries.some(e=>e.isIntersecting)&&Date.now()-lastAttempt>=interval)load();},{rootMargin:'50px'});io.observe(host);}else load();
  setInterval(refresh,60000);document.addEventListener('visibilitychange',refresh);
})();
