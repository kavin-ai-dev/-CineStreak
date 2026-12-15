(() => {
  const root=document.documentElement, media=matchMedia('(prefers-color-scheme: dark)');
  let theme='dark', motion=false;
  try { const v=localStorage.getItem('cs-theme'); if(['dark','light','system'].includes(v))theme=v; motion=localStorage.getItem('cs-reduce-motion')==='1'; } catch(e){}
  function apply(){root.dataset.theme=theme==='system'?(media.matches?'dark':'light'):theme;root.dataset.themeChoice=theme;root.dataset.reduceMotion=motion?'1':'0';const meta=document.querySelector('meta[name=theme-color]');if(meta)meta.content=root.dataset.theme==='light'?'#f5f4f1':'#101015';}
  window.csAppearance={get theme(){return theme;},get motion(){return motion;},set(t,m){if(['dark','light','system'].includes(t))theme=t;motion=Boolean(m);apply();try{localStorage.setItem('cs-theme',theme);localStorage.setItem('cs-reduce-motion',motion?'1':'0');return true;}catch(e){return false;}}};
  apply();media.addEventListener?.('change',apply);document.addEventListener('DOMContentLoaded',apply,{once:true});
})();
