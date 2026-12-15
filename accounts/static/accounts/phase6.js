(() => {
  const pref=window.csAppearance;
  if(pref){const radios=[...document.querySelectorAll('input[name=cs-theme]')],motion=document.querySelector('#cs-reduce-motion'),status=document.querySelector('#cs-pref-status');
    const update=()=>{const saved=pref.set(radios.find(r=>r.checked)?.value||pref.theme,motion?.checked??pref.motion);if(status)status.textContent=saved?'Preferences saved on this browser.':'Applied for this page; browser storage is unavailable.';};
    radios.forEach(r=>{r.checked=r.value===pref.theme;r.addEventListener('change',update);});if(motion){motion.checked=pref.motion;motion.addEventListener('change',update);}}
  const saveData=()=>Boolean(navigator.connection?.saveData);
  const allowed=url=>/^https:\/\/image\.tmdb\.org\/t\/p\/(?:w\d+|h\d+|original)\/[A-Za-z0-9_-]+\.(?:jpg|jpeg|png|webp)$/i.test(url||'');
  const resize=(url,size)=>url.replace(/\/t\/p\/(?:w\d+|h\d+|original)\//,`/t/p/${size}/`);
  const auth=document.querySelector('[data-auth-art]');
  if(auth&&!saveData()){
    const collage=auth.querySelector('.auth-collage');
    const render=rows=>{const urls=[...new Set(rows.map(x=>x.poster).filter(allowed))].slice(0,8);if(!urls.length)return;collage.replaceChildren(...urls.map(url=>{const i=new Image();i.alt='';i.decoding='async';i.referrerPolicy='no-referrer';i.src=resize(url,innerWidth>=1000?'w500':'w342');i.addEventListener('load',()=>i.classList.add('ready'),{once:true});return i;}));};
    let cached=null;try{const obj=JSON.parse(localStorage.getItem('cs-auth-art-v1')||'null');if(obj&&Date.now()-obj.time<86400000&&Array.isArray(obj.rows)){cached=obj;render(obj.rows);}}catch(e){}
    if(!cached||Date.now()-cached.time>3600000){fetch(auth.dataset.authArt,{headers:{Accept:'application/json'}}).then(r=>{if(!r.ok||r.redirected)throw Error();return r.json();}).then(data=>{const rows=(data.results||[]).filter(x=>allowed(x.poster));if(!rows.length)return;render(rows);try{localStorage.setItem('cs-auth-art-v1',JSON.stringify({time:Date.now(),rows:rows.map(x=>({poster:x.poster}))}));}catch(e){}}).catch(()=>{});}
  }
  // Small, optional palette sample; never modify the main image's CORS mode.
  // Browser CORS policy or unavailable images simply leave the default accent in place.
  const palettes=new Map();const inFlight=new Map();
  function sample(url){if(palettes.has(url))return Promise.resolve(palettes.get(url));if(inFlight.has(url))return inFlight.get(url);
    const p=new Promise(resolve=>{const img=new Image();img.crossOrigin='anonymous';img.referrerPolicy='no-referrer';img.onload=()=>{try{const c=document.createElement('canvas');c.width=c.height=24;const ctx=c.getContext('2d',{willReadFrequently:true});ctx.drawImage(img,0,0,24,24);const d=ctx.getImageData(0,0,24,24).data;const bins=new Map();for(let i=0;i<d.length;i+=4){const r=d[i],g=d[i+1],b=d[i+2],mx=Math.max(r,g,b),mn=Math.min(r,g,b);if(mx<55||mn>225||mx-mn<20||d[i+3]<200)continue;const k=[r,g,b].map(x=>x>>5).join(':');const v=bins.get(k)||[0,0,0,0];v[0]++;v[1]+=r;v[2]+=g;v[3]+=b;bins.set(k,v);}const best=[...bins.values()].sort((a,b)=>b[0]-a[0])[0];if(!best)return resolve(null);const color=best.slice(1).map(x=>Math.round(0.48*x/best[0]+0.52*255));resolve(`rgb(${color.join(',')})`);}catch(e){resolve(null);}};img.onerror=()=>resolve(null);img.src=url;});inFlight.set(url,p);p.then(c=>{inFlight.delete(url);if(palettes.size>=32)palettes.delete(palettes.keys().next().value);palettes.set(url,c);});return p;}
  function artwork(){if(saveData())return;for(const hero of document.querySelectorAll('.cinematic-detail,.cs-stage')){const img=hero.querySelector('.cinematic-art img,.cs-scene img');const src=img?.getAttribute('src');if(!allowed(src)){hero.style.removeProperty('--cs-art-accent');continue;}const thumb=resize(src,'w300');if(hero.dataset.paletteSrc===thumb)continue;hero.dataset.paletteSrc=thumb;hero.style.removeProperty('--cs-art-accent');const task=()=>sample(thumb).then(color=>{if(color&&hero.isConnected&&hero.dataset.paletteSrc===thumb)hero.style.setProperty('--cs-art-accent',color);});if('requestIdleCallback'in window)requestIdleCallback(task,{timeout:2500});else setTimeout(task,500);}}
  artwork();for(const target of document.querySelectorAll('#title-content,#discovery-art,.cs-profile .cs-scene'))new MutationObserver(artwork).observe(target,{childList:true,subtree:true,attributes:true,attributeFilter:['src']});
})();

(() => {
  const menus = [...document.querySelectorAll('.cs-settings-menu')];
  if (!menus.length) return;
  document.addEventListener('click', event => {
    for (const menu of menus) if (menu.open && !menu.contains(event.target)) menu.open = false;
  });
  document.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    for (const menu of menus) if (menu.open) {
      menu.open = false;
      menu.querySelector('summary')?.focus();
    }
  });
})();
