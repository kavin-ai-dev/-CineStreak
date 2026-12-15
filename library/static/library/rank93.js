(() => {
  const root=document.querySelector('#rank-finder'); if(!root)return;
  const get=id=>root.querySelector('#'+id), q=get('rank-query'), genre=get('rank-genre'), lang=get('rank-language'), size=get('rank-size'), catalogKind=get('catalogue-kind');
  const chart={list:get('rank-results'),status:get('rank-status'),more:get('rank-more'),page:1,generation:0};
  const catalog={list:get('catalogue-results'),status:get('catalogue-status'),more:get('catalogue-more'),page:0,generation:0};
  const section=get('catalogue-section'), retry=get('catalogue-retry');
  let chartTimer, catalogTimer, running=false, pending=null;
  const memo=new Map();
  function element(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
  function row(item, isChart, indexed){
    const a=element('a','cs54-chart-row cs93-row');a.href=item.url;
    const rank=element('span',item.rank?'cs54-rank':'cs931-unranked',item.rank?'#'+item.rank:'—');
    const poster=element('div','lib-poster');
    if(item.poster){const img=element('img');img.src=item.poster;img.alt='';img.loading='lazy';img.referrerPolicy='no-referrer';poster.append(img);}else poster.append(element('span','','▰'));
    const info=element('span');info.append(element('strong','',item.title),element('small','',[item.year,item.kind==='tv'?'Series':'Film',item.votes+' votes'].filter(Boolean).join(' · ')));
    if(!isChart)info.append(element('small','',item.rank?'TMDB snapshot rank · '+(item.assembled||'').slice(0,10):indexed?'Not ranked in saved chart':'Chart not indexed yet'));
    const score=element('span','cs54-score',typeof item.rating==='number'?'★ '+item.rating.toFixed(1)+'/10':'Unrated');score.append(element('small','',isChart?'TMDB snapshot':'TMDB rating'));
    a.append(rank,poster,info,score);return a;
  }
  function url(base,page,isChart){const u=new URL(base,location.href);u.searchParams.set('kind',isChart?root.dataset.kind:catalogKind.value);u.searchParams.set('q',q.value.trim());u.searchParams.set('page',page);if(isChart){u.searchParams.set('genre',genre.value);u.searchParams.set('language',lang.value);u.searchParams.set('size',size.value);}return u;}
  async function chartLoad(page,id){
    try{const res=await fetch(url(root.dataset.chartUrl,page,true),{headers:{Accept:'application/json'},signal:chart.controller.signal});if(!res.ok||res.redirected)throw Error();const data=await res.json();if(id!==chart.generation)return;
      if(page===1)chart.list.replaceChildren();for(const item of data.rows)chart.list.append(row(item,true,true));chart.page=page;chart.status.textContent=data.total?`${data.total} chart matches · ${chart.list.children.length} shown`:'No match in this chart size or filters.';chart.more.hidden=!data.more;
    }catch(e){if(id===chart.generation&&e.name!=='AbortError'){chart.status.textContent='Chart lookup unavailable. Change a filter or search again.';chart.more.hidden=true;}}
  }
  function updateChart(){clearTimeout(chartTimer);chart.controller?.abort();chart.controller=new AbortController();const id=++chart.generation;chart.more.hidden=true;chart.list.replaceChildren();chart.status.textContent='Checking saved chart…';chartTimer=setTimeout(()=>chartLoad(1,id),70);}
  function loadCatalogue(page,id){
    const work=async()=>{
      if(id!==catalog.generation)return;
      const key=url(root.dataset.catalogueUrl,page,false).href;
      try{
        let data;const saved=memo.get(key);
        if(saved&&Date.now()-saved.time<120000)data=saved.data;else{const res=await fetch(key,{headers:{Accept:'application/json'}});if(!res.ok||res.redirected)throw Error();data=await res.json();if(memo.size>=40)memo.delete(memo.keys().next().value);memo.set(key,{data,time:Date.now()});}
        if(id!==catalog.generation)return;
        if(page===1)catalog.list.replaceChildren();
        const existing=new Set([...catalog.list.children].map(e=>e.dataset.id));
        for(const item of data.rows){const identity=item.kind+':'+item.tmdb_id;if(existing.has(identity))continue;const el=row(item,false,item.indexed);el.dataset.id=identity;catalog.list.append(el);existing.add(identity);}
        catalog.page=page;catalog.more.hidden=!data.more;retry.hidden=true;
        catalog.status.textContent=catalog.list.children.length?`${catalog.list.children.length} catalogue matches shown · ${data.indexed_count||0} indexed chart titles`:'No catalogue matches returned. Try another title or change the search type.';
      }catch(e){if(id===catalog.generation){catalog.status.textContent='Catalogue temporarily unavailable. Saved chart search still works.';retry.hidden=false;catalog.more.hidden=true;}}
    };
    // At most one upstream catalogue request in flight per browser page; keep only latest queued search.
    const run=job=>{running=true;job().finally(()=>{running=false;const next=pending;pending=null;if(next)run(next);});};
    if(running)pending=work;else run(work);
  }
  function updateCatalogue(){clearTimeout(catalogTimer);pending=null;const id=++catalog.generation;catalog.page=0;catalog.list.replaceChildren();catalog.more.hidden=true;retry.hidden=true;section.hidden=!q.value.trim();if(section.hidden)return;catalog.status.textContent='Searching all catalogue titles…';catalogTimer=setTimeout(()=>loadCatalogue(1,id),q.value.trim().length===1?350:220);}
  q.addEventListener('input',()=>{updateChart();updateCatalogue();});catalogKind.addEventListener('change',updateCatalogue);[genre,lang,size].forEach(el=>el.addEventListener('change',updateChart));
  chart.more.addEventListener('click',()=>{chart.more.hidden=true;chart.controller=new AbortController();chartLoad(chart.page+1,chart.generation);});
  catalog.more.addEventListener('click',()=>{catalog.more.hidden=true;loadCatalogue(catalog.page+1,catalog.generation);});
  retry.addEventListener('click',()=>{retry.hidden=true;loadCatalogue(catalog.page+1,catalog.generation);});
  if(q.value.trim())updateCatalogue();
})();
