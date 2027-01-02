/* Crumb Island • Local canvas renderer. Drawing and hit testing never change the simulation. */
(() => {
  'use strict';
  const {width:W,height:H,x:X,y:Y,originalY}=window.islandMap;
  const ink='#272237', night='#1c293c', ivory='#fff9df', gold='#ffcf54', brown='#784032';
  const teams=[
    ['#88233a','#d83237','#f45442','#ff9061','#ffbc75'],
    ['#273775','#2555b9','#338ff0','#61c5ff','#b3f2ff'],
    ['#794127','#c4711b','#f4ac22','#ffce46','#fff493']
  ];
  const clamp=(n,lo,hi)=>Math.max(lo,Math.min(hi,n));
  const wave=(s)=>Math.sin(Math.PI*2*s);
  const surface=(width=W,height=H)=>Object.assign(document.createElement('canvas'),{width,height});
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

  // Fox, rabbit, panda, kitten and bear. Coats stay with the villager
  // through migration, while scarves show the current settlement.
  const coats=[
    ['#c45332','#ff913d','#ffbf62'],
    ['#d7aeb7','#fff2e3','#ffffff'],
    ['#596074','#f4e3cf','#fffcef'],
    ['#7c6288','#b499bd','#e4cbe0'],
    ['#945032','#cb834d','#fdb966']
  ];
  function character(c,id,step,blink,action,team) {
    const r=rect(c), p=teams[team], kind=(id-1)%coats.length;
    const [shade,fur,light]=coats[kind],cream='#fff3d4',pink='#ff9298';
    const lo=+(step===1),hi=+(step===2);
    // Fluffy tail and little hopping paws.
    oval(r,-9,-6-hi,5,4,ink);oval(r,-9,-6-hi,4,3,fur);
    oval(r,-11,-7-hi,2,2,cream);
    for(const dir of [-1,1]){
      const up=dir<0?lo:hi;
      oval(r,dir*(4+up),-2-up,3,2,ink);
      oval(r,dir*(4+up),-2-up,2,1,shade);
    }
    oval(r,0,-7,8,5,ink);oval(r,0,-7,7,4,fur);oval(r,1,-6,4,3,cream);
    r(-11,-11-hi,7,4,ink);r(-10,-10-hi,6,2,p[2]);
    for(const dir of [-1,1]){
      const x=dir*7;
      oval(r,x,-6-lo,2,2,ink);oval(r,x,-6-lo,1,1,light);
      if(kind===1){
        const u=dir*(5+hi);
        oval(r,u,-23+lo,4,7,ink);oval(r,u,-23+lo,3,6,fur);
        oval(r,u,-23+lo,1,4,pink);
      }else if(kind===0||kind===3){
        for(let j=0;j<10;j++){
          const a=dir*(9-Math.floor(j/3)),w=1+Math.floor(j/2);
          r(a-w,j-27+lo,2*w+1,1,ink);
          if(j>0)r(a-w+1,j-27+lo,2*w-1,1,fur);
          if(j>3)r(a-w+2,j-27+lo,2*w-3,1,pink);
        }
      }else{
        oval(r,x,-22,5,5,ink);oval(r,x,-22,4,4,shade);oval(r,x,-22,2,2,pink);
      }
    }
    oval(r,0,-10,9,4,ink);oval(r,0,-10,8,3,p[1]);
    r(-6,-9,12,2,p[2]);r(-4,-9,6,1,p[3]);
    r(1,-8,4,4,ink);r(2,-8,2,3,gold);r(2,-8,1,1,ivory);
    // Stepped cheeks, soft cream muzzle, tiny reflected highlights.
    oval(r,0,-16,11,8,ink);oval(r,0,-16,10,7,shade);
    oval(r,0,-17,10,6,fur);oval(r,-2,-21,5,1,light);
    oval(r,1,-13,8,3,cream);
    if(kind===0){
      oval(r,-6,-14,3,3,cream);oval(r,7,-14,3,3,cream);
      r(-1,-22,3,3,cream);r(0,-19,1,3,cream);
    }
    if(kind===3)for(const u of [-3,0,3])r(u,-22,2,u?3:4,shade);
    for(const x of [-4,5]){
      if(kind===2)oval(r,x,-16,4,4,shade);
      r(x+(x<0?-4:1),-14,3,2,pink);
      r(x-1,-16,3,1,ink);
      if(!blink){
        r(x-1,-18,3,4,ink);r(x,-15,1,1,'#774448');
        r(x-1,-18,2,1,ivory);r(x-1,-17,1,1,ivory);
      }
    }
    r(0,-15,2,1,kind===1?'#bd586a':ink);
    r(0,-14,1,1,ink);r(-2,-13,2,1,ink);r(1,-13,2,1,ink);
    if(kind===1||kind===3){
      star(r,-7,-21,p[2]);r(-7,-21,2,2,gold);
    }
    if(action)item(r,action,10,-7-lo);
  }

  function item(r,action,x,y) {
    if(action==='chop'){
      r(x-6,y-3,13,7,ink);r(x-5,y-2,10,5,brown);r(x-5,y-2,10,1,'#e7954c');
      oval(r,x+4,y,2,2,'#ffcb7a');r(x+4,y,1,1,brown);
    } else if(action==='farm') {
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

  function grave(c) {
    const r=rect(c);
    r(-9,-16,18,16,ink);r(-6,-19,12,4,ink);r(-7,-15,14,14,'#738098');
    r(-5,-17,10,14,'#bcc3c5');r(-1,-15,2,10,'#656371');r(-4,-12,8,2,'#656371');
    r(-11,-3,22,4,ink);r(-10,-3,20,2,'#ada5a2');
    r(6,-6,2,5,'#50893f');r(5,-7,4,2,'#ff7462');r(6,-8,2,4,gold);
  }

  // The new well grows from foundation stones to a roofed stone cistern.
  function well(c,ratio,s) {
    c.save();c.translate(X(320),Y(304));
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
    c.save();c.translate(X(320)-320,Y(304)-304);
    plate(r,273,315,94,29,night);
    c.textAlign='center';c.textBaseline='middle';c.font='700 13px DM,Arial,sans-serif';
    c.fillStyle=ivory;c.fillText('Well  '+Math.round(ratio*100)+'%',320,326);
    r(281,335,78,4,'#515770');r(281,335,Math.round(ratio*78),4,'#69ecd1');c.restore();
  }
  function scenery(land,barren,camps) {
    const a=surface(),c=a.getContext('2d');
    c.drawImage(land,0,0);
    const r=rect(c);
    for(const [x,y,i] of [[133,138,0],[507,138,1]]) {
      for(let k=0;k<23;k++){
        const px=X(x)+(i?-k:k),py=Y(y)+Math.round(.31*k);
        r(px,py-2,1,6,'#ad693a55');r(px,py-2,1,5,barren?'#dcad66':'#eec584');
        if(k%5===1) r(px,py-1,2,1,'#ffecb88e');
      }
      c.save();c.translate(X(x),Y(y));window.paintVillage(c,i,camps?.[i].cabins||0,barren);c.restore();
    }
    c.save();c.translate(X(320),Y(188));window.paintMarket(c,barren);c.restore();
    return a;
  }

  // Mirror the two villages around the market. All routes start and end at
  // the same doorstep so seeking needs no simulation or previous frame.
  const teamOf=a=>a.team??(a.id-1)%2;
  const direction=i=>i===1?-1:1;
  const basePoint=(i,x,y)=>i===2?[320+(x-133)*.55,y+109]:[mirror(direction(i),x),y];
  const mirror=(dir,x)=>320+(x-320)*dir;
  const grove=[[87,184],[66,176],[105,192],[77,200],[52,193]];
  function resources(r,camps,day,seconds){
    if(!camps)return;
    camps.forEach((camp,i)=>{
      const xOf=x=>X(basePoint(i,x,0)[0]);
      const offset=i===2?109:0;
      stock(r,xOf(130),Y(offset+(i===2?152:95)),camp,seconds);
      for(const [j,[u,v]] of grove.entries()){
        const y=Y(v+(i===2?75:0));
        const x=xOf(u), wait=camp.trees[j]-day;
        oval(r,x+2,y,10,3,'#33472754');
        r(x-4,y-6,9,7,'#4e3431');r(x-3,y-5,6,5,'#996039');
        if(wait>0){
          oval(r,x,y-6,4,2,'#683b29');oval(r,x,y-6,3,1,'#f9c87a');
          if(wait===1){r(x,y-11,1,6,'#245640');r(x-3,y-11,3,2,'#499044');r(x+1,y-12,3,2,'#b4e456');}
          continue;
        }
        r(x-2,y-14,5,14,brown);r(x-2,y-12,2,11,'#cc8143');
        for(let tier=0;tier<3;tier++){
          const base=y-7-tier*6, w=11-tier*2;
          for(let h=0;h<=w;h++){
            const span=w-h;
            r(x-span,base-h,2*span+1,1,'#18483c');
            if(h&&span){r(x-span+1,base-h,2*span-1,1,'#1d7555');r(x-span+1,base-h,span,1,'#4da64e');}
          }
          r(x-3,base-w+4,3,1,'#add857');
        }
      }
      if(camp.post){
        const x=xOf(173),y=Y(115+offset);
        oval(r,x,y,14,3,'#3f332d66');
        for(const v of [-7,5]){r(x+v,y-25,4,26,ink);r(x+v+1,y-23,2,23,'#c58148');}
        for(let j=0;j<12;j++){r(x-6+j,y-3-j,3,2,brown);r(x+5-j,y-3-j,3,2,brown);}
        r(x-11,y-22,23,7,ink);r(x-10,y-21,21,4,'#de9451');
        for(let j=0;j<10;j++){r(x-12+j,y-24-j,j*-2+25,1,ink);r(x-11+j,y-24-j,22-j*2,1,teams[i][j%3?2:1]);}
        r(x,y-42,2,10,brown);r(x+2,y-42,9,5,teams[i][2]);r(x+3,y-41,3,2,ivory);
        star(r,x,y-23+Math.round(Math.sin(seconds*2)),gold);
      }
    });
  }
  function home(id,team){
    if(team===2)return [288+(id%5)*15,271+(id%3)*5];
    const row=(id-1)>>1;
    return [mirror(direction(team),228-row%4*36),170+row%4*11+Math.floor(row/4)%3*8];
  }
  function along(points,t){
    const lengths=[];
    let total=0;
    for(let i=1;i<points.length;i++){
      const [x,y]=points[i-1];
      total+=Math.hypot(points[i][0]-x,points[i][1]-y);
      lengths.push(total);
    }
    const distance=t*total;
    const i=lengths.findIndex(n=>n>=distance);
    const [x,y]=points[i], dx=points[i+1][0]-x, dy=points[i+1][1]-y;
    const f=(distance-(lengths[i-1]||0))/(Math.hypot(dx,dy)||1);
    return {x:x+dx*f,y:y+dy*f,flip:dx<0};
  }
  function locate(a,state,phase,featured){
    const team=teamOf(a),dir=direction(team),start=home(a.id,team);
    const teamAt=id=>teamOf(state.agents[id-1]||a);
    const base={a,featured,x:X(start[0]),y:Y(start[1]),flip:dir<0};
    if(!a.alive||!phase||!a.action)return base;
    const local=(x,y)=>[mirror(dir,x),y];
    const lane=(a.id*7+state.day*3)%15;
    const road=[local(254,166+lane),local(290,207+lane)];
    let route=[start,...road], object, success=true;
    switch(a.action){
      case 'house':case 'townhouse':case 'bakery':case 'workshop':case 'clinic':case 'school': {
        const [x,y]=window.lotPosition(team,a.lot??state.camps[team].buildings.length);
        object=[window.islandMap.original(x),originalY(y)];
        route=[start,[object[0]-dir*8,object[1]+7]];
        success=a.lot!=null;
        break;
      }
      case 'claim':
        object=sites[a.site].slice();
        route.push([object[0]-dir*11,object[1]+4]);break;
      case 'trade':case 'offer':case 'truce':case 'alliance':
        object=[320,190];route.push(local(307,204));break;
      case 'bridge':
        object=[510,238];route.push([450,186],[494,235]);break;
      case 'tame':case 'granary':case 'research':
        object=basePoint(team,130,team===2?152:95);
        route=[start,[object[0]+15,object[1]+8]];break;
      case 'migrate':case 'settle':
        object=basePoint(a.nextTeam,133,138);
        route.push([object[0],object[1]+15]);break;
      case 'chop': {
        const [u,v]=grove[a.tree??0];
        object=basePoint(team,u,v-8);
        if(team===2){object[1]-=34;route=[start,[object[0]+15,object[1]+8]];break;}
        route=[start,local(210,205),local(136,206),local(u+9,v+2)];
        success=a.tree!=null;
        break;
      }
      case 'cabin':
      case 'post':
        object=a.action==='post'?basePoint(team,173,107):basePoint(team,state.camps[team].cabins?159:107,165);
        route=[start,local(200,153),[object[0]+dir*15,object[1]+10]];
        break;
      case 'rest': return base;
      case 'guard':
        object=local(254,191);route=[start,local(241,195)];break;
      case 'attack': {
        const victim=state.agents[a.target-1];
        // Opposing attackers meet at the market. Other targets defend at their job.
        if(victim.action==='attack'){
          object=local(326,200);route.push(local(314,205));
        }else{
          const pos=locate(victim,state,.52,false),u=window.islandMap.original(pos.x);
          object=[u,originalY(pos.y-10)];route.push([u-dir*11,originalY(pos.y+2)]);
        }
        success=a.damage>0;
        break;
      }
      case 'build':
        object=local(311,300);
        route.push(local(318,241),local(302,268),local(303,304+lane/3));
        break;
      case 'farm': {
        if(team===2){object=[370,320];route=[start,[355,315]];break;}
        const outer=(state.day+Math.floor((a.id-1)/2))%2===0;
        const campX=X(team===0?133:507);
        object=[window.islandMap.original(campX+dir*(outer?-54:54)),originalY(Y(138)+(outer?10:27))];
        route=[start,local(206,162),local(182,166),local(164,150),[object[0]+dir*9,object[1]+5]];
        break;
      }
      case 'wait':
        route.push(local(314,232),local(292,260),local(300+lane,266+lane));
        break;
      default: {
        // The target may be away working. Deliver or collect at their pantry.
        const donor=state.agents.find(b=>a.outcome==='fed by '+b.name);
        const dest=teamAt(a.action==='ask'?(donor?.id||a.parents[0]||a.id):(a.target||a.id));
        object=basePoint(dest,146,187);
        if(dest===2){route.push([322,284]);break;}
        if(team!==dest)route.push(local(350,211+lane),local(388,174+lane),local(428,192));
        else route=[start,local(232,152),local(262,180),local(224,211)];
        const visitor=state.agents.some(b=>b.id<a.id && b.alive &&
          ['give','steal','raid'].includes(b.action) && teamAt(b.target)===dest);
        route.push([mirror(direction(dest),visitor?137:155),190+lane/3]);
        success=/^(gave |stole |fed by )/.test(a.outcome)||a.loot>0;
      }
    }
    const arrival=.36+lane*.004, departure=.63+lane*.003;
    const working=phase>=arrival&&phase<departure, returning=phase>=departure;
    const t=returning?(1-phase)/(1-departure):Math.min(1,phase/arrival);
    if(object)object=[X(object[0]),Y(object[1])];
    if(returning && (a.action==='settle'||a.action==='migrate')){
      route=[home(a.id,a.nextTeam),route[route.length-1]];
    }
    const pos=along(route.map(([x,y])=>[X(x),Y(y)]),t);
    const work=clamp((phase-arrival)/(departure-arrival),0,1);
    const flip=working&&object?object[0]<pos.x:pos.flip!==returning;
    const carrying=a.action==='give'?work===0:
      a.action==='farm'?work>.5&&a.harvest>0:
      ['house','townhouse','bakery','workshop','clinic','school','cabin','post','build','guard','granary','research','bridge','claim','migrate','settle','tame','truce','alliance'].includes(a.action)?false:
      a.action==='attack'?a.loot&&returning:success&&returning;
    return {...base,x:Math.round(pos.x),y:Math.round(pos.y),flip,walk:!working,
      working,object,work,success,held:carrying?(a.action==='ask'?'give':a.action):null};
  }

  function pantry(r,x){
    oval(r,x,191,13,3,'#49362d55');
    r(x-10,178,21,14,ink);
    for(let j=0;j<3;j++){
      r(x-9,179+j*4,19,3,'#bc693e');r(x-8,179+j*4,17,1,'#ffb960');
    }
    r(x-8,175,16,5,brown);r(x-7,176,14,3,gold);
    for(let i=-5;i<6;i+=4)r(x+i,176,2,2,ivory);
    r(x-2,182,5,5,ink);r(x-1,183,3,3,gold);
  }
  function interact(r,q,harvest,bob){
    if(!q.working||!q.object)return;
    const [x,y]=q.object, verb=q.a.action;
    const f=q.work*4%1;
    const dir=q.flip?-1:1;
    if(['trade','offer','truce','alliance','tame','claim','migrate','settle'].includes(verb)){
      star(r,q.x,q.y-26-Math.round(f*6),gold);
    }else if(verb==='attack'){
      const hand=q.x+dir*7, lift=Math.sin(f*Math.PI);
      for(let j=0;j<13;j++){
        const px=hand+dir*Math.round(j*lift),py=q.y-11-Math.round(j*(1-lift));
        r(px-1,py-1,4,4,ink);r(px,py,2,2,j<3?gold:ivory);
      }
      if(lift>.85) star(r,x,y,q.success?'#ff6439':'#8de6ff');
    }else if(verb==='guard'){
      for(let j=0;j<14;j++){
        const span=Math.min(6,14-j);
        r(x-span,y-10+j,span*2+1,1,ink);
        if(j&&span>1)r(x-span+1,y-10+j,span*2-1,1,teams[teamOf(q.a)][2]);
      }
      r(x-1,y-9,3,10,ivory);r(x-4,y-6,9,2,ivory);
    }else if(['chop','house','townhouse','bakery','workshop','clinic','school','build','post','cabin','farm','granary','research','bridge'].includes(verb)){
      // Swing around a fixed grip. The working edge is also the particle origin.
      const angle=Math.PI*(.53-.37*Math.sin(f*Math.PI))+(verb==='farm' ? .17 : 0);
      const dx=dir*Math.sin(angle),dy=-Math.cos(angle);
      const handX=q.x+dir*8,handY=q.y-7-bob;
      const reach=verb==='farm'?13:11;
      const u=Math.round(handX+reach*dx),v=Math.round(handY+reach*dy);
      // Paint the whole silhouette before filling the wood and steel.
      for(const outline of [1,0]){
        for(let j=0;j<=reach;j++){
          const a=Math.round(handX+j*dx),b=Math.round(handY+j*dy);
          r(a-outline,b-outline,2*outline+1,2*outline+1,outline?ink:'#da8851');
        }
        for(let j=-4;j<=4;j++){
          const a=u+Math.round(j*dy),b=v-Math.round(j*dx);
          const size=(verb==='chop'&&j>0?2:verb==='farm'?0:1)+outline;
          r(a-size,b-size,size*2+1,size*2+1,outline?ink:j<0?ivory:'#9db6c0');
        }
      }
      oval(r,handX,handY,2,2,ink);oval(r,handX,handY,1,1,ivory);
      if(f<.28){
        const t=f/.28;
        for(let i=-1;i<=1;i++)r(handX+dir*(reach+Math.round(i*t*8)),
          handY-Math.round(10*Math.sin(t*Math.PI))+i*3,2,2,verb==='build'?ivory:harvest?gold:'#b97641');
      }
    }else if(q.success){
      const t=verb==='give'?q.work:1-q.work;
      const px=Math.round(q.x+(x-q.x)*t);
      const py=Math.round(q.y-10+(y-q.y)*t-22*Math.sin(t*Math.PI));
      oval(r,px,py,6,4,brown);oval(r,px,py-1,5,3,gold);r(px-3,py-3,5,1,ivory);
    }else{
      for(let i=-4;i<=4;i++)for(const d of [-1,1])r(x+i,y-25+d*i,2,2,'#bf3343');
    }
  }

  function stock(r,x,y,camp,t){
    if(camp.granary){
      oval(r,x,y,17,4,'#42332766');
      r(x-12,y-19,25,20,ink);r(x-10,y-17,21,17,'#e69644');
      for(let i=-9;i<11;i+=5)r(x+i,y-19,2,19,brown);
      for(let i=0;i<10;i++){
        r(x-15+i,y-17-i,31-i*2,2,brown);
        r(x-14+i,y-17-i,29-i*2,1,i%3?gold:'#d58139');
      }
      r(x-5,y-10,11,11,brown);r(x-4,y-8,9,8,ink);
      r(x-4,y-Math.ceil(camp.grain/2),9,Math.ceil(camp.grain/2),gold);
    }
    for(let i=0;i<camp.herd;i++){
      const u=x+Math.round(3*Math.sin(t+i))+(i%3)*16-16,v=y+13+Math.floor(i/3)*11;
      oval(r,u,v,8,2,'#48343044');
      r(u-5,v-8,11,9,ink);r(u-3,v-3,6,4,'#679344');
      r(u-5,v-7,12,5,ivory);r(u-3,v-7,4,3,brown);
      r(u+3,v-9,6,7,ink);r(u+4,v-8,4,6,ivory);
      r(u+6,v-7,1,1,ink);r(u+5,v-4,5,2,'#f78a73');
    }
  }
  const sites={fields:[370,320],forest:[424,112],ford:[497,231]};
  function flags(r,land,t){
    if(!land)return;
    for(const [name,owner] of Object.entries(land)){
      const [u,v]=sites[name],x=X(u),y=Y(v);
      oval(r,x,y,6,2,'#40373758');
      r(x-1,y-20,2,21,brown);r(x-1,y-20,1,18,'#ffdea2');
      r(x-2,y-22,4,4,ink);r(x-1,y-21,2,2,gold);
      for(let k=0;k<12;k++){
        const v=y-19+Math.round(Math.sin(k/3+t*2));
        r(x+k,v,1,9,ink);r(x+k,v+1,1,7,owner==null?'#fff5cd':teams[owner][2]);
        if(k===3||k===4)r(x+k,v+2,1,4,ivory);
      }
    }
  }
  function footbridge(r){
    const x=X(510);
    for(let j=0;j<20;j++){
      const u=x-20+2*j,y=Y(235)-Math.round(4*Math.sin(j/6));
      r(u,y,2,11,brown);r(u,y,2,8,j%2?'#f8bc6d':'#d18a44');
      for(const b of [0,10]){
        r(u,y+b-5,2,2,brown);
        if(j%4===0)r(u,y+b-7,3,8,brown);
      }
    }
  }
  function forecast(c,r,day,t){
    const season=window.islandClock.monthly?window.islandClock.season(day):Math.floor((day-1)/10)%4;
    if(!season)return;
    r(0,0,W,H,['','#ff902215','#8b657921','#c4f6ff42'][season]);
    if((window.islandClock.monthly?window.islandClock.year(day):day)%10<4)return;
    for(let j=0;j<180;j++){
      const x=Math.floor((j*373+t*11+6*Math.sin(t+j))%W);
      const y=Math.floor((j*181+t*[0,13,156,22][season])%H);
      if(season===1)r(x,H-y,2,1,'#ffec9b99');
      if(season===2){r(x,y,1,4,'#b4e4ff99');r(x-1,y+4,1,2,'#d7faff88');}
      if(season===3)r(x,y,j%2+1,2,'#ffffffcd');
    }
  }
  function ambience(c,s) {
    const r=rect(c);
    // Pairs of swallows and tiny drifting butterflies.
    for(let i=0;i<4;i++) {
      const x=Math.floor((s*12+101+15*i)%(W+70))-38;
      const y=Math.round(36+7*Math.abs(i-2)+3*Math.sin(s*1.6+i));
      const d=Math.round(1.5*Math.sin(s*6+i));
      r(x,y+1,3,1,'#2c354771');r(x,y,3,1,ivory);
      r(x-2,y-d,2,1,ivory);r(x+3,y-d,2,1,ivory);
    }
    for(const [u,v] of [[92,125],[245,230],[555,183],[376,288],[294,163]]) {
      const x=Math.round(X(u)+13*wave(s*.13+u*.026)),y=Math.round(Y(v)+7*wave(s*.26+v*.74));
      const d=Math.round(1.6*wave(s*2.7+u*.17));
      r(x,y,1,2,brown);r(x-2,y+d,2,2,ivory);r(x+1,y+d,2,2,gold);
    }
    for(let i=0;i<28;i++) {
      const x=(i*181)%W;
      const y=i%2 ? H-15+i%14 : i%14;
      const w=Math.round(3+3*Math.sin(s*3+i*8));
      if(w>1)r(x,y,w,1,'#f8ffed97');
    }
  }

  window.createDuo=function createDuo(canvas) {
    const c=canvas.getContext('2d'), r=rect(c), worlds=[], terrain=[];
    const sprites=new Map();
    const mini=document.getElementById('overview').getContext('2d');
    const chart=surface(384,225), map=chart.getContext('2d');
    let chartKey=-1;
    let hits=[];
    const startZoom=.66/window.islandMap.scale,minZoom=640/W,maxZoom=9;
    const indicator=document.getElementById('magnification');
    let shownZoom;
    const limit=z=>clamp(z,minZoom,maxZoom);
    const view={left:(W-640/startZoom)/2,top:(H-400/startZoom)/2,zoom:startZoom};
    function move(left,top,zoom){
      view.zoom=limit(zoom);
      const w=640/view.zoom,h=400/view.zoom;
      view.left=clamp(left,0,W-w);
      view.top=h>H?(H-h)/2:clamp(top,0,H-h);
    }
    function sprite(id,step,blink,action,team=(id-1)%2) {
      const key=[id%coats.length,step,+blink,action,team].join(':');
      if(!sprites.has(key)) {
        const s=surface(32,32),ctx=s.getContext('2d');
        ctx.translate(16,30);character(ctx,id,step,blink,action,team);
        sprites.set(key,s);
      }
      return sprites.get(key);
    }
    function draw(state,phase=0,seconds=0,selectedID=null,follow=0,showLabels=true) {
      const dry=!!state.dry;
      const progress=clamp((phase-.44)/.16,0,1);
      const ratio=clamp(state.well+(state.builders||0)*progress/state.needed,0,1);
      const agents=state.agents;
      const camps=phase>.61?state.nextCamps:state.camps;
      const barren=dry&&state.well<1, key=+dry+Number(barren)+3*(camps?.[0].cabins||0)+9*(camps?.[1].cabins||0);
      if(!terrain[+dry]) {
        terrain[+dry]=surface();
        window.paintIsland(terrain[+dry].getContext('2d'),dry);
      }
      if(!worlds[key]){
        // Retain only the current composite at the larger terrain resolution.
        worlds.length=0;
        worlds[key]=scenery(terrain[+dry],barren,camps);
      }
      c.save();c.imageSmoothingEnabled=false;
      const visible=agents.filter(a=>a.alive||!state.calendar||state.done-a.died<=3||a.id===selectedID);
      const small=visible.filter(a=>a.alive).length<=6;
      const positions=visible.map(a=>locate(a,state,phase,(a.alive&&small)||a.id<=2||a.id===selectedID||a.id===follow));
      const focus=positions.find(q=>q.a.id===follow&&q.a.alive);
      if(focus)move(focus.x-320/view.zoom,focus.y-14-200/view.zoom,view.zoom);
      if(shownZoom!==view.zoom){
        shownZoom=view.zoom;
        indicator.textContent=Number(shownZoom.toFixed(2))+'×';
      }
      const {zoom,left,top}=view;
      c.fillStyle='#15558a';c.fillRect(0,0,640,400);
      c.scale(zoom,zoom);c.translate(-left,-top);
      if(top<0){
        // Reflect the outer strip of open water when the full map fits onscreen.
        c.save();c.scale(1,-1);
        c.drawImage(worlds[key],0,0,W,-top,0,0,W,-top);
        c.drawImage(worlds[key],0,H+top,W,-top,0,-H+top,W,-top);
        c.restore();
      }
      c.drawImage(worlds[key],0,0);well(c,ratio,seconds);
      if(showLabels&&zoom<1.6)wellLabel(c,ratio);
      for(const q of positions){
        if(q.a.action==='farm'&&q.a.harvest&&q.work>.5){
          const [x,y]=q.object;
          for(let j=0;j<4;j++){
            r(x-11,y-8+j*3,21,3,'#995334');
            r(x-10,y-8+j*3,20,1,'#d27a3c');
          }
        }
      }
      c.save();c.translate(0,Y(187)-187);pantry(r,X(146));pantry(r,X(494));c.restore();
      if(camps?.[2]){
        c.save();c.translate(X(320),Y(247));c.scale(.7,.7);window.paintVillage(c,2,camps[2].cabins,barren);c.restore();
      }
      camps?.forEach((camp,i)=>{
        if(camp.buildings?.length)window.paintDistrict(c,i,camp.buildings);
      });
      resources(r,camps,state.day,seconds);
      flags(r,phase>.61?state.nextLand:state.land,seconds);
      if((phase>.61?state.nextBridges:state.bridges)?.length)footbridge(r);
      window.paintCoast(r,seconds,barren);
      ambience(c,seconds);
      hits=[];
      const labels=[];
      positions.sort((a,b)=>a.featured-b.featured||a.y-b.y);
      for(const q of positions) {
        const {a,x,y,featured,walk,flip}=q, id=a.id, selected=selectedID===id;
        const isDead=a.alive===false;
        const clock=seconds+id*.243;
        const step=walk?1+((clock*7|0)%2):0;
        const blink=(clock*1.03%3.4)<.13;
        const bob=isDead?0:q.working&&q.object?Math.round(3*wave(q.work*4)):Math.round(walk?.5+1.5*Math.abs(wave(clock*1.75)):1+wave(clock*1.1));
        const child=a.age<(state.adult_age||10);
        const scale=child ? .75 : 1;
        const w=Math.round(10*scale);
        const h=isDead?21:Math.round(30*scale);
        oval(r,x+1,y,w+1,featured?4:2,'#29243855');
        if(selected){
          oval(r,x,y,w+4,5,gold);oval(r,x,y,w+2,3,'#87633c');
        }
        c.save();c.translate(x,y-bob);c.scale(flip?-1:1,1);
        if(featured||!isDead) {
          if(isDead) grave(c);
          else {
            const size=32*scale;
            c.drawImage(sprite(id,step,blink,q.held,teamOf(a)),-size/2,-30*scale,size,size);
          }
          if(showLabels&&featured)labels.push({x,y:y-h-bob-7,id,selected,name:a.name,blue:teamOf(a),isDead});
        }
        else {r(-1,-5,2,6,'#77747a');r(-2,-4,4,2,'#77747a');}
        c.restore();
        interact(r,q,a.harvest,bob);
        if(!isDead&&a.hp!=null){
          const hp=phase>.55?a.nextHp:a.hp;
          if(hp<4){
            r(x-10,y+3,20,4,ink);r(x-9,y+4,Math.round(hp*4.5),2,hp<2?'#ff6545':gold);
            if(!hp)star(r,x,y-h-2,gold);
          }
        }
        hits.push({x,y,w:w+3,h:h+4,id});
      }
      if(camps)forecast(c,r,phase?state.day:state.done||1,seconds);
      c.restore();
      for(const h of hits){
        h.x=(h.x-left)*zoom;h.y=(h.y-top)*zoom;h.w*=zoom;h.h*=zoom;
      }
      c.save();
      c.textAlign='center';c.textBaseline='middle';c.font='700 12px DM,Arial,sans-serif';
      const occupied=[];
      for(const l of labels){
        const {id,selected,blue,isDead}=l;
        const x=Math.round((l.x-left)*zoom);
        const t=l.name||'#'+id, w=Math.ceil(c.measureText(t).width/2)+11;
        let y=Math.round((l.y+7-top)*zoom)-5;
        if(x<0||x>640||y<0||y>400)continue;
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
      if(chartKey!==key){
        map.imageSmoothingQuality='high';
        map.drawImage(worlds[key],0,0,384,225);
        chartKey=key;
      }
      mini.drawImage(chart,0,0);
      mini.fillStyle='#06173066';mini.fillRect(0,0,384,225);
      const sx=384/W,sy=225/H;
      const box=[left*sx,Math.max(0,top*sy),640*sx/zoom,Math.min(225,400*sy/zoom)];
      mini.drawImage(chart,...box,...box);
      mini.strokeStyle=ivory;mini.lineWidth=3;mini.strokeRect(...box);
      for(const q of positions)if(q.a.alive){
        mini.fillStyle=teams[teamOf(q.a)][2];mini.fillRect(q.x*sx-3,q.y*sy-3,6,6);
      }
    }
    draw.closeUp=()=>{view.zoom=5;};
    draw.pan=(dx,dy)=>move(view.left+dx/view.zoom,view.top+dy/view.zoom,view.zoom);
    draw.zoom=(factor,x=320,y=200)=>{
      const next=limit(view.zoom*factor);
      const delta=1/view.zoom-1/next;
      move(view.left+x*delta,view.top+y*delta,next);
    };
    draw.center=()=>move((W-640/startZoom)/2,(H-400/startZoom)/2,startZoom);
    draw.goto=(u,v)=>move(W*u-320/view.zoom,H*v-200/view.zoom,view.zoom);
    draw.hit=(x,y)=>{
      for(let i=hits.length-1;i>=0;i--) {
        const a=hits[i]; if(Math.abs(x-a.x)<=a.w&&y<=a.y+2&&y>=a.y-a.h)return a.id;
      }
      return null;
    };
    draw.avatar=(ctx,id,team)=>{
      const {width:w,height:h}=ctx.canvas;
      ctx.save();ctx.imageSmoothingEnabled=false;ctx.clearRect(0,0,w,h);
      if(id%2===0){ctx.translate(w,0);ctx.scale(-1,1);}
      ctx.drawImage(sprite(id,0,false,null,team),1,1,30,30,0,0,w,h);
      ctx.restore();
    };
    return draw;
  };
})();
