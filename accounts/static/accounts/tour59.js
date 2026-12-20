(() => {
  const dialog=document.querySelector('#cs59-tour');if(!dialog||typeof dialog.showModal!=='function')return;
  const steps=[
    ['Welcome to your cinema universe.','Find stories, keep track of what you watch and connect with people who love cinema.'],
    ['Discover your next story.','Explore trending films, daily picks, new releases and upcoming series. Search any title to see its details and related recommendations.'],
    ['Build your cinema journey.','Save titles to your watchlist, mark movies completed, and log episodes as you watch. Your viewing activity builds your streak.'],
    ['Make your profile yours.','Add a profile picture in My space, favourite up to four titles, and pin a cinema experience to your showcase.'],
    ['Meet your cinema circle.','Use People to find discoverable members and send connection requests. Choose what you share in privacy settings.'],
    ['Join the conversation.','Write reviews, share spoiler-aware posts with friends, and explore community charts. You can replay this guide from Settings anytime.']
  ];
  const form=dialog.querySelector('[data-tour-form]'), next=dialog.querySelector('[data-tour-next]'), back=dialog.querySelector('[data-tour-back]'), skip=dialog.querySelector('[data-tour-skip]'), status=dialog.querySelector('[data-tour-status]');
  let index=0,busy=false,completed=dialog.dataset.auto==='0';
  function render(){const step=steps[index];dialog.querySelector('#cs59-tour-title').textContent=step[0];dialog.querySelector('[data-tour-description]').textContent=step[1];dialog.querySelector('[data-tour-count]').textContent=`${index+1} / ${steps.length}`;dialog.querySelector('[data-tour-symbol]').textContent=String(index+1).padStart(2,'0');const bar=dialog.querySelector('.cs59-tour-progress');bar.setAttribute('aria-valuenow',String(index+1));bar.firstElementChild.style.width=`${100*(index+1)/steps.length}%`;back.disabled=busy||index===0;next.disabled=skip.disabled=busy;next.textContent=index===steps.length-1?'Start exploring':'Next';}
  function open(){if(dialog.open)return;index=0;status.textContent='';render();dialog.showModal();}
  async function finish(){if(busy)return;if(completed){dialog.close();return;}busy=true;render();status.textContent='Saving your preference…';try{const r=await fetch(form.action,{method:'POST',body:new FormData(form),credentials:'same-origin',headers:{Accept:'application/json'}});if(!r.ok||r.redirected||!(await r.json()).ok)throw new Error();completed=true;dialog.close();}catch(e){status.textContent='Could not save your preference. Try again, or close with Escape and continue.';}finally{busy=false;render();}}
  next.addEventListener('click',()=>{if(index===steps.length-1)finish();else{index++;render();}});back.addEventListener('click',()=>{if(index>0){index--;render();}});skip.addEventListener('click',finish);
  dialog.addEventListener('cancel',e=>{if(busy)e.preventDefault();});form.addEventListener('submit',e=>e.preventDefault());
  document.querySelectorAll('[data-tour-replay]').forEach(b=>b.addEventListener('click',()=>{const menu=b.closest('details');if(menu)menu.open=false;open();}));
  if(!completed)open();
})();
