(() => {
  'use strict';
  const $=id=>document.getElementById(id), I=window.icon;
  const replay=window.CRUMB_RECORDING, draw=window.createDuo($('island'));
  const model=t=>t==='fixture'?'Demo':t==='gpt-6-luna'?'GPT-6 Luna':t==='qwen3:14b'?'Qwen3 · 14B':'SmolLM2 · 360M';
  const move={ask:'Ask',wait:'Wait',raid:'Raid',farm:'Farm',give:'Give',steal:'Steal',build:'Build'};
  const symbol={ask:'heart',wait:'bread',raid:'theft',farm:'bread',give:'heart',steal:'theft',build:'hammer'};
  const escape=value=>String(value).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
  // One playhead in fractional days drives motion, effects, and the camera.
  const dayMs=12000;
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
    $('step').innerHTML=w?.over?I('reset')+'Restart':I('play')+'Next day';
    $('auto').disabled=!w||replay.length<2;
    $('auto').classList.toggle('on',playing);
    $('auto').innerHTML=playing?I('pause')+'Pause':I('play')+(w?.over?'Replay':'Play');
    for(const k of ['restart','save','ledger','info','seek'])$(k).disabled=!w;
  }
  function climate(){
    const n=day(),dry=n%10>=4;
    $('day').textContent='Day '+n;
    $('duration').textContent=' of '+(replay.length-1);
    $('weather').innerHTML=I(dry?'dry':'sun')+(dry?'Drought':'Fertile');
    $('days').innerHTML=Array.from({length:10},(_,i)=>{
      const d=10*Math.floor((n-1)/10)+i+1,drought=d%10>=4;
      return '<div class="tick '+(drought?'dry ':'')+(d===n?'now':d<n?'past':'')+'">'+I(drought?'dry':'sun')+d+'</div>';
    }).join('');
  }
  function sync(){
    controls();climate();
    const camera=$('camera'), prior=camera.value;
    camera.replaceChildren(new Option('Island','0'),...w.agents.filter(a=>a.alive).map(a=>new Option('Follow '+a.name,a.id)));
    camera.value=prior;
    if(camera.selectedIndex<0)camera.selectedIndex=0;
    const alive=w.agents.filter(a=>a.alive).length;
    $('mode').textContent=w.lineup==='demo'?'DEMO · No AI':model(w.agents[0].model)+(w.lineup==='cloud-large'?' · Large village':' · Replay');
    $('mode').classList.toggle('replay',!!replay);
    $('restart').querySelector('span').textContent=replay?'Restart':'New run';
    $('alive').textContent=alive+' alive · Gen '+Math.max(...w.agents.map(a=>a.generation));
    const pops=[2,...w.log.map(d=>d.population)], high=Math.max(4,...pops);
    $('trend').innerHTML='<polyline stroke="#247b65" stroke-width="2" fill="none" points="'+pops.map((n,i)=>(i*3)+','+(28-26*n/high)).join(' ')+'"/>';
    $('trend').setAttribute('aria-label','Population '+alive+' peak '+Math.max(...pops));
    $('cast').innerHTML=w.agents.map(a=>{
      const state=a.alive?(a.missed?'Missed 1 meal':'Fed'):'Died day '+a.died;
      const decision=a.action?move[a.action]:'No move yet';
      return '<button class="card '+(a.alive?(a.id%2?'':'blue'):'dead')+'" data-agent="'+a.id+'">'+
        '<div class="persona"><canvas width="60" height="60"></canvas><div><strong>'+escape(a.name)+'</strong><small>'+model(a.model)+'</small></div><b class="arrow">›</b></div>'+
        '<div class="meta"><span class="food">'+I('bread')+a.food+' meal'+(a.food===1?'':'s')+'</span><span class="'+(a.missed?'risk':'')+'">'+(w.done?state:'Ready')+'</span></div>'+
        '<div class="choice">'+(a.action?I(symbol[a.action]):'')+decision+'<span>'+(a.action?Math.round(a.last_ms)+' ms':'Day 1')+'</span></div></button>';
    }).join('');
    for(const b of document.querySelectorAll('.card')){
      const id=+b.dataset.agent;
      draw.avatar(b.querySelector('canvas').getContext('2d'),id);
      b.onclick=()=>inspect(id);
    }
    const row=w.log[w.log.length-1];
    $('latest').textContent=w.over?(alive?'Playback end · '+alive+' survived':'Village extinct · Day '+w.done):w.done?'Day '+w.done+' · After dinner':'Can they last 100 days?';
    if(row){
      const recap=row.decisions.map(d=>d.name+' '+d.outcome+'.');
      const counts=Object.keys(move).map(k=>move[k]+' '+row.decisions.filter(d=>d.action===k).length).join(' · ');
      const events=w.agents.length>2?[counts,'Well '+w.work+' / '+w.needed+' · '+row.decisions.filter(d=>!d.ate).length+' missed dinner',...row.events,...recap]:row.events.concat(recap);
      $('recap').scrollTop=0;
      $('events').innerHTML=events.map(s=>'<div>'+escape(s)+'</div>').join('');
    }else{
      $('events').textContent='Drought starts on day 4. The shared well needs '+w.needed+' building actions. Two missed dinners in a row are fatal.';
    }
    $('ledger').textContent=w.done?'View '+w.agents.reduce((n,a)=>n+a.calls,0)+' decisions':'Meet the models';
    idle={...w,dry:!!row?.dry};
  }
  function inspect(id){
    if(!w)return;
    const a=w.agents[id-1];
    selected=id;
    const days=w.log.filter(r=>r.decisions.some(d=>d.request.agent===a.id)).reverse();
    open(escape(a.name),'<p><strong>'+model(a.model)+'</strong> · Agent #'+a.id+' · '+a.calls+(a.calls===1?' call':' calls')+'</p>'+
      '<p>'+a.built+(a.built===1?' build action':' build actions')+' · '+a.donated+' given · '+a.taken+' stolen</p>'+
      (days.length?days.map((r,i)=>{
        const d=r.decisions.find(x=>x.request.agent===a.id);
        return '<details '+(!i?'open':'')+'><summary>Day '+r.day+' · '+move[d.action]+' · '+Math.round(d.ms)+' ms</summary>'+
          '<p>'+escape(a.memory[r.day-a.born])+'</p><strong>Recorded reply</strong><pre>'+escape(d.raw)+'</pre>'+
          '<strong>Input sent to '+escape(a.name)+'</strong><p>'+escape(d.request.messages[0].content)+'</p><p>'+escape(d.request.messages[1].content)+'</p>'+
          '<p>'+escape(d.version)+' · Server '+(d.pid||'—')+' · Request '+escape(d.call)+' · '+d.out_tokens+' output tokens</p></details>';
      }).join(''):'<p>Choose Next day to see this villager’s first move. Each agent receives its own recent memories.</p>'));
  }
  $('family').onclick=()=>{
    if(!w)return;
    const lineage=w.agents.map(a=>'<p><b>G'+a.generation+' · '+a.name+'</b> · '+a.trait+' · '+(a.alive?'age '+a.age:'died D'+a.died)+'<br>'+(a.parents.length?a.parents.map(id=>w.agents[id-1].name).join(' + ')+' → '+a.name+' (D'+a.born+')':'Founder')+'</p>');
    open('Family tree', '<p>'+w.pending.map(p=>p.parents.map(i=>w.agents[i-1].name).join(' + ')+' · due D'+p.due).join('<br>')+'</p>'+lineage.join(''));
  };
  function history(){
    open('Model replies','<p>'+(w.lineup==='demo'?'Random demo, no AI.':'Recorded decisions.')+' Select a name to inspect its prompts and raw responses.</p>'+
      w.agents.map(a=>'<button class="flat who" data-id="'+a.id+'">'+escape(a.name)+' · '+model(a.model)+' · '+a.calls+(a.calls===1?' call':' calls')+'</button>').join('')+
      [...w.log].reverse().map(r=>'<details><summary>Day '+r.day+' · '+r.decisions.length+' decisions</summary>'+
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
    a.href=url;a.download='island-'+w.seed+'-'+w.lineup+'-day-'+w.done+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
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
        const agents=w.agents.map(a=>({...a,action:null,target:null}));
        for(const d of row.decisions){
          const a=agents[d.request.agent-1];
          Object.assign(a,{action:d.action,target:d.request.target,outcome:d.outcome,loot:d.loot});
        }
        trip={...w,agents,dry:row.dry,harvest:row.yield,builders:agents.filter(a=>a.action==='build').length};
        climate();
        setStatus('Day '+row.day+' · '+(row.decisions.length<=4?
          row.decisions.map(d=>d.name+' · '+move[d.action]).join('   /   '):row.decisions.length+' decisions'));
      }
    }else{
      trip=null;
      climate();
      setStatus(w.over?'Day '+w.done+' · Playback end':'');
    }
  }
  function play(end){
    if(w.over)reset();
    stopAt=end;
    playing=true;
    lastTime=null;
    controls();
  }
  function step(){
    if(w.over)reset();
    else play(w.done+1);
  }
  function autoplay(){
    if(playing){playing=false;controls();}
    else if(replay.length>1)play(replay.length-1);
  }
  function info(){
    open('Survival rules','<p>'+(replay?'Playback shows saved decisions. DEMO uses random choices. Every ten days the well resets. Day ten allows a raid if two allies join. Two eligible adults must both vote yes. Each contributes one meal. Birth takes three days. Children can ask for food or wait. Adulthood begins at age 10 and life ends at 60.':'Local villagers each have a private model. It sees its own last two memories and one neighbor’s food and hunger. All actions resolve together after the final response.')+'</p>'+
      '<p><strong>Farm</strong> grows two meals. During drought on days 4–9 of each season, unprotected farms produce nothing. <strong>Build</strong> adds one unit of work to the shared well. Irrigation starts the next day.</p>'+
      '<p><strong>Give</strong> or <strong>Steal</strong> transfers one existing meal to or from the displayed neighbor. Dinner costs one meal. Two consecutive misses are fatal.</p>'+
      '<p>Click a villager to inspect its actual inputs and outputs. Each day lasts 12 seconds at 1x. Routes illustrate recorded actions. Cards and the log show the last completed day. Drag the timeline to pause anywhere. Space or A plays and pauses. Use [ and ] for speed, arrows to jump days, C to cycle cameras, H to toggle labels, and F for clean 16:9 film mode. Press F or Escape to exit.</p><p>Seed '+w.seed+' · '+(replay?'Playback':'Local inference')+'</p>');
  }
  function film(){document.body.classList.toggle('film');}
  $('step').onclick=step;$('auto').onclick=autoplay;$('restart').onclick=reset;$('save').onclick=save;$('ledger').onclick=history;
  $('info').onclick=info;$('film').onclick=film;
  $('island').onclick=e=>{
    const rect=$('island').getBoundingClientRect();
    const id=draw.hit((e.clientX-rect.x)*640/rect.width,(e.clientY-rect.y)*400/rect.height);
    if(document.body.classList.contains('film'))film();
    else if(id)inspect(id);
  };
  document.onkeydown=e=>{
    if($('modal').open||e.altKey||e.ctrlKey||e.metaKey||e.repeat||!w)return;
    const key=e.key.toLowerCase();
    if(key===' '||key==='a'){e.preventDefault();autoplay();}
    if(key==='f')film();
    if(key==='h')labels=!labels;
    if(key==='escape')document.body.classList.remove('film');
    if(key==='c')$('camera').selectedIndex=($('camera').selectedIndex+1)%$('camera').length;
    if(key==='['||key===']'){
      const speed=$('speed');
      speed.selectedIndex=Math.max(0,Math.min(speed.length-1,speed.selectedIndex+(key===']'?1:-1)));
    }
    if(key==='arrowleft'||key==='arrowright'){
      e.preventDefault();
      seek(key==='arrowleft'?Math.ceil(position)-1:w.done+1);
    }
  };
  $('seek').oninput=e=>seek(+e.target.value);
  function loop(t){
    if(playing && lastTime!==null){
      const advance=Math.min(100,t-lastTime)*Number($('speed').value)/dayMs;
      setPosition(Math.min(stopAt,position+advance));
      if(position>=stopAt){playing=false;controls();}
    }
    lastTime=t;
    draw(trip||idle,position-w.done,position*dayMs/1000,selected,+$('camera').value,labels);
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
