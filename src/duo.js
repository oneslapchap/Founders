/* Crumb Island • Local canvas renderer. Drawing and hit testing never change the simulation. */
(() => {
  'use strict';
  const ink='#272237', night='#1c293c', ivory='#fff9df', gold='#ffcf54', brown='#784032';
  const teams=[
    ['#88233a','#d83237','#f45442','#ff9061','#ffbc75'],
    ['#273775','#2555b9','#338ff0','#61c5ff','#b3f2ff']
  ];
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const wave=(s)=>Math.sin(Math.PI*2*s);
  const surface=(width=640,height=400)=>Object.assign(document.createElement('canvas'),{width,height});
  const rect=(c)=>(x,y,w,h,t)=>{ c.fillStyle=t; c.fillRect(x,y,w,h); };
  function oval(r,x,y,w,h,t) {
    for(let i=-h;i<=h;i++) {
      const m=Math.floor(w*Math.sqrt(1-(i/(h+.35))**2));
      r(x-m,y+i,2*m+1,1,t);
    }
  }
  function star(r,x,y,t) {
    r(x-1,y-2,2,5,t);r(x-2,y-1,4,3,t);r(x-1,y-1,2,2,ivory);
  }

  // Pip has a feathered cap and a scarf. Bea wears a star on her blue hat.
  // Local origin is halfway between their feet. Draw facing right, mirror at blit.
  function character(c,id,step,blink,action) {
    const r=rect(c), blue=(id-1)%2, p=teams[blue];
    const skin=blue?'#db8959':'#ffbb86', cheek=blue?'#a75238':'#dc6451';
    const light=blue?'#ffb675':'#ffdc9c', shade=blue?'#a95435':'#d8764f';
    const hair=blue?'#e78229':'#75332c', root=blue?'#913f27':'#482234';
    const gloss=blue?'#ffce57':'#b65632';
    const lo=step===1?1:0, hi=step===2?1:0;
    // Little boots, satchel and waving scarf.
    r(-5-lo,-4-lo,4,4,ink); r(1+hi,-4-hi,5,4,ink);
    r(-4-lo,-3-lo,2,2,brown); r(2+hi,-3-hi,3,2,brown);
    r(3+hi,-3-hi,1,1,'#eca85a');
    r(-8,-9,4,6,ink);r(-7,-8,3,4,brown);r(-7,-8,2,1,'#ecaa51');
    r(-11,-9-hi,9,3,ink);r(-10,-8-hi,7,3,ink);r(-10,-8-hi,7,1,p[2]);
    r(-9,-7-hi,6,1,p[1]);r(-10,-8-hi,1,1,p[4]);
    r(-5,-10,11,8,ink);r(-6,-8,13,5,ink);
    r(-4,-9,9,6,p[1]);r(-1,-9,6,6,p[2]);r(3,-7,2,3,p[3]);
    r(0,-8,2,5,ivory);r(0,-5,2,2,gold);
    r(-7+hi,-7-lo,4,4,ink);r(-6+hi,-6-lo,2,2,skin);
    r(5-hi,-7-lo,4,4,ink);r(6-hi,-6-lo,2,2,skin);
    // Locks of hair along the cheeks and around the ears.
    if(blue) {
      oval(r,-7,-13,4,5,ink);oval(r,7,-13,3,5,ink);
      oval(r,-7,-13,3,4,hair);oval(r,7,-13,2,4,hair);
      r(-9,-14,1,4,gloss);r(-8,-10,3,2,root);r(-7,-8,2,1,ink);
      r(7,-11,2,2,root);
    }
    oval(r,0,-14,9,7,ink);oval(r,0,-15,8,6,root);
    r(-6,-17,14,7,ink);r(-5,-10,12,2,ink);r(-3,-8,8,1,ink);
    r(-6,-17,13,6,skin);r(-4,-11,10,2,skin);r(-3,-9,8,1,shade);
    r(-6,-15,2,5,shade);r(-2,-14,8,3,light);r(-3,-16,10,2,shade);
    r(-7,-13,2,2,skin);r(-6,-13,1,1,cheek);
    r(-7,-19,14,3,hair);r(-7,-18,4,4,root);r(-7,-17,2,5,hair);
    r(-6,-17,3,2,hair);r(-6,-17,2,1,gloss);r(-4,-18,3,3,hair);
    r(-1,-17,4,1,root);r(4,-18,3,3,hair);r(5,-16,2,2,root);
    r(0,-10,3,1,cheek);r(1,-10,1,1,brown);
    r(-4,-11,2,1,cheek);r(5,-11,2,1,cheek);
    for(const eye of [-2,4]) {
      r(eye,-13,2,1,ink);
      if(!blink){r(eye,-14,2,3,ink);r(eye,-14,1,1,'#fffbe9');}
    }
    if(!blue) {
      oval(r,-1,-20,9,5,ink);oval(r,-1,-20,8,4,p[1]);
      r(-8,-22,13,4,p[2]);r(-6,-23,10,2,p[2]);r(-5,-24,7,1,p[3]);
      r(-7,-22,4,1,p[3]);r(-6,-23,3,1,p[4]);r(4,-21,2,4,p[0]);
      r(-10,-20,19,3,ink);r(-9,-20,17,2,p[0]);r(-9,-19,6,1,p[2]);
      r(-3,-20,14,3,ink);r(-2,-20,12,2,p[2]);r(-1,-20,9,1,p[3]);
      r(-7,-20,3,3,ink);r(-7,-20,2,2,gold);
      // Golden feather.
      r(-11,-26,4,4,ink);r(-9,-24,4,4,ink);r(-10,-25,2,3,gold);
      r(-9,-23,2,2,'#ee811e');r(-8,-23,2,2,gold);r(-10,-25,2,1,ivory);
      r(-8,-6,5,1,p[4]);r(-3,-8,6,1,p[3]);
    } else {
      r(-8,-22,15,4,ink);r(-6,-24,11,4,ink);r(-7,-26,9,3,ink);
      r(-10,-27,8,4,ink);r(-11,-26,4,4,ink);
      r(-8,-25,6,2,p[2]);r(-10,-25,3,2,p[1]);r(-8,-26,5,1,p[3]);
      r(-5,-23,9,3,p[2]);r(-7,-21,13,3,p[2]);r(-6,-21,3,2,p[3]);
      r(-4,-23,2,2,p[3]);r(2,-22,2,2,p[1]);r(-7,-20,13,1,p[0]);
      r(-11,-19,21,3,ink);r(-10,-19,19,2,p[1]);r(-9,-19,11,1,p[3]);
      r(8,-18,3,1,p[2]);r(-10,-19,2,1,p[4]);
      star(r,-4,-20,gold);r(-11,-24,2,2,gold);
      r(-5,-8,4,1,p[3]);r(-1,-8,2,2,gold);
    }
    if(action) item(r,action,10,-8-lo);
  }

  function item(r,action,x,y) {
    if(action==='farm') {
      r(x-3,y-2,4,6,brown);r(x-2,y-4,4,4,brown);r(x,y-5,3,3,brown);
      r(x-2,y+2,1,2,gold);
      for(let i=0;i<3;i++) {
        r(x-3+i,y-i*2,3,2,'#f3a229');r(x-3+i,y-i*2,1,1,ivory);
        r(x+i,y-i*2-1,2,2,gold);r(x+i,y-i*2-1,1,1,ivory);
      }
    } else if(action==='build') {
      r(x-2,y-5,3,9,ink);r(x-1,y-4,1,7,'#db7741');
      r(x-4,y-6,7,4,ink);r(x-3,y-5,5,2,'#a5bacd');r(x-3,y-5,4,1,ivory);
    } else if(action==='give') {
      oval(r,x,y+1,4,3,brown);oval(r,x,y+1,3,2,'#f09733');
      r(x-2,y,4,1,gold);r(x-1,y,1,1,ivory);r(x+1,y-1,1,1,ivory);
      r(x-2,y-5,5,2,'#ed3555');r(x-2,y-6,2,1,'#fa6381');
      r(x+1,y-6,2,1,'#fa6381');r(x-1,y-3,3,1,'#c9244d');r(x,y-2,1,1,'#c9244d');
    } else if(action==='steal'||action==='raid') {
      r(x-2,y-5,5,3,ink);oval(r,x,y,4,4,ink);oval(r,x,y,3,3,'#905140');
      r(x-2,y-4,5,1,gold);r(x-1,y-1,2,3,gold);r(x-2,y,4,1,gold);
    }
  }

  function little(c,id,step) {
    const r=rect(c),p=teams[(id-1)%2];
    r(-3,-3-step,2,3,ink);r(1,-4+step,2,3,ink);
    r(-4,-8,8,6,ink);r(-3,-7,6,4,p[2]);r(-2,-7,1,3,p[4]);
    r(-4,-12,8,7,ink);r(-3,-10,6,4,id%3?'#ffc68b':'#d8865c');
    r(1,-9,1,2,ink);r(-3,-10,2,3,brown);
    r(-4,-13,7,3,ink);r(-3,-13,5,2,p[2]);r(-4,-11,9,1,p[1]);
    r(-1,-13,2,1,p[4]);
  }

  function grave(c) {
    const r=rect(c);
    r(-9,-16,18,16,ink);r(-6,-19,12,4,ink);r(-7,-15,14,14,'#738098');
    r(-5,-17,10,14,'#bcc3c5');r(-1,-15,2,10,'#656371');r(-4,-12,8,2,'#656371');
    r(-11,-3,22,4,ink);r(-10,-3,20,2,'#ada5a2');
    r(6,-6,2,5,'#50893f');r(5,-7,4,2,'#ff7462');r(6,-8,2,4,gold);
  }

  // The new well grows from foundation stones to a roofed stone cistern.
  function well(c,ratio,s) {
    c.save();c.translate(320,304);
    const r=rect(c);
    oval(r,3,0,30,7,'#5443344d');oval(r,1,0,24,5,'#59433389');
    oval(r,0,-1,20,6,'#654638');oval(r,0,-1,15,4,'#352932');
    const height=ratio>=1?12:Math.floor(10*ratio);
    for(let row=0; row<Math.max(1,Math.ceil(height/4)); row++) {
      for(let j=0;j<7;j++){
        const x=-19+j*6, y=-3-row*4+Math.round(4*Math.sin(j*Math.PI/6));
        r(x,y,6,5,'#56444b');r(x+1,y,5,4,j<4?'#b9a694':'#947e77');
        r(x+1,y,4,1,'#e1c4a0');
      }
    }
    const y=-height-1;
    oval(r,0,y,20,6,'#664947');oval(r,0,y-1,19,6,'#e2c6a9');
    oval(r,0,y-1,15,4,'#573d39');
    if(ratio>=1){
      oval(r,0,y,14,3,'#17a7ce');oval(r,0,y,11,2,'#53dfeb');
      r(-7+(Math.sin(s*3)*3|0),y,6,1,ivory);
    }
    for(const x of [-18,14]) {
      const top=ratio>=.5?-31:-16;
      r(x,top,5,-top-1,brown);r(x+1,top+1,2,-top-2,'#d78946');
      r(x+1,top+1,1,-top-2,'#ffd582');
    }
    if(ratio>=.5) {
      r(-18,-28,37,4,brown);r(-17,-27,34,1,'#e2954c');
      r(-1,-25,2,9,brown);r(-5,-19,10,7,ink);r(-4,-18,8,5,'#bc7544');
      r(-4,-17,8,1,'#f6b669');r(-3,-17,1,4,'#ed934b');
    }
    if(ratio>=1) {
      for(let i=12;i>=0;i--) {
        const w=24-i;
        r(-w,-29-i,w*2+1,2,ink);
        r(-w+1,-29-i,w*2-1,1,i%3?'#159581':'#10635f');
        r(-w+1,-29-i,w,1,i%3?'#36c1aa':'#139583');
        r(-w+1,-29-i,2,1,'#83deac');
      }
      r(-12,-42,25,2,'#105f58');r(-11,-42,20,1,'#80e2b9');
      star(r,-24,-27+(Math.sin(s*3)*3|0),gold);star(r,22,-40+(Math.cos(s*3)*3|0),gold);
    } else {
      for(let j=0;j<3;j++) {
        r(-29+2*j,-3-3*j,12,3,brown);r(-28+2*j,-3-3*j,10,2,'#d08042');
        r(-28+2*j,-3-3*j,2,2,'#ffd489');
      }
      for(let j=0;j<4;j++) {
        const x=18+6*(j%2), y=-3-4*(j>>1);
        r(x,y,6,5,'#674d47');r(x+1,y,5,4,'#bba79b');r(x+1,y,4,1,'#f4e3ba');
      }
    }
    c.restore();
  }

  // Tiny stepped corners keep the labels legible against either season.
  function plate(r,x,y,w,h,t) {
    r(x+3,y,w-6,h,t);r(x+1,y+1,w-2,h-2,t);r(x,y+3,w,h-6,t);
  }
  function wellLabel(c,ratio) {
    const r=rect(c);
    plate(r,273,315,94,29,night);
    c.textAlign='center';c.textBaseline='middle';c.font='700 13px DM,Arial,sans-serif';
    c.fillStyle=ivory;c.fillText('Well  '+Math.round(ratio*100)+'%',320,326);
    r(281,335,78,4,'#515770');r(281,335,Math.round(ratio*78),4,'#69ecd1');
  }
  function scenery(land,barren) {
    const a=surface(),c=a.getContext('2d');
    c.drawImage(land,0,0);
    const r=rect(c);
    for(const [x,y,i] of [[133,138,0],[507,138,1]]) {
      for(let k=0;k<23;k++){
        const px=x+(i?-k:k),py=y+Math.round(.31*k);
        r(px,py-2,1,6,'#ad693a55');r(px,py-2,1,5,barren?'#dcad66':'#eec584');
        if(k%5===1) r(px,py-1,2,1,'#ffecb88e');
      }
      c.save();c.translate(x,y);window.paintVillage(c,i,0,barren);c.restore();
    }
    // Both households face the same drought rule in this experiment.
    // Reuse the bare field tiles from the left settlement on the right, too.
    if(barren) {
      c.drawImage(a,67,141,24,16,549,141,24,16);
      c.drawImage(a,175,158,24,16,441,158,24,16);
    }
    c.save();c.translate(320,188);window.paintMarket(c,barren);c.restore();
    return a;
  }

  function home(id) {
    if(id===1) return [228,170];
    if(id===2) return [412,170];
    const row=(id-1)>>1;
    const stride=1.618034*row;
    const a=stride*Math.PI*2;
    const m=Math.sqrt(.2+.8*((row*37)%61)/61);
    return [((id%2)?145:495)+m*81*Math.cos(a),154+m*51*Math.sin(a)];
  }
  function locate(a,agents,phase,featured) {
    const id=a.id, start=home(id), left=id%2===1, dir=left?1:-1;
    const moving=!!(a.alive && a.action);
    const p=moving ? clamp(.5-Math.cos(phase*Math.PI*2)*.6,0,1) : 0;
    let [x,y]=start, tx=x, ty=y;
    if(a.action==='build') {
      tx=featured?320-dir*56:320+dir*(32+id*13%51);
      ty=featured?306:274+id*17%77;
    } else if(a.action==='farm'){
      tx=featured?(left?144:496):x+dir*(id*31%65-32);
      ty=featured?210:160+id*21%40;
    } else if(a.action==='give'||a.action==='steal'||a.action==='raid'){
      const other=agents.find(b=>b.id===a.target);
      const meet=other && other.alive && other.target===id &&
        (other.action==='give'||other.action==='steal');
      if(meet && id<=2 && other.id<=2) {
        tx=320-dir*39;ty=222;
      } else {
        const dest=home(other?other.id:(left?2:1));
        tx=dest[0]-(featured?dir*65:0);
        ty=dest[1]+(featured?24:12);
      }
    }
    const arc=a.action==='farm'?16:a.action==='build'?0:20;
    x+=(tx-x)*p; y+=(ty-y)*p+arc*p*(1-p)*4;
    const flip=Math.abs(tx-start[0])<2 || !moving || p<.01 ? !left :
      (tx<start[0])!==(phase>.58);
    return {a,featured,x:Math.round(x),y:Math.round(y),p,flip};
  }

  function ambience(c,s) {
    const r=rect(c);
    // Pairs of swallows and tiny drifting butterflies.
    for(let i=0;i<4;i++) {
      const x=Math.floor((s*12+101+15*i)%710)-38;
      const y=Math.round(36+7*Math.abs(i-2)+3*Math.sin(s*1.6+i));
      const d=Math.round(1.5*Math.sin(s*6+i));
      r(x,y+1,3,1,'#2c354771');r(x,y,3,1,ivory);
      r(x-2,y-d,2,1,ivory);r(x+3,y-d,2,1,ivory);
    }
    for(const [u,v] of [[92,125],[245,230],[555,183],[376,288],[294,163]]) {
      const x=Math.round(u+13*wave(s*.13+u*.026)),y=Math.round(v+7*wave(s*.26+v*.74));
      const d=Math.round(1.6*wave(s*2.7+u*.17));
      r(x,y,1,2,brown);r(x-2,y+d,2,2,ivory);r(x+1,y+d,2,2,gold);
    }
    for(let i=0;i<28;i++) {
      const x=(i*181)%640;
      const y=i%2 ? 385+i%14 : i%14;
      const w=Math.round(3+3*Math.sin(s*3+i*8));
      if(w>1)r(x,y,w,1,'#f8ffed97');
    }
  }

  window.createDuo=function createDuo(canvas) {
    const c=canvas.getContext('2d'), r=rect(c), worlds=[], terrain=[];
    const sprites=new Map();
    let hits=[];
    function sprite(id,step,blink,action) {
      const key=[id%2,step,+blink,action].join(':');
      if(!sprites.has(key)) {
        const s=surface(32,32),ctx=s.getContext('2d');
        ctx.translate(16,30);character(ctx,id,step,blink,action);
        sprites.set(key,s);
      }
      return sprites.get(key);
    }
    function draw(state,phase=0,seconds=0,selectedID=null) {
      const dry=!!state.dry, ratio=clamp(state.well||0,0,1);
      const agents=state.agents, n=agents.length;
      const scale=n<=12?2:1.5;
      const barren=dry&&ratio<1, key=+dry+Number(barren);
      if(!terrain[+dry]) {
        terrain[+dry]=surface();
        window.paintIsland(terrain[+dry].getContext('2d'),dry);
      }
      if(!worlds[key]) worlds[key]=scenery(terrain[+dry],barren);
      c.save();c.imageSmoothingEnabled=false;
      c.drawImage(worlds[key],0,0);well(c,ratio,seconds);wellLabel(c,ratio);
      ambience(c,seconds);
      hits=[];
      const labels=[];
      const positions=agents.map(a=>locate(a,agents,phase,a.id<=2||a.id===selectedID));
      positions.sort((a,b)=>a.featured-b.featured||a.y-b.y);
      for(const q of positions) {
        const {a,x,y,featured,p,flip}=q, id=a.id, selected=selectedID===id;
        const isDead=a.alive===false;
        const clock=seconds+id*.243;
        const walk=p>0&&p<1, step=walk?1+((clock*7|0)%2):0;
        const blink=(clock*1.03%3.4)<.13;
        const bob=isDead?0:Math.round(walk?.5+1.5*Math.abs(wave(clock*1.75)):1+wave(clock*1.1));
        const w=featured?Math.round(10*scale):8;
        const h=featured?(isDead?21:Math.round(27*scale)):24;
        oval(r,x+1,y,w+1,featured?4:2,'#29243855');
        if(selected){
          oval(r,x,y,w+4,5,gold);oval(r,x,y,w+2,3,'#87633c');
        }
        c.save();c.translate(x,y-bob);c.scale(flip?-1:1,1);
        if(featured) {
          if(isDead) grave(c);
          else {
            const size=32*scale;
            c.drawImage(sprite(id,step,blink,a.action),-size/2,-30*scale,size,size);
          }
          labels.push({x,y:y-h-bob-7,id,selected,name:a.name,blue:(id-1)%2,isDead});
        } else if(!isDead) c.drawImage(sprite(id,step,blink,a.action),-13,-24,26,26);
        else {r(-1,-5,2,6,'#77747a');r(-2,-4,4,2,'#77747a');}
        c.restore();
        hits.push({x,y,w:w+3,h:h+4,id});
      }
      c.textAlign='center';c.textBaseline='middle';c.font='700 16px DM,Arial,sans-serif';
      const occupied=[];
      for(const l of labels){
        const {x,id,selected,blue,isDead}=l;
        const t=l.name||'#'+id, w=Math.ceil(c.measureText(t).width/2)+11;
        let y=l.y;
        while(occupied.some(o=>Math.abs(x-o.x)<w+o.w+4&&Math.abs(y-o.y)<26)) y-=27;
        occupied.push({x,y,w});
        const trim=isDead?'#bfb5b0':selected?gold:teams[blue][3];
        for(let i=0;i<6;i++) r(x-5+i,y-1+i,11-i*2,1,trim);
        plate(r,x-w-2,y-24,2*w+4,25,trim);
        plate(r,x-w,y-22,2*w,21,night);
        c.fillStyle=ivory;c.fillText(t,x,y-11);
        hits.push({x,y,w:w+2,h:25,id});
      }
      c.restore();
    }
    draw.hit=(x,y)=>{
      for(let i=hits.length-1;i>=0;i--) {
        const a=hits[i]; if(Math.abs(x-a.x)<=a.w&&y<=a.y+2&&y>=a.y-a.h)return a.id;
      }
      return null;
    };
    draw.avatar=(ctx,id)=>{
      const {width:w,height:h}=ctx.canvas;
      ctx.save();ctx.imageSmoothingEnabled=false;ctx.clearRect(0,0,w,h);
      if(id%2===0){ctx.translate(w,0);ctx.scale(-1,1);}
      ctx.drawImage(sprite(id,0,false,null),1,1,30,30,0,0,w,h);
      ctx.restore();
    };
    return draw;
  };
})();
