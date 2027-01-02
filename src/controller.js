(() => {
  'use strict';
  const $=id=>document.getElementById(id), I=window.icon;
  const replay=window.CRUMB_RECORDING, draw=window.createWorld($('island'));
  const sound=window.createSound();
  const effort=replay[0].reasoning_effort===undefined?'CLI default (unrecorded)':replay[0].reasoning_effort||'CLI default';
  const offset=replay[0].done;
  const model=t=>replay[0].lineup==="server"?escape(t):replay[0].lineup.startsWith('codex')?'Codex · '+escape(t)+' · Reasoning '+escape(effort):t==='fixture'?'Demo':t==='gpt-6-luna'?'GPT-6 Luna':t==='hf.co/unsloth/Qwen3-32B-GGUF:UD-IQ2_M'?'Qwen3 · 32B':t==='smollm:135m'?'SmolLM · 135M':t==='qwen3:8b'?'Qwen3 · 8B':t==='qwen3:0.6b'?'Qwen3 · 0.6B':t==='qwen3:4b'?'Qwen3 · 4B':t==='qwen3:14b'?'Qwen3 · 14B':'SmolLM2 · 360M';
  const move={station:'Station',rail:'Railway',airport:'Airport',road:'Road',stable:'Stable',garage:'Garage',crossing:'River bridge',befriend:'Befriend',forgive:'Forgive',
    voyage:'Set sail',invent:'Invent',hunt:'Hunt',temple:'Temple',festival:'Festival',revolt:'Revolt',serve:'Sentence',escape:'Escape',wall:'Wall',catapult:'Catapult',tower:'Siege tower',rebuild:'Rebuild',ask:'Ask',wait:'Wait',raid:'Raid',farm:'Farm',give:'Give',steal:'Steal',build:'Well',
    house:'House',townhouse:'Townhouse',clinic:'Clinic',school:'School',workshop:'Workshop',bakery:'Bakery',
    attack:'Attack',guard:'Guard',rest:'Recover',chop:'Chop wood',post:'Guard post',cabin:'Cabin',
    trade:'Trade',offer:'Offer wood',claim:'Claim land',granary:'Granary',tame:'Herd cattle',research:'Research',
    truce:'Truce',alliance:'Alliance',bridge:'Bridge',migrate:'Migrate',settle:'Settle'};
  const symbol={station:'house',rail:'hammer',airport:'house',road:'hammer',stable:'house',garage:'house',crossing:'hammer',befriend:'heart',forgive:'heart',
    voyage:'flag',invent:'flask',hunt:'sword',temple:'house',festival:'heart',revolt:'flag',serve:'shield',escape:'people',wall:'shield',catapult:'hammer',tower:'hammer',rebuild:'house',ask:'heart',wait:'bread',raid:'theft',farm:'bread',give:'heart',steal:'theft',build:'hammer',
    house:'house',townhouse:'house',clinic:'heart',school:'scroll',workshop:'hammer',bakery:'bread',
    attack:'sword',guard:'shield',rest:'heart',chop:'wood',post:'shield',cabin:'house',trade:'crate',offer:'wood',
    claim:'flag',granary:'crate',tame:'bread',research:'flask',truce:'scroll',alliance:'scroll',bridge:'hammer',migrate:'people',settle:'house'};
  const colors=['Red','Blue','Gold'],paint=['#ed6150','#4284f4','#f4ac22'];
  const jobs={farm:'Farmer',build:'Builder',chop:'Forester',attack:'Fighter'};
  const team=a=>a.team??(a.id-1)%2;
  const skills=a=>Object.entries(a.skills||{}).filter(([,n])=>n>=3).map(([v])=>jobs[v]);
  const weather=n=>[['Spring','Summer','Autumn','Winter'],['Drought','Heat wave','Flood','Frost']][+(n%10>=4)][Math.floor((n-1)/10)%4];
  const weatherIcon=n=>n%10>=4?weather(n)==='Flood'?'rain':'dry':'sun';
  const escape=value=>String(value).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
  const {unit,monthly,date,season}=window.islandClock;
  const annual=unit!=='day';
  if(monthly)$('chapters').querySelector('[value="all"]').textContent='All months';
  // One playhead in fractional turns drives motion, effects, and the camera.
  const turnMs=12000;
  let w,position=0,playing=false,stopAt=0,lastTime=null,selected=0,idle,trip,labels=true;
  const day=()=>trip?w.day:(w.done||1);
  function open(title,body){
    playing=false;controls();
    $('sheet').innerHTML='<h2>'+title+'<button id="close" class="close" aria-label="Close">×</button></h2>'+body;
    $('close').onclick=()=>$('modal').close();
    if(!$('modal').open)$('modal').showModal();
    $('modal').scrollTop=0;
  }
  $('modal').onclick=e=>{if(e.target===$('modal'))$('modal').close();};
  $('modal').onclose=()=>selected=0;
  function setStatus(s){
    $('caption').hidden=!s;
    $('caption').textContent=s;
  }
  function controls(){
    $('step').disabled=!w||playing;
    $('step').innerHTML=w?.over?I('reset')+'Restart':I('play')+'Next '+unit;
    $('auto').disabled=!w||replay.length<2;
    $('auto').classList.toggle('on',playing);
    $('auto').innerHTML=playing?I('pause')+'Pause':I('play')+(w?.over?'Replay':'Play');
    for(const k of ['restart','save','ledger','info','seek'])$(k).disabled=!w;
  }
  function climate(){
    const n=day(),dry=n%10>=4;
    $('day').textContent=date(n);
    $('duration').textContent=monthly?' / '+date(offset+replay.length-1,true):' of '+(replay.length-1);
    $('weather').innerHTML=w.camps?I(weatherIcon(n))+weather(n):I(dry?'dry':'sun')+(dry?'Drought':'Fertile');
    $('days').classList.toggle('long',n>90);
    $('days').innerHTML=Array.from({length:10},(_,i)=>{
      const d=10*Math.floor((n-1)/10)+i+1,drought=d%10>=4;
      if(d>=offset+replay.length)return '';
      return '<div class="tick '+(drought?'dry ':'')+(d===n?'now':d<n?'past':'')+'">'+I(w.camps?weatherIcon(d):drought?'dry':'sun')+d+'</div>';
    }).join('');
  }
  function settlement(index){
    const camp=w.camps[index], people=w.agents.filter(a=>a.alive&&team(a)===index);
    const army=camp.army;
    const chief=camp.chief?w.agents[camp.chief-1].name:'Vacant';
    const land=Object.keys(w.land).filter(k=>w.land[k]===index);
    const treaties=Object.entries(w.treaties).map(([k,t])=>k.split('-').map(i=>colors[i]).join(' + ')+' · '+t.kind+' through '+date(t.until));
    const offers=Object.entries(w.proposals).map(([k,t])=>colors[t.from]+' proposed '+t.kind+' to '+colors[k.split('-').find(i=>+i!==t.from)]);
    const bridges=w.bridges.map(pair=>pair.map(i=>colors[i]).join(' + ')+' bridge');
    const deals=[...w.camps.flatMap((c,i)=>c.offer?[colors[i]+' offers 2 wood for 2 meals through '+date(c.offer.until)]:[]),...treaties,...offers,...bridges];
    const buildings=camp.buildings||[];
    const types=[...new Set(buildings)];
    const services=types.filter(k=>k!=='house'&&k!=='townhouse').length;
    const stage=buildings.length>=12&&services>=3?'city':buildings.length>=5?'town':'village';
    const beds=buildings.reduce((n,k)=>n+(k==='house'?3:k==='townhouse'?6:0),0);
    const district=camp.buildings?'<h3>Construction</h3><p>'+buildings.length+'/20 lots · '+beds+' beds<br>'+
      (types.map(k=>move[k]+' × '+buildings.filter(v=>v===k).length).join(' · ')||'Chop wood to build the first house.')+'</p>':'';
    open(colors[index]+' '+(camp.buildings?stage:'settlement'),
      '<p>'+people.length+' residents · Chief '+escape(chief)+' · '+(move[camp.priority]||'No priority')+'</p>'+
      (army?'<h3>Army</h3><p>'+army.wins+' wins in '+army.battles+' battles. Last deployed '+army.size+' soldiers in '+army.formation+' in year '+army.year+'.</p>':'')+
      (camp.era!=null?'<h3>History</h3><p>'+['Founding','Bronze','Iron','Industrial','Aviation'][camp.era]+' age · '+camp.knowledge+' knowledge<br>'+camp.regime+' · House '+escape(camp.dynasty||chief)+' · Unrest '+camp.unrest+'/6<br>Faith · '+(camp.faith||'None')+' · Wolves '+camp.wolves+'<br>Wall '+camp.wall+'/3'+(camp.tower?' · Siege tower':'')+(camp.catapult?' · Catapult':'')+(camp.occupation?' · Occupied by '+colors[camp.occupation.owner]:'')+'<br>Overseas · '+(camp.colony?'Colony':camp.explored?'Island charted':'Uncharted')+' · Ruins '+camp.ruins.length+'</p>':'')+
      district+'<h3>Supplies</h3><p>'+camp.wood+' wood · '+camp.trees.filter(d=>d<=w.day).length+' mature trees · '+camp.herd+' cattle · '+camp.grain+' stored meals</p>'+
      '<p>'+camp.cabins+' cabins · '+(camp.post?'Guard post':'No guard post')+' · '+(camp.granary?'Granary':'No granary')+'</p>'+
      '<h3>Territory and research</h3><p>Land owned · '+(land.join(', ')||'None')+'<br>Research · '+(camp.tech.join(', ')||'None')+'</p>'+
      '<h3>Market and diplomacy</h3><p>'+(deals.join('<br>')||'No agreements or open offers.')+'</p>'+
      (camp.roads!=null?'<h3>Transport</h3><p>Roads '+camp.roads+'/3 · '+(camp.garage?'Cars':camp.stable?'Horses':'On foot')+
        (camp.crossing?' · River bridge':'')+(camp.station?' · Station':'')+(camp.rail?' · Railway':'')+(camp.airport?' · Airport':'')+
        '<br>Arrivals · '+(camp.train||0)+' trains · '+(camp.flight||0)+' flights</p>':'')+
      '<h3>Residents</h3><p>'+people.map(a=>escape(a.name)+' · '+(skills(a).join(', ')||(a.age<w.adult_age?'Child':'Villager'))+' · '+a.hp+'/4 HP').join('<br>')+'</p>');
  }
  const story=window.createStory(replay,i=>{
    center();seek(i+.08);play(replay.length-1);
  });
  window.createArchive({$,open,replay,story,escape,team,paint,colors,year:()=>Math.max(1,day()-offset)});
  function toggleStory(){
    if(story.enabled)story.director(false);
    else {center();story.director(true);}
  }
  $('director').onclick=toggleStory;
  $('highlight').onclick=()=>story.next(position);
  function sync(){
    controls();climate();
    const camera=$('camera'), prior=camera.value;
    camera.replaceChildren(new Option('Free camera','0'),...w.agents.filter(a=>a.alive).map(a=>new Option('Follow '+a.name,a.id)));
    camera.value=prior;
    if(camera.selectedIndex<0)camera.selectedIndex=0;
    const alive=w.agents.filter(a=>a.alive).length;
    $('mode').textContent=w.lineup==='demo'?'DEMO · No AI':model(w.agents[0].model)+(w.lineup.endsWith('-large')?' · Large village':' · Replay');
    $('mode').classList.toggle('replay',!!replay);
    $('restart').querySelector('span').textContent=replay?'Restart':'New run';
    $('alive').textContent=alive+' alive · Gen '+Math.max(...w.agents.map(a=>a.generation));
    const pops=[offset?replay[0].agents.filter(a=>a.alive).length:w.initial,...w.log.map(d=>d.population)], high=Math.max(4,...pops);
    $('trend').innerHTML='<polyline stroke="#247b65" stroke-width="2" fill="none" points="'+pops.map((n,i)=>(i*300/Math.max(1,replay.length-1))+','+(28-26*n/high)).join(' ')+'"/>';
    $('trend').setAttribute('aria-label','Population '+alive+' peak '+Math.max(...pops));
    $('camps').hidden=!w.camps;
    if(w.camps){
      $('camps').innerHTML=w.camps.map((camp,i)=>{
        const residents=w.agents.filter(a=>a.alive&&team(a)===i).length;
        const title=colors[i]+' · '+residents+' residents · '+camp.wood+' wood · '+camp.grain+' stored meals';
        return '<button data-camp="'+i+'" title="'+title+'">'+I('flag',paint[i])+colors[i]+' '+residents+'</button>';
      }).join('');
      for(const button of $('camps').children)button.onclick=()=>settlement(+button.dataset.camp);
    }
    const cast=w.agents.filter(a=>a.alive||w.done-a.died<=3).sort((a,b)=>b.alive-a.alive);
    $('cast').innerHTML=cast.map(a=>{
      const state=a.alive?(a.missed?'Missed 1 meal':'Fed'):'Died '+date(a.died,true);
      const decision=a.action?move[a.action]:'No move yet';
      return '<button class="card '+(a.alive?['','blue','gold'][team(a)]:'dead')+'" data-agent="'+a.id+'">'+
        '<div class="persona"><canvas width="60" height="60"></canvas><div><strong>'+escape(a.name)+'</strong><small>'+(a.hp!=null?(a.age<w.adult_age?'Child':skills(a)[0]||'Villager')+(annual?' · '+a.age+'y':'')+' · '+a.hp+'/4 HP':model(a.model))+'</small></div><b class="arrow">›</b></div>'+
        '<div class="meta"><span class="food">'+I('bread')+a.food+' meal'+(a.food===1?'':'s')+'</span><span class="'+(a.missed?'risk':'')+'">'+(w.done?state:'Ready')+'</span></div>'+
        '<div class="choice">'+(a.action?I(symbol[a.action]):'')+decision+'<span>'+(a.action?Math.round(a.last_ms)+' ms':date(a.born))+'</span></div></button>';
    }).join('');
    for(const b of document.querySelectorAll('.card')){
      const id=+b.dataset.agent;
      draw.avatar(b.querySelector('canvas').getContext('2d'),id,team(w.agents[id-1]));
      b.onclick=()=>inspect(id);
    }
    const row=w.log[w.log.length-1];

    $('latest').textContent=w.over?(alive?'Playback end · '+alive+' survived':'Village extinct · '+date(w.done)):w.done?date(w.done)+' · After dinner':w.initial+' founders · '+date(1);
    if(row){
      const recap=row.decisions.map(d=>d.name+' '+d.outcome+'.');
      const counts=Object.keys(move).filter(k=>row.decisions.some(d=>d.action===k)).map(k=>move[k]+' '+row.decisions.filter(d=>d.action===k).length).join(' · ');
      const events=w.agents.length>2?[...row.events,counts,'Well '+w.work+' / '+w.needed+' · '+row.decisions.filter(d=>!d.ate).length+' missed dinner',...recap]:row.events.concat(recap);
      $('recap').scrollTop=0;
      $('events').innerHTML=events.map(s=>'<div>'+escape(s)+'</div>').join('');
    }else{
      $('events').textContent=offset?'Chapter starts after '+date(offset)+'. Choose Next month to continue.':'Drought starts in '+(monthly?'year':unit)+' 4. The shared well needs '+w.needed+' units of work. Two missed dinners in a row are fatal.';
    }
    $('ledger').textContent=w.done?'View '+w.log.reduce((n,r)=>n+r.decisions.length,0)+' decisions':'Meet the models';
    idle={...w,displayTick:day(),forecast:row?.forecast||w.forecast,dry:!!row?.dry};
  }
  function inspect(id){
    if(!w)return;
    const a=w.agents[id-1];
    selected=id;
    const days=w.log.filter(r=>r.decisions.some(d=>d.request.agent===a.id)).reverse();
    open(escape(a.name),'<p><strong>'+model(a.model)+'</strong> · Agent #'+a.id+' · '+a.calls+(a.calls===1?' call':' calls')+'</p>'+
      ['friends','grudges'].map(key=>a[key]?.length?'<p><strong>'+(key==='friends'?'Friends':'Grudges')+'</strong> · '+
        a[key].map(i=>escape(w.agents[i-1].name)+(w.agents[i-1].alive?'':' †')).join(', ')+'</p>':'').join('')+
      (a.house?'<p>House '+escape(a.house)+(a.jail?' · Prison term '+a.jail:'')+'</p>':'')+
      (a.campaigns?'<p>Army service · '+a.campaigns+' battles'+(a.campaigns>=3?' · Veteran':'')+'</p>':'')+
      (a.skills?'<p>'+colors[team(a)]+' · Age '+a.age+' · '+a.hp+'/4 HP · '+(skills(a).join(', ')||'Learning')+'</p>':'')+
      '<p>'+a.built+(a.built===1?' build action':' build actions')+' · '+a.donated+' given · '+a.taken+' stolen</p>'+
      (days.length?days.map((r,i)=>{
        const d=r.decisions.find(x=>x.request.agent===a.id);
        return '<details '+(!i?'open':'')+'><summary>'+date(r.day)+' · '+move[d.action]+' · '+Math.round(d.ms)+' ms</summary>'+
          (JSON.parse(d.raw).say?'<p>“'+escape(JSON.parse(d.raw).say)+'”</p>':'')+
          '<p>'+escape(a.memory[r.day-Math.max(a.born,offset+1)])+'</p><strong>Recorded reply</strong><pre>'+escape(d.raw)+'</pre>'+
          '<strong>Input sent to '+escape(a.name)+'</strong><p>'+escape(d.request.messages[0].content)+'</p><p>'+escape(d.request.messages[1].content)+'</p>'+
          '<p>'+escape(d.version)+' · Server '+(d.pid||'—')+' · Request '+escape(d.call)+' · '+(d.out_tokens==null?'usage unavailable':d.out_tokens+' output tokens')+'</p></details>';
      }).join(''):'<p>Choose Next '+unit+' to see this villager’s first move. Each agent receives its own recent memories.</p>'));
  }
  $('family').onclick=()=>{
    if(!w)return;
    const lineage=w.agents.map(a=>'<p><b>G'+a.generation+' · '+a.name+'</b> · '+a.trait+' · '+(a.alive?'age '+a.age:'died '+date(a.died,true))+'<br>'+(a.parents.length?a.parents.map(id=>w.agents[id-1].name).join(' + ')+' → '+a.name+' ('+date(a.born,true)+')':a.settler?'Settler · '+date(a.born,true):'Founder')+'</p>');
    open('Family tree', '<p>'+w.pending.map(p=>p.parents.map(i=>w.agents[i-1].name).join(' + ')+' · due '+date(p.due,true)).join('<br>')+'</p>'+lineage.join(''));
  };
  function history(){
    open('Model replies','<p>'+(w.lineup==='demo'?'Simulated decisions, no AI.':'Recorded decisions.')+' Select a name to inspect its prompts and raw responses.</p>'+
      w.agents.map(a=>'<button class="flat who" data-id="'+a.id+'">'+escape(a.name)+' · '+model(a.model)+' · '+a.calls+(a.calls===1?' call':' calls')+'</button>').join('')+
      [...w.log].reverse().map(r=>'<details><summary>'+date(r.day)+' · '+r.decisions.length+' decisions</summary>'+
        r.decisions.map(d=>'<p><strong>'+escape(d.name)+'</strong> '+escape(d.outcome)+' · '+d.remaining+' left</p><pre>'+escape(d.raw)+'</pre>').join('')+'</details>').join(''));
    document.querySelectorAll('.who').forEach(b=>b.onclick=()=>inspect(+b.dataset.id));
  }
  function seek(value){
    playing=false;
    setPosition(value);
    controls();
  }
  function reset(){seek(0);}
  function save(){
    const a=document.createElement('a');
    const url=URL.createObjectURL(new Blob([JSON.stringify(w,null,2)],{type:'application/json'}));
    a.href=url;a.download='island-'+w.seed+'-'+w.lineup+'-'+unit+'-'+w.done+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  function setPosition(value){
    position=Math.max(0,Math.min(value,replay.length-1));
    $('seek').value=position;
    const index=Math.floor(position), next=replay[index+1];
    const changed=w!==replay[index];
    if(changed){
      w=replay[index];
      trip=null;
      sync();
    }
    if(position>index && next){
      if(!trip){
        const row=next.log[index];
        const agents=w.agents.map(a=>a.alive?{...a,action:null,target:null}:a);
        for(const d of row.decisions){
          const a=agents[d.request.agent-1];
          Object.assign(a,{action:d.action,target:d.action==='attack'?d.request.rival:d.request.target,
            outcome:d.outcome,built:d.built,loot:d.loot,lot:d.lot,tree:d.tree,damage:d.damage,site:d.request.site,
            nextTeam:team(next.agents[a.id-1]),nextHp:next.agents[a.id-1].hp,harvest:d.harvest??row.yield});
        }
        trip={...w,forecast:row.forecast,agents,row,arrivals:next.agents.slice(w.agents.length).filter(a=>a.settler),newborns:next.agents.slice(w.agents.length).filter(a=>!a.settler),battle:row.battle,dry:row.dry,nextCamps:next.camps,nextLand:next.land,nextBridges:next.bridges,
          builders:row.finished?w.needed-w.work:Math.max(0,next.work-w.work)};
        climate();
        setStatus(story.enabled?'':date(row.day)+' · '+(row.battle?'War council · '+row.battle.site:row.decisions.length<=4?
          row.decisions.map(d=>d.name+' · '+move[d.action]).join('   /   '):row.decisions.length+' decisions'));
      }
    }else{
      trip=null;
      climate();
      setStatus(w.over?date(w.done)+' · Playback end':'');
    }
  }
  function play(end){
    sound.unlock();
    if(w.over)reset();
    stopAt=end;
    playing=true;
    lastTime=null;
    controls();
  }
  function step(){
    story.setMontage(false);
    if(w.over)reset();
    else play(w.done-offset+1);
  }
  function autoplay(){
    if(playing){playing=false;controls();}
    else if(replay.length>1)play(replay.length-1);
  }
  function info(){
    open('Survival rules','<p>'+(replay?'Playback shows saved decisions. DEMO uses simulated choices without AI. '+(monthly?'Each year has 12 monthly turns. The well resets every ten years. Two allies can raid together in June or December. Under the latest rules, settlers can reinforce the founding towns through year 300.':'Every ten turns the well resets. Turn ten allows a raid if two allies join.')+' Two eligible adults must both vote yes. Each contributes one meal. Birth takes '+(annual?'one year':(w.birth_days||3)+' days')+'. Children can ask for food or wait. Adulthood begins at age '+(w.adult_age||10)+' and '+(annual?'natural lifespans range from 72 to 88 years, usually around 80':'life ends at 60')+'.':'Local villagers each have a private model. It sees its own last two memories and one neighbor’s food and hunger. All actions resolve together after the final response.')+'</p>'+
      '<p><strong>Farm</strong> normally grows two meals. '+(monthly?'Years':'Turns')+' 4–9 bring bad weather. Unprotected farms produce nothing. <strong>Build</strong> adds at least one unit of work to the shared well. Irrigation starts the next turn.</p>'+
      '<p><strong>Give</strong> or <strong>Steal</strong> transfers one existing meal to or from the displayed neighbor. Dinner costs one meal. Two consecutive misses are fatal.</p>'+
      (w.camps?'<p>Tap the settlement flags to inspect wood, grain, livestock, research and treaties. Chop trees for 2 wood. Trees grow back in four turns. A 4-wood cabin feeds a hungry child. A granary or guard post costs 3. Cattle produce milk and pairs breed every five turns.</p>'+
      '<p>Practice a job three times to specialize. Adults elect chiefs every five turns. Matching the chief’s last job gives a bonus. Claim fields for food, forests for wood or the ford for faster construction. Research axes, irrigation and masonry for 2 wood each.</p>'+
      '<p>Trade 2 wood for 2 meals. Chiefs can negotiate truces or alliances and build a joint bridge. Guards protect allies. At zero health, adults rest for a turn. Hungry or injured adults can migrate to another settlement.</p>':'')+
      (annual?'<p>Houses and townhouses provide beds and emergency meals. A bakery feeds a hungry resident, a school speeds up training, a workshop increases wood production and a clinic improves recovery. Five buildings form a town. Twelve buildings including three different services form a city.</p>':'')+
      (w.three_factions?'<p>New settlements share ten places in year one. One more opens each year, up to 340 including expected births. Eruptions, tsunamis and wars can cost lives in towns with at least twelve adults. An attacking Aviation Age army with an airport can use an atomic bomb against a force of at least 24. Strikes are at least 40 years apart.</p>':'')+
      '<p>War councils meet '+(monthly?'in June and December under the current rules':'every five years')+' when both sides have at least two fit, supplied adults and no treaty. Line beats wedge, wedge beats flank, flank beats line. Winning attackers take territory. Peace votes can keep armies home.</p><p>Use B to jump to the next battle. Tap a villager to follow up close. Rotate with Q or E. H toggles dialogue and labels. Pinch, scroll vertically, or use + and − to adjust zoom. Drag to pan, tap the minimap to jump or press Home to recenter. Select a sidebar card to inspect the recorded decisions. Each '+unit+' lasts 12 seconds at 1x. Routes illustrate recorded actions. Cards and the log show the last completed '+unit+'. Drag the timeline to pause anywhere. Space or A plays and pauses. Use [ and ] for speed, arrows to jump '+unit+'s, C to cycle cameras, H to toggle labels, and F for clean 16:9 film mode. Press F or Escape to exit.</p><p>Seed '+w.seed+' · '+(replay?'Playback':'Local inference')+'</p>');
  }
  const battles=replay?.[replay.length-1]?.log.filter(r=>r.battle).map(r=>r.day-offset-1)||[];
  function nextBattle(){
    if(!battles.length)return;
    const turn=battles.find(x=>x+.38>position+.01)??battles[0];
    story.battle?.(turn);center();seek(turn+.39);play(turn+1);
  }
  $('battle').hidden=!battles.length;
  $('battle').onclick=nextBattle;
  function film(){document.body.classList.toggle('film');}
  $('step').onclick=step;$('auto').onclick=autoplay;$('restart').onclick=reset;$('save').onclick=save;$('ledger').onclick=history;
  $('info').onclick=info;$('film').onclick=film;
  const island=$('island'),overview=$('overview'),camera=$('camera');
  const manual=()=>{camera.value='0';story.director(false);};
  function zoom(factor,x,y){story.director(false);draw.zoom(factor,x,y);}
  function follow(id){
    camera.value=String(id);
    if(+camera.value){story.director(false);draw.closeUp();}
    else center();
  }
  camera.onchange=()=>follow(camera.value);
  function center(){camera.value='0';draw.center();story.director(true);}
  $('ccw').onclick=()=>draw.rotate?.(-1);
  $('cw').onclick=()=>draw.rotate?.(1);
  $('minus').onclick=()=>zoom(.8);
  $('plus').onclick=()=>zoom(1.25);
  $('center').onclick=center;
  function point(e,canvas){
    const box=canvas.getBoundingClientRect();
    return [(e.clientX-box.left)/box.width,(e.clientY-box.top)/box.height];
  }
  function jump(e){
    manual();draw.goto(...point(e,overview));
  }
  overview.onpointerdown=e=>{overview.setPointerCapture(e.pointerId);jump(e);};
  overview.onpointermove=e=>{if(overview.hasPointerCapture(e.pointerId))jump(e);};
  const fingers=new Map();
  let drag=null,span=0;
  function spacing(){
    const [a,b]=fingers.values();
    return Math.hypot(a.x-b.x,a.y-b.y);
  }
  island.onpointerdown=e=>{
    if(e.button!==0)return;
    island.setPointerCapture(e.pointerId);
    fingers.set(e.pointerId,e);
    if(fingers.size>1){drag=null;span=spacing();return;}
    drag={id:e.pointerId,x:e.clientX,y:e.clientY,moved:false};
  };
  island.onpointermove=e=>{
    if(!fingers.has(e.pointerId))return;
    fingers.set(e.pointerId,e);
    if(fingers.size===2){
      const [a,b]=[...fingers.values()].map(f=>point(f,island));
      const next=spacing();
      if(span&&next)zoom(next/span,(a[0]+b[0])*320,(a[1]+b[1])*200);
      span=next;
      return;
    }
    if(!drag||drag.id!==e.pointerId)return;
    const dx=drag.x-e.clientX,dy=drag.y-e.clientY;
    if(!drag.moved&&Math.hypot(dx,dy)<4)return;
    drag.moved=true;
    const rect=island.getBoundingClientRect();
    manual();draw.pan(dx*640/rect.width,dy*400/rect.height);
    drag.x=e.clientX;drag.y=e.clientY;
  };
  island.onlostpointercapture=island.onpointercancel=e=>{
    fingers.delete(e.pointerId);
    if(drag?.id===e.pointerId)drag=null;
  };
  island.onpointerup=e=>{
    if(!drag||drag.id!==e.pointerId||drag.moved)return;
    const [u,v]=point(e,island);
    const id=draw.hit(u*640,v*400);
    if(document.body.classList.contains('film'))film();
    else if(id){
      if(w.agents[id-1].alive)follow(id);
      else inspect(id);
    }
  };
  island.addEventListener('wheel',e=>{
    e.preventDefault();
    const [u,v]=point(e,island);
    const unit=e.deltaMode===1?16:e.deltaMode===2?400:1;
    if(e.ctrlKey||e.metaKey||Math.abs(e.deltaY)>Math.abs(e.deltaX))zoom(Math.exp(-e.deltaY*unit*(e.ctrlKey ? .01 : .0025)),u*640,v*400);
    else{
      manual();
      draw.pan((e.deltaX||e.deltaY)*unit*.75,0);
    }
  },{passive:false});
  document.onkeydown=e=>{
    if($('modal').open||e.altKey||e.ctrlKey||e.metaKey||e.repeat||!w)return;
    const key=e.key.toLowerCase();
    if(key==='q'||key==='e')draw.rotate?.(key==='q'?-1:1);
    if(key==='b')nextBattle();
    if(key==='n')story.next(position);
    if(key==='d')toggleStory();
    if(key==='home'){e.preventDefault();center();}
    if(key==='+'||key==='=')zoom(1.25);
    if(key==='-')zoom(.8);
    if(e.shiftKey&&key.startsWith('arrow')){
      e.preventDefault();manual();
      draw.pan(key==='arrowleft'?-40:key==='arrowright'?40:0,key==='arrowup'?-40:key==='arrowdown'?40:0);
      return;
    }
    if(key===' '||key==='a'){e.preventDefault();autoplay();}
    if(key==='f')film();
    if(key==='h')labels=!labels;
    if(key==='escape')document.body.classList.remove('film');
    if(key==='c')follow(camera.options[(camera.selectedIndex+1)%camera.length].value);
    if(key==='['||key===']'){
      const speed=$('speed');
      speed.selectedIndex=Math.max(0,Math.min(speed.length-1,speed.selectedIndex+(key===']'?1:-1)));
    }
    if(key==='arrowleft'||key==='arrowright'){
      e.preventDefault();
      seek(key==='arrowleft'?Math.ceil(position)-1:w.done-offset+1);
    }
  };
  $('seek').oninput=e=>{story.setMontage(false);seek(+e.target.value);};
  function loop(t){
    if(playing && lastTime!==null){
      const advance=Math.min(100,t-lastTime)*Number($('speed').value)/turnMs;
      setPosition(Math.min(stopAt,story.advance(position,position+advance)));
      if(position>=stopAt){playing=false;controls();}
    }
    lastTime=t;
    story.update(trip,position+offset-w.done,playing,labels,Number($('speed').value));
    const frame=trip||idle,p=trip?position+offset-w.done:w.done?1:0;
    if(frame.forecast){
      const quarter=season(day(),p);
      const badge=['Spring','Summer','Autumn','Winter'][quarter]+' · '+frame.forecast[quarter];
      if($('weather').textContent!==badge)$('weather').textContent=badge;
    }
    sound.tick(frame,p,playing,Number($('speed').value));
    draw(frame,p,position*turnMs/1000,selected,+$('camera').value,labels);
    requestAnimationFrame(loop);
  }
  async function init(){
    controls();$('info').disabled=true;
    try{
      $('seek').max=replay.length-1;
      reset();requestAnimationFrame(loop);
    }catch(e){
      $('mode').textContent='Disconnected';
      $('events').textContent='Open the generated replay.html.';
      setStatus('Run the simulation and open its replay.html.');
    }
  }
  init();
})();
