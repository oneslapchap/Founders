/* Vignettes share the island's instanced geometry and deterministic playhead. */
window.createChronicle = ({routes,box,ball,rock,pole,pine,roof,flag,hut,tree,camps,teams,ramp,lerp,lot})=>{
  const {sin,cos,PI}=Math,wood=0x9d5732,cream=0xffefcd,gold=0xffc23a,grey=0x586579;
  const isles=[[-106,76],[106,76],[0,100]];
  function voyage(k,p){
    const sail=ramp(p,.18,.72);
    return lerp([1,73.4],isles[k].map((n,i)=>i?n-1.6:n*.86),sail);
  }
  function district(c,k){
    const [x,z]=camps[k],dir=k===1?-1:1;
    const [u,v]=isles[k];
    if(c.explored){
      pole(0x9bebdf,u,-.96,v,9.2,.39,7.3);
      pole(0xffd88f,u,-.63,v,8.3,.51,6.6);
      pole(0xa6c954,u,-.24,v,7.1,.48,5.4);
      tree(u-1.8,v-.63,.84,3);tree(u+1.6,v-1,.69,4);
      if(c.colony){hut(u,v,k,'house');railJetty(u,v);}
    }
    const tx=x-dir*2.35,tz=z+1;
    if(c.faith){
      box(0xe4cf9f,tx,.22,tz,2,.44,1.8);
      for(const i of [-1,1])for(const j of [-1,1])pole(cream,tx+.62*i,1,tz+.6*j,.21,1.44);
      for(let j=0;j<2;j++)roof(j?gold:teams[k],tx,1.92+j*.49,tz,2.38-j*.66,.93,2.15-j*.64);
      ball(gold,tx,2.97,tz,.39);
    }
    if(c.era>=1){
      const mx=x+dir*2.6,mz=z-1.62;
      box(cream,mx,.84,mz,1.31,1.68,1.38);roof(teams[k],mx,2,mz,1.7,.92,1.71);
      if(c.era>=3)for(let i=0;i<2;i++){
        pole(0xad5335,mx+i*.48,2,mz-.22,.39,3.8-i);
        pole(cream,mx+i*.48,3.63-i*.5,mz-.22,.41,.13);
      }
    }
    for(let i=0;i<c.wall*3;i++){
      const dz=z-3+i*.72;
      box(0x868a86,x+dir*3.85,.56,dz,.48,1.15,.71);
      box(0xb7b19c,x+dir*3.85,1.26,dz,.55,.3,.38);
    }
    for(let i=0;i<c.ruins.length;i++){
      const [rx,rz]=lot(k,c.buildings.length+i);
      for(let j=0;j<6;j++)rock(j%2?grey:wood,rx+.55*cos(j),.25,rz+.52*sin(j),.76,.45+.25*sin(j*4));
    }
  }
  function railJetty(x,z){
    for(let i=0;i<5;i++)box(wood,x+i*.38,.1,z+1.48,.33,.15,.93);
  }
  function engine(x,z,k,tower,t,p){
    const dir=k===1?-1:1;
    box(wood,x,.46,z,1.82,.33,1.08);
    for(const i of [-1,1])for(const j of [-1,1]){
      pole(0x50352a,x+.62*i,.33,z+.58*j,.63,.24,.63,0,0,PI/2);
      box(gold,x+.62*i,.33,z+.72*j,.13,.48,.06,0,0,t);
    }
    if(tower){
      for(const i of [-1,1])for(const j of [-1,1])box(wood,x+.68*i,1.63,z+.43*j,.15,2.55,.14);
      for(let i=0;i<6;i++)box(0xd2914b,x,1.05+i*.29,z+.47,1.43,.17,.13);
      box(teams[k],x,2.88,z,1.68,.46,1.31);roof(0x653936,x,3.35,z,1.85,.6,1.58);
    }else{
      box(wood,x,1.07,z,.29,1.35,.76);
      const a=dir*(1.12-2*ramp(p,.46,.54));
      box(0xcf8a46,x-.36*sin(a),1.32+.36*cos(a),z,.17,2.35,.21,0,a);
      ball(wood,x-1.52*sin(a),1.32+1.52*cos(a),z,.56,.3,.52);
    }
  }
  function effects(w,p,t){
    const list=p>.72&&w.nextCamps||w.camps||[];
    const siege=w.battle?.siege;
    list.forEach((c,k)=>{
      if(c.era==null)return;
      const [x,z]=camps[k],dir=k===1?-1:1;
      if(c.occupation)flag(x+dir*1.35,z-1,c.occupation.owner,t);
      const mx=x+dir*2.6;
      if(c.era>=2)for(let j=0;j<4;j++){
        const a=t*1.32+j*PI/2;
        box(cream,mx+.67*cos(a),1.6+.67*sin(a),z-.84,1.26,.24,.14,0,a);
        ball(wood,mx,1.6,z-.71,.27);
      }
      if(c.era>=3)for(let j=0;j<6;j++){
        const f=(t*.35+j/6)%1;
        rock(0xe7e2d4,mx+f,4+f*1.85,z-1.8,.51*(1-f)+.14);
      }
      if(c.explored)flag(isles[k][0]+1.6,isles[k][1]+.3,k,t);
      for(let i=0;i<c.wolves;i++){
        const u=x+dir*(1.4+sin(t*.75+i)),v=z+5.9+i*.83;
        ball(0x526279,u,.49,v,1.23,.57,.53);
        rock(grey,u+.52,.74,v,.67);rock(cream,u+.79,.69,v+.09,.33,.21,.24);
        for(const s of [-1,1]){
          pine(grey,u+.48,.99,v+s*.17,.21,.4);
          ball(0x231e2b,u+.69,.82,v+.18*s,.079);
          for(const j of [-1,1])box(grey,u+.37*j,.23,v+.12*s,.13,.43,.12,0,.4*sin(9*t)*s*j);
        }
        box(grey,u-.68,.67,v,.63,.17,.15,0,-.52);
      }
      if(siege?.attacker!==k){
        if(c.tower)engine(x+dir*3,z+2,k,true,0,0);
        if(c.catapult)engine(x+dir*3,z+3.45,k,false,0,0);
      }
    });
    if(siege){
      const k=siege.attacker,[dx,dz]=camps[siege.defender],d=dx>0?1:-1;
      const u=dx-d*5.2,v=dz+1.7;
      if(siege.tower)engine(u-3*d*(1-ramp(p,.32,.7)),v,k,true,t,p);
      if(siege.catapult){
        engine(u-2.6*d,v-1.65,k,false,0,p);
        const f=ramp(p,.53,.73);
        if(f<1)rock(grey,u-2.6*d+f*4*d,2.25+3*sin(f*PI)-1.4*f,v-1.65,.53);
      }
      if(p>.7&&p<.92)for(let j=0;j<16;j++){
        const f=(p-.7)/.22;
        rock(j%2?0xa9a89a:0xdfb574,u+d+f*2*cos(j),1.2+sin(f*PI)*(j%4),v-1.62+f*sin(j)*2,.52*(1-f));
      }
    }
    for(const event of w.row?.scenes||[]){
      const k=event.team,[x,z]=camps[k],dir=k===1?-1:1;
      if(event.kind==='voyage'||event.kind==='cargo'){
        if(!w.camps[k].explored&&p<=.72&&p>.32){
          const [u,v]=isles[k];
          pole(0x9bebdf,u,-.96,v,9.2,.39,7.3);
          pole(0xffd88f,u,-.63,v,8.3,.51,6.6);
          pole(0xa6c954,u,-.24,v,7.1,.48,5.4);
          tree(u-1.8,v-.63,.84,3);tree(u+1.6,v-1,.69,4);
        }
        const [u,v]=voyage(k,event.kind==='cargo'?1-p:p);
        const y=-.51+.12*sin(2*t);
        rock(wood,u,y,v,3.2,.95,1.46);pole(wood,u,y+1.55,v,.11,3.1);
        for(let i=0;i<8;i++)box(i%2?cream:teams[k],u-.76+i*.21,y+1.73,v+.23*sin(i*.43),.22,1.96,.07);
        box(teams[k],u+.33,y+3,v,.65,.31,.06);
        for(let j=0;j<7;j++)ball(0xd8fff4,u+cos(j+t)*1.44,-.7,v+.62*sin(j),.44,.07,.29);
      }
      if(event.kind==='atomic'){
        const f=ramp(p,.16,.85),size=sin(PI*f);
        if(p<.16)ball(grey,x,1+12*(1-ramp(p,0,.16)),z,.45,.9,.45);
        if(size>0){
          ball(0xffcd61,x,1,z,10*size,6*size,10*size);
          for(let j=0;j<32;j++){
            const a=j*PI/16,r=12*f;
            ball(cream,x+cos(a)*r,.3,z+sin(a)*r,2*size,.52*size,2*size);
            const h=12*f*(j+1)/32,spread=j<24?1:4;
            rock(j<12?0xff833d:grey,x+cos(j*4)*spread*size,h,z+sin(j*4)*spread*size,5*size);
          }
        }
      }
      if(event.kind==='tsunami'){
        const f=ramp(p,.17,.84);
        for(let i=0;i<26;i++){
          const h=(2.6+.41*sin(t+i))*sin(PI*f),v=68+(z-71)*f+.56*sin(i*.64);
          ball(0x51cfe0,x-6+i*.46,h*.36-.28,v,1.63,h*1.35+.3,2.98);
          ball(0xe6ffff,x-6+i*.46,h-.21,v-.62,.92,.75,1.16);
        }
      }
      if(event.kind==='eruption'){
        const u=k===2?0:x;
        for(let i=0;i<58;i++){
          const f=(t*.54+i*.129)%1;
          const h=sin(PI*f)*5+3*(1-f);
          rock(i%4===0?0x604949:i%2?0xff6532:0xffc851,u+cos(i*13)*f*6,h,z-10+f*(7+sin(i)*5),.18+.28*(i%3));
        }
      }
      if(event.kind==='festival'||event.kind==='revolution'){
        for(let j=0;j<27;j++){
          const f=(t*.23+.167*j)%1;
          if(event.kind==='festival'){
            const u=x+sin(j*3.5)*3+f,v=z+cos(j)*2;
            ball(j%3?0xff8436:gold,u,1+6*f,v,.33,.45,.33);
            pole(wood,u,.81+6*f,v,.2,.11);
          }else box(j%2?gold:teams[k],x+sin(j)*2,4*f,z+cos(j+t),.22,.19,.04,t,j);
        }
      }
      if(event.kind==='trial'||event.kind==='escape'){
        for(let i=0;i<7;i++)box(wood,x-1+i*.33,1,z+1.68,.12,2,.12,0,event.kind==='escape'?p*i*.32:0);
        box(wood,x,2,z+1.68,2.32,.19,.21);
      }
    }
  }
  function aim(w,p,active,poses){
    const s=w.shot;
    if(!s)return null;
    const [x,z]=camps[s.team]||[0,0],dir=s.team===1?-1:1;
    const index=active.findIndex(a=>a.id===s.actor);
    const pt=index>=0?poses[index].pt:[x,z];
    const trip=['flight','train'].includes(s.kind)&&routes.transit(w,s.kind,p);
    if(trip)return [trip.pose[0],trip.pose[1]-trip.y*1.4,2.4];
    switch(s.kind){
      case 'battle':return [0,3,w.battle.units.flat().length>20?1.9:2.55];
      case 'siege':return [x+dir*4.4,z+1,2.13];
      case 'cargo':return [...voyage(s.team,1-p),2.52];
      case 'voyage':return [...voyage(s.team,p),2.52];
      case 'well':return [0,-1.7,3.3];
      case 'pack':case 'wolves':case 'hunt':return [x+dir,z+5.2,3.32];
      case 'eruption':return [x,z-5,1.7];
      case 'tsunami':return [x,z+5,1.56];
      case 'era':return [x+dir*2,z-1,2.7];
      case 'temple':case 'festival':return [x-dir*1.5,z+1,2.91];
      case 'revolution':case 'escape':case 'trial':return [x,z+1,3.2];
      case 'arrival':case 'games':case 'birth':return [x,z+1,3.02];
      case 'founders':return [0,-14,.45];
      case 'atomic':return [x,z-5,1.65];
      default:return [...pt,s.kind==='close'?2.05:3.26];
    }
  }
  return {district,effects,aim};
};
