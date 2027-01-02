/* One instrumental loop and a reel of individual effects, embedded by report.py. */
window.createSound=()=>{
  const music=document.getElementById('music'),effects=document.getElementById('effects');
  const clips={hammer:[.7,1.14,.28],clash:[3,.9,.42],train:[6,1.93,.36],
    horn:[8.98,1.19,.19],rain:[11.5,2.9,.76],bell:[14.85,1.7,.32]};
  const buffers={},playingEffects=new Set();
  let context,theme,volume,offset=0,start=0,last='';
  async function load(name){
    const data=document.getElementById(name+'Data').textContent;
    const bytes=Uint8Array.from(atob(data),c=>c.charCodeAt(0));
    buffers[name]=await context.decodeAudioData(bytes.buffer);
  }
  function unlock(){
    if(!context){
      if(!window.AudioContext)return;
      context=new AudioContext();
      volume=context.createGain();
      volume.connect(context.destination);
      for(const name of ['theme','effects'])load(name).catch(()=>{
        const toggle=name==='theme'?music:effects;
        toggle.disabled=true;toggle.checked=false;
      });
    }
    if(context.state==='suspended')context.resume();
  }
  function cue(key){
    const [at,duration,level]=clips[key],source=context.createBufferSource(),gain=context.createGain();
    source.buffer=buffers.effects;
    const now=context.currentTime;
    gain.gain.setValueAtTime(0,now);
    gain.gain.linearRampToValueAtTime(level,now+.03);
    gain.gain.setValueAtTime(level,now+duration-.11);
    gain.gain.linearRampToValueAtTime(0,now+duration);
    source.connect(gain).connect(context.destination);
    playingEffects.add(source);
    source.onended=()=>playingEffects.delete(source);
    source.start(now,at,duration);
  }
  function tick(frame,p,playing,speed){
    if(!context)return;
    const audible=playing&&!document.hidden;
    if(audible&&music.checked&&buffers.theme){
      if(!theme){
        theme=context.createBufferSource();theme.buffer=buffers.theme;
        theme.loop=true;theme.connect(volume);
        start=context.currentTime;
        theme.start(start,offset);
      }
      const level=document.getElementById('speak').getAttribute('aria-pressed')==='true'?.09:.24;
      if(volume.gain.value!==level)volume.gain.value=level;
    }else if(theme){
      offset=(offset+context.currentTime-start)%theme.buffer.duration;
      theme.stop();theme=null;
    }
    if(!audible||!effects.checked||speed>2){
      for(const source of playingEffects)source.stop();
      playingEffects.clear();
      return;
    }
    const row=frame.row;
    if(!row||!buffers.effects)return;
    const phase=Math.floor(p*4),key=row.day+'/'+phase;
    if(key===last)return;
    last=key;
    const event=frame.shot?.kind||row.scenes?.[0]?.kind;
    if(phase===2&&(row.battle||event==='attack'))cue('clash');
    else if(phase===1&&event==='garage')cue('horn');
    else if(phase===1&&row.departures?.train&&event!=='flight')cue('train');
    else if(phase===1&&row.decisions.some(d=>d.built||d.timber))cue('hammer');
    else if(phase===3&&['games','arrival','birth','era','festival','flight','friends','airport','well'].includes(event))cue('bell');
    else if((!window.islandClock.monthly||phase===0)&&['Rain','Showers','Flood'].includes(row.forecast?.[window.islandClock.season(row.day,p)]))cue('rain');
  }
  music.onchange=effects.onchange=unlock;
  document.addEventListener('visibilitychange',()=>{if(document.hidden)tick({},0,false,1);});
  return {unlock,tick};
};
