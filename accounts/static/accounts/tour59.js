(() => {
  const dialog=document.querySelector('#cs59-tour');if(!dialog||typeof dialog.showModal!=='function')return;
  const steps=[
    ['Welcome to CineStreak.','Home shows your real streak and recent saved titles. Use the five main tabs to move around.','Home'],
    ['Find your next movie.','Open Discover, search a movie or series, and open its details. Add a title to your watchlist to save it for later.','Discover'],
    ['Log one activity each day.','Mark a movie completed or a series episode watched. One or more logs count as one day (India time). Logging in alone does not count; missing a full day breaks the streak.','Watchlist'],
    ['Manage your cinema journey.','Watchlist includes planned, watching and completed titles. Profile shows your calendar, longest streak and achievements.','Profile'],
    ['Connect with friends.','Open Social to find people. Use your circle, messages and notifications to keep in touch.','Social'],
    ['Keep your account safe.','Open Settings → Recovery codes and save them privately in a password manager. If you lose your password and all codes, recovery may be impossible. Replay this guide from Settings or Home.','Settings']
  ];
  const form=dialog.querySelector('[data-tour-form]'), next=dialog.querySelector('[data-tour-next]'), back=dialog.querySelector('[data-tour-back]'), skip=dialog.querySelector('[data-tour-skip]'), status=dialog.querySelector('[data-tour-status]');
  let index=0,busy=false,completed=dialog.dataset.auto==='0';
  function render(){const step=steps[index];dialog.querySelector('#cs59-tour-title').textContent=step[0];dialog.querySelector('[data-tour-description]').textContent=step[1];dialog.querySelector('[data-tour-nav]').textContent='Find it in: '+step[2];dialog.querySelector('[data-tour-count]').textContent=`${index+1} / ${steps.length}`;dialog.querySelector('[data-tour-symbol]').textContent=String(index+1).padStart(2,'0');const bar=dialog.querySelector('.cs59-tour-progress');bar.setAttribute('aria-valuenow',String(index+1));bar.firstElementChild.style.width=`${100*(index+1)/steps.length}%`;back.disabled=busy||index===0;next.disabled=skip.disabled=busy;next.textContent=index===steps.length-1?'Start exploring':'Next';}
  function open(){if(dialog.open)return;index=0;status.textContent='';render();dialog.showModal();}
  async function finish(){if(busy)return;if(completed){dialog.close();return;}busy=true;render();status.textContent='Saving your preference…';try{const r=await fetch(form.action,{method:'POST',body:new FormData(form),credentials:'same-origin',headers:{Accept:'application/json'}});if(!r.ok||r.redirected||!(await r.json()).ok)throw new Error();completed=true;dialog.close();}catch(e){status.textContent='Could not save your preference. Try again, or close with Escape and continue.';}finally{busy=false;render();}}
  next.addEventListener('click',()=>{if(index===steps.length-1)finish();else{index++;render();}});back.addEventListener('click',()=>{if(index>0){index--;render();}});skip.addEventListener('click',finish);
  dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();});form.addEventListener('submit',e=>e.preventDefault());
  document.querySelectorAll('[data-tour-replay]').forEach(b=>b.addEventListener('click',()=>{const menu=b.closest('details');if(menu)menu.open=false;open();}));
  if(!completed&&!document.querySelector('[data-private-codes998]'))open();
})();
