/* A replay editor that only narrates facts from the recorded simulation. */
(() => {
  const titles={
    station:'A railway station',rail:'Track to the junction',airport:'An airport opens',train:'Timber by rail',flight:'An air delivery',
    road:'A new road',stable:'Horses on the road',garage:'The motor age',crossing:'A river bridge',
    arrival:'New settlers',games:'Island games',lesson:'An apprentice learns',trade:'At the market',raid:'A coordinated raid',friends:'New friends',grudge:'A grudge begins',rescue:'A shared dinner',peace:'Making peace',cargo:'Colony supplies',
    birth:'A new generation',death:'A farewell',era:'A new age',voyage:'Beyond the reef',
    revolution:'A government falls',dynasty:'Succession',election:'Changing hands',
    hunt:'The hunt',wolves:'A wolf raid',pack:'Tracks in the grass',trial:'The verdict',
    escape:'Prison break',theft:'A stolen meal',festival:'Festival night',temple:'A new faith',
    wall:'Defenses',fortify:'Preparing for war',rebuild:'Starting over',siege:'Under siege',
    atomic:'Atomic bomb',casualties:'Battle losses',eruption:'Volcanic eruption',tsunami:'The sea rises',battle:'To arms',founders:'Landfall',
    landmark:'A town takes shape',well:'Water at last',alliance:'A pact',attack:'A clash',
    betrayal:'Betrayal',close:'Life on the island',hunger:'Empty cupboards',discovery:'New knowledge'
  };
  const priority=['atomic','revolution','eruption','tsunami','siege','flight','train','airport','rail','station','crossing','road','stable','garage','grudge','peace','dynasty','escape','trial','voyage','cargo','festival',
    'battle','casualties','arrival','games','raid','temple','era','betrayal','death','alliance','rebuild','hunt','wolves','birth','founders',
    'election','fortify','discovery','theft','well','landmark','pack','attack','hunger','trade','lesson','friends','rescue','close'];
  const side=a=>a.team??(a.id-1)%2;
  const colors=['Red','Blue','Gold'];
  function scenes(row,before,after){
    const cuts=[...(row.scenes||[])];
    function add(kind,line,a){
      cuts.push({kind,line,actor:a?.id,team:a?side(a):0});
    }
    const b=row.battle;
    if(b)add('battle',b.teams.map((k,i)=>colors[k]+' sends '+b.units[i].length+
      ' in '+(b.formations[i]==='peace'?'home defense':b.formations[i]+' formation')).join('. ')+'.');
    if(row.day===1&&before.calendar)add('founders',before.three_factions?'Six founders settle the island. Red, Blue and Gold each start with two villagers and eighteen meals.':'Pip and Bea have nine meals each. In three years the first drought will reach the island.',before.agents[0]);
    if(row.finished)add('well','The last stone is in place. The well can irrigate the fields from next turn.',before.agents.find(a=>a.alive));
    for(const d of row.decisions){
      const a=before.agents[d.agent-1],next=after.agents[d.agent-1];
      if(!a||!next)continue;
      if(!next.alive)add('death',a.name+(next.cause==='atomic'?' died in an atomic strike.':next.cause?' died in the '+next.cause+'.':next.missed>=2?' missed a second meal and died of hunger.':' died at age '+next.age+'.')+' Their family reached generation '+a.generation+'.',a);
      if(d.action==='trade'&&d.outcome.startsWith('bought'))add('trade',a.name+' '+d.outcome+' for two meals.',a);
      if(d.action==='raid'&&d.loot)add('raid',a.name+' '+d.outcome+'.',a);
      if(d.action==='attack'){
        const target=before.agents[d.request.rival-1];
        const relative=target&&(a.parents.includes(target.id)||target.parents.includes(a.id)||a.house&&a.house===target.house);
        add(relative?'betrayal':'attack',a.name+' '+d.outcome+'.'+(relative?' The fighting has divided a family.':''),a);
      }
      if(d.action==='steal'&&d.outcome.startsWith('stole')&&!row.scenes)add('theft',a.name+' '+d.outcome+'.',a);
      if(d.action==='research'&&d.built)add('discovery',a.name+' '+d.outcome+'.',a);
      if(['alliance','truce'].includes(d.action)&&d.outcome.startsWith('agreed'))add('alliance',a.name+' '+d.outcome+'.',a);
      if(d.lot!=null&&d.action!=='rebuild')add('landmark',a.name+' '+d.outcome+'. '+colors[side(a)]+' now has '+after.camps[side(a)].buildings.length+' buildings.',a);
      if(next.alive&&!d.ate)add('hunger',a.name+' went hungry. One more missed meal could be fatal.',a);
    }
    if(!cuts.some(c=>c.kind==='birth'))for(const baby of after.agents.slice(before.agents.length)){
      if(baby.settler)continue;
      const parent=before.agents[baby.parents[0]-1];
      add('birth',baby.name+' joined the village. There are now '+row.population+' residents.',parent);
    }
    if(cuts.every(s=>s.kind==='rescue')&&row.decisions.length){
      const d=row.decisions[(row.day-1)%row.decisions.length],a=before.agents[d.agent-1];
      const team=colors[side(a)],stores=d.remaining+' meal'+(d.remaining===1?'':'s');
      const details={
        farm:d.harvest?d.name+' brought in '+d.harvest+' meals. After dinner, '+stores+' remained.':d.name+' found the fields bare. The pantry holds '+stores+'.',
        build:d.name+' worked on the well. The village still needs '+Math.max(0,before.needed-after.work)+' more units of work.',
        chop:d.timber?d.name+' hauled '+d.timber+' timber home. '+team+' now has '+after.camps[side(a)].wood+' in storage.':d.name+' found no mature trees to cut.',
        give:d.name+' '+d.outcome+'. That left '+stores+' for tomorrow.',
        wait:d.name+' waited near home. '+(d.ate?'There was enough for supper.':'The pantry is empty.')
      };
      add('close',details[d.action]||d.name+' '+d.outcome+'. '+stores+' remained after dinner.',a);
    }
    return cuts.sort((a,b)=>priority.indexOf(a.kind)-priority.indexOf(b.kind));
  }

  window.createStory=(replay,jump)=>{
    const $=id=>document.getElementById(id);
    const all=replay[replay.length-1].log.map((row,i)=>scenes(row,replay[i],replay[i+1]));
    // Rotate the lead when a common event would hide a different recorded story.
    const aired=new Map();
    all.forEach((list,i)=>{
      const pick=list.findIndex(s=>!aired.has(s.kind)||i-aired.get(s.kind)>=(s.kind==='rescue'?12:3));
      if(pick>0)list.unshift(...list.splice(pick,1));
      else if(pick<0&&list[0]?.kind==='rescue')list.unshift(list.pop());
      if(list.length)aired.set(list[0].kind,i);
    });
    // Give repeated crises a rest and keep the first occurrence of every event.
    const highlights=[],last=new Map();
    all.forEach((list,i)=>{
      const s=list[0];
      if(!s||s.kind==='close')return;
      if(!last.has(s.kind)||i-last.get(s.kind)>=8){
        highlights.push(i);last.set(s.kind,i);
      }
    });
    const narrator=$('voice'),menu=$('chapters'),audio=window.speechSynthesis;
    let montage=false,enabled=true,read=false,localVoice=null,chosen=null,previous='',spoken='',current=-1;
    const label=(s,i)=>window.islandClock.date(replay[0].done+i+1,true)+' · '+titles[s.kind]+(s.team!=null?' · '+colors[s.team]:'');
    for(let i=0;i<all.length;i++){
      const kinds=new Set();
      all[i].forEach((s,j)=>{
        if(kinds.has(s.kind)||s.kind==='close')return;
        kinds.add(s.kind);
        const item=new Option(label(s,i),i+'/'+j);
        item.title=s.line;menu.add(item);
      });
    }
    const cancel=()=>{if(read)audio?.cancel();spoken='';};
    function director(on){
      enabled=on;
      $('director').setAttribute('aria-pressed',String(on));
      $('director').textContent=on?'Director on':'Director off';
      if(!on){narrator.hidden=true;cancel();setMontage(false);}
    }
    function setMontage(value){
      montage=value;
      menu.options[0].text=value?'Highlights':'Chapters';
    }
    function visit(i,j){
      chosen={i,j};director(true);jump(i);
    }
    menu.onchange=()=>{
      setMontage(menu.value==='highlights');
      if(montage&&highlights.length)visit(highlights[0],0);
      else if(menu.value==='all')director(true);
      else if(menu.value&&menu.value!=='highlights')visit(...menu.value.split('/').map(Number));
      menu.selectedIndex=0;
    };
    function next(pos){
      if(highlights.length)visit(highlights.find(n=>n>Math.floor(pos))??highlights[0],0);
    }
    $('highlight').disabled=!highlights.length;
    function voices(){
      localVoice=audio?.getVoices().find(v=>v.localService&&/^en[-_]/i.test(v.lang));
      $('speak').disabled=!localVoice;
      $('speak').title=localVoice?'Read the story aloud with '+localVoice.name:'Install a local English system voice for spoken narration';
    }
    voices();audio?.addEventListener('voiceschanged',voices);
    $('speak').onclick=()=>{
      cancel();read=!read;
      $('speak').setAttribute('aria-pressed',String(read));
      $('speak').textContent=read?'Mute':'Read aloud';
    };
    function update(trip,fraction,playing,labels,speed){
      if(!trip){narrator.hidden=true;if(spoken)cancel();return;}
      const i=trip.row.day-replay[0].done-1;
      if(i!==current){
        current=i;
        if(chosen?.i!==i)chosen=null;
      }
      const s=all[i]?.[chosen?.i===i?chosen.j:0];
      trip.shot=enabled?s:null;
      const b=trip.battle;
      const battle=s&&['battle','siege'].includes(s.kind);
      const reveal=battle&&fraction>.76;
      const visible=labels&&enabled&&s&&fraction>.07&&fraction<.97;
      narrator.hidden=!visible;
      if(!playing||!visible||speed>1.5){
        if(spoken&&audio?.speaking)audio.cancel();
      }
      if(!visible)return;
      const id=[i,s.kind,s.actor,reveal].join('/');
      const line=reveal?(s.kind==='siege'?(b.siege.captured?colors[b.siege.attacker]+' took '+colors[b.siege.defender]+'.':b.outcome):b.outcome):s.kind==='siege'?
        colors[b.siege.attacker]+' advances on '+colors[b.siege.defender]+'. The defenders have '+b.siege.before+' wall strength.':s.line;
      if(id!==previous){
        narrator.firstElementChild.textContent=window.islandClock.date(replay[0].done+i+1)+'  ·  '+(battle?'Battle for the '+b.site:titles[s.kind]);
        narrator.lastElementChild.textContent=line;
        previous=id;
      }
      if(read&&playing&&speed<=1.5&&spoken!==id&&localVoice){
        audio.cancel();
        const u=new SpeechSynthesisUtterance(line);
        u.voice=localVoice;u.rate=Math.min(1.45,Math.max(1,speed*1.08));
        audio.speak(u);spoken=id;
      }
    }
    function advance(position,target){
      if(!montage||Math.floor(position)===Math.floor(target))return target;
      const next=highlights.find(n=>n>Math.floor(position));
      return next??all.length;
    }
    return {all,titles,visit,director,next,update,cancel,advance,setMontage,battle(i){
      setMontage(false);
      const j=all[i].findIndex(s=>['battle','siege'].includes(s.kind));
      chosen={i,j};
    },get enabled(){return enabled;}};
  };
})();
