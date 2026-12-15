(() => {
  const reduced=matchMedia('(prefers-reduced-motion: reduce)');
  const save=()=>Boolean(navigator.connection?.saveData);
  function enhance(){
    for(const hero of document.querySelectorAll('.cinematic-detail,.cs-stage')){
      const art=hero.querySelector('.cinematic-art,.cs-scene'),img=art?.querySelector('img');if(!img||img.dataset.csEnhanced)return;
      img.dataset.csEnhanced='1';
      // Prefer already loaded responsive art. Upgrade only on large desktop displays, after initial paint.
      const current=img.getAttribute('src');
      if(current&&innerWidth>=1500&&innerWidth*devicePixelRatio>=1900&&!save()&&/^https:\/\/image\.tmdb\.org\/t\/p\/(w780|w1280|h632)\/[A-Za-z0-9_-]+\.(jpg|jpeg|png|webp)$/.test(current)){
        const high=current.replace(/\/t\/p\/(w780|w1280|h632)\//,'/t/p/original/');
        const upgrade=()=>{if(!img.isConnected)return;const candidate=new Image();candidate.referrerPolicy='no-referrer';candidate.onload=()=>{if(img.isConnected){img.removeAttribute('srcset');img.src=high;}};candidate.src=high;};
        if('requestIdleCallback' in window)requestIdleCallback(upgrade,{timeout:2500});else setTimeout(upgrade,800);
      }
      if(reduced.matches||save()||document.documentElement.dataset.reduceMotion==='1')continue;
      img.classList.add('cs-art-motion');
      if(!hero.querySelector('.cs-motion-toggle')){const button=document.createElement('button');button.type='button';button.className='cs-motion-toggle';button.textContent='Pause motion';button.setAttribute('aria-pressed','false');button.onclick=()=>{const stopped=button.getAttribute('aria-pressed')==='true';const live=art.querySelector('img');if(live)live.style.animationPlayState=stopped?'running':'paused';button.setAttribute('aria-pressed',String(!stopped));button.textContent=stopped?'Pause motion':'Resume motion';};hero.append(button);}
    }
  }
  window.csEnhanceArtwork=enhance;enhance();
  const stage=document.querySelector('#discovery-art');if(stage)new MutationObserver(enhance).observe(stage,{childList:true});
})();