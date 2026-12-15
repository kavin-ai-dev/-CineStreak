(() => {
  const home=document.querySelector('.cs-home[data-home-art]');
  if(home){fetch(home.dataset.homeArt,{headers:{Accept:'application/json'}}).then(r=>{if(!r.ok)throw Error();return r.json();}).then(data=>{const items=(data.results||[]).filter(r=>r.poster).slice(0,8);if(!items.length)return;const box=home.querySelector('.cs-home-collage');for(const r of items){const img=document.createElement('img');img.alt='';img.referrerPolicy='no-referrer';img.decoding='async';img.src=r.poster;box.append(img);}home.classList.add('has-collage');}).catch(()=>{});}
  const profile=document.querySelector('[data-profile-art]');if(profile){fetch(profile.dataset.profileArt,{headers:{Accept:'application/json'}}).then(r=>{if(!r.ok||r.redirected)throw Error();return r.json();}).then(data=>{if(!data.backdrop)return;const img=new Image();img.alt='';img.referrerPolicy='no-referrer';img.onload=()=>profile.querySelector('.cs-scene').replaceChildren(img);img.src=data.backdrop;}).catch(()=>{});}
})();
