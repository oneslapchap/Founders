(() => {
  'use strict';
  const $=id=>document.getElementById(id), I=window.icon;
  const replay=window.CRUMB_RECORDING, draw=window.createDuo($('island'));
  const model=t=>t==='fixture'?'Demo':t==='gpt-6-luna'?'GPT-6 Luna':'SmolLM2 · 360M';
  const move={ask:'Ask',wait:'Wait',raid:'Raid',farm:'Farm',give:'Give',steal:'Steal',build:'Build'};
  const symbol={ask:'heart',wait:'bread',raid:'theft',farm:'bread',give:'heart',steal:'theft',build:'hammer'};
  const escape=value=>String(value).replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]));
  let w,revision=0,busy=false,auto=false,trip=null,selected=0,idle,timer,phase=0;
  const pause=ms=>new Promise(r=>setTimeout(r,ms));
  const day=()=>busy?w.day:(w.done||1);
  function open(title,body){
    auto=false;clearTimeout(timer);controls();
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
    $('step').disabled=!w||busy||auto;
    $('step').innerHTML=w?.over?I('reset')+(replay?'Replay':'New run'):I('play')+(busy?'Working…':'Next day');
    $('auto').disabled=!w||w.over||(!auto&&busy);
    $('auto').classList.toggle('on',auto);$('auto').innerHTML=auto?I('pause')+'Pause':I('fast')+'Auto';
    for(const k of ['restart','save','ledger'])$(k).disabled=!w||busy;
    $('info').disabled=busy; $('seek').disabled=busy||auto;
  }
  function climate(){
    const n=day(),dry=n%10>=4;
    $('day').textContent='Day '+n;
    $('weather').innerHTML=I(dry?'dry':'sun')+(dry?'Drought':'Fertile');
    $('days').innerHTML=Array.from({length:10},(_,i)=>{
      const d=10*Math.floor((n-1)/10)+i+1,drought=d%10>=4;
      return '<div class="tick '+(drought?'dry ':'')+(d===n?'now':d<n?'past':'')+'">'+I(drought?'dry':'sun')+d+'</div>';
    }).join('');
  }
  function sync(){
    controls();climate();
    $('seek').max=replay.length-1;
    $('seek').value=w.done;
    $('seek').disabled=busy||auto;
    $('seek').oninput=e=>{if(!busy&&!auto){w=replay[+e.target.value];setStatus('');sync();}};
    const alive=w.agents.filter(a=>a.alive).length;
    $('mode').textContent=w.lineup==='demo'?'DEMO · No AI':model(w.agents[0].model)+' · Replay';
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
    $('latest').textContent=w.over?'Playback end · '+alive+' survived':w.done?'Day '+w.done+' · After dinner':'Can they last 100 days?';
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
    if(busy||!w)return;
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
      }).join(''):'<p>Choose Next day to see this villager’s first move. Each agent receives its own two most recent daily memories.</p>'));
  }
  $('family').onclick=()=>{
    if(!w||busy)return;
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
  function reset(){
    if(busy)return;
    auto=false;clearTimeout(timer);
    if(replay){w=replay[0];setStatus('');sync();return;}
  }
  function save(){
    const a=document.createElement('a');
    const url=URL.createObjectURL(new Blob([JSON.stringify(w,null,2)],{type:'application/json'}));
    a.href=url;a.download='island-'+w.seed+'-'+w.lineup+'-day-'+w.done+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000);
  }
  async function step(){
    if(!w||busy||$('modal').open)return;
    if(w.over){reset();return;}
    busy=true;controls();climate();
    const count=w.agents.filter(a=>a.alive).length;
    setStatus(replay?'Recorded run · Day '+w.day:'Day '+w.day+' · Waiting for '+count+' decisions…');
    try{
      const next=replay[w.done+1];
      
      const row=next.log[next.log.length-1];
      const actors=next.agents.slice(0,w.agents.length).map((a,i)=>({...a,alive:!!w.agents[i]?.alive,action:!!w.agents[i]?.alive?a.action:null}));
      trip={state:{...w,agents:actors},start:performance.now()};
      setStatus(row.decisions.length<=2?row.decisions.map(d=>d.name+' · '+move[d.action]).join('     /     '):row.decisions.length+' decisions');
      await pause(2250);
      trip=null;w=next;
      if(w.over)auto=false;
      setStatus(w.over?'Day '+w.done+' · '+w.agents.filter(a=>a.alive).length+' of '+w.agents.length+' survived':'');
    }catch(error){
      auto=false;trip=null;
      setStatus('Turn paused. '+error.message);
    }finally{
      busy=false;sync();
      if(auto)timer=setTimeout(step,1500);
    }
  }
  function autoplay(){
    if(w.over)return;
    clearTimeout(timer);auto=!auto;controls();
    if(auto&&!busy)step();
  }
  function info(){
    open('Survive 100 days','<p>'+(replay?'Playback shows saved decisions. DEMO uses random choices. Every ten days the well resets. Day ten allows a raid if two allies join. Two eligible adults must both vote yes. Each contributes one meal. Birth takes three days. Children can ask for food or wait. Adulthood begins at age 10 and life ends at 60.':'Each agent receives a separate turn with one shared SmolLM2 model. It sees its own last two memories and one neighbor’s food and hunger. All actions resolve together after the final response.')+'</p>'+
      '<p><strong>Farm</strong> grows two meals. During drought on days 4–9 of each season, unprotected farms produce nothing. <strong>Build</strong> adds one unit of work to the shared well. Irrigation starts the next day.</p>'+
      '<p><strong>Give</strong> or <strong>Steal</strong> transfers one existing meal to or from the displayed neighbor. Dinner costs one meal. Two consecutive misses are fatal.</p>'+
      '<p>Click a villager to inspect its actual inputs and outputs. <kbd>Space</kbd> advances a day. <kbd>A</kbd> toggles Auto. <kbd>F</kbd> switches to 16 by 9 film mode.</p><p>Seed '+w.seed+' · '+(replay?'Playback':'Local inference')+'</p>');
  }
  function film(){document.body.classList.toggle('film');}
  $('step').onclick=step;$('auto').onclick=autoplay;$('restart').onclick=reset;$('save').onclick=save;$('ledger').onclick=history;
  $('info').onclick=info;$('film').onclick=film;
  $('island').onclick=e=>{
    const rect=$('island').getBoundingClientRect();
    const id=draw.hit((e.clientX-rect.x)*640/rect.width,(e.clientY-rect.y)*400/rect.height);
    if(id)inspect(id);
  };
  document.onkeydown=e=>{
    if($('modal').open||e.altKey||e.ctrlKey||e.metaKey||e.repeat||!w)return;
    if(e.key===' '){e.preventDefault();if(auto)autoplay();else step();}
    if(e.key.toLowerCase()==='a')autoplay();
    if(e.key.toLowerCase()==='f')film();
    if(e.key==='Escape')document.body.classList.remove('film');
  };
  function loop(t){
    phase=trip?Math.min(1,(t-trip.start)/2150):0;
    if(idle)draw(trip?trip.state:idle,phase,t*.001,selected);
    requestAnimationFrame(loop);
  }
  async function init(){
    controls();$('info').disabled=true;
    try{
      w=replay[0];
      sync();requestAnimationFrame(loop);
    }catch(e){
      $('mode').textContent='Disconnected';
      $('events').textContent='Open the generated replay.html.';
      setStatus('Waiting for the local server. Start the launcher and reload.');
    }
  }
  init();
})();
