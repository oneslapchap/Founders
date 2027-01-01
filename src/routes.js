/* Shared coordinates for the atlas, travellers and 3D infrastructure. */
window.islandLayout=(()=>{
  const scale=Math.sqrt(5), camps=[[-18,1],[18,1],[0,-16]];
  const coast=t=>1+.045*Math.sin(t*7)+.035*Math.cos(t*11)+.018*Math.sin(t*19);
  const river=(k,z)=>k===2?[z,-9+Math.sin(z*.6)*.6]:[(k?1:-1)*(10+Math.sin(z*.42)*1.1),z];
  const station=k=>[camps[k][0],k===2?-12:9], airport=k=>[camps[k][0],k===2?-23:-13];
  function path(k,c,i){
    const [x,z]=camps[k],d=k?1:-1;
    if(i===1)return [[x,z],k===2?[6,-15]:[21*d,13]];
    if(i===2)return [[x,z],k===2?[-6,-16]:[28*d,1]];
    const [u,v]=river(k,c.crossing?(k===2?0:1):6);
    return [[x,z],...[1,-1].map(s=>k===2?[u,v-s*1.6]:[u+d*s*1.6,v]),[0,-1]];
  }
  return {scale,camps,coast,river,station,airport,path};
})();
window.createRoutes=({box,ball,pole,rock,roof,teams,lerp,ramp,mist,glint})=>{
  const {camps,river,station,airport,path}=islandLayout;
  const {atan2,cos,sin,PI}=Math,wood=0x87523b,steel=0x36485b,cream=0xffecc0;
  function strip(a,b,w,y,h,color){
    const dx=b[0]-a[0],dz=b[1]-a[1];
    box(color,(a[0]+b[0])/2,y,(a[1]+b[1])/2,w,h,Math.hypot(dx,dz)+.04,atan2(dx,dz));
  }
  function along(points,f){
    const lengths=points.slice(1).map(([x,z],i)=>Math.hypot(x-points[i][0],z-points[i][1]));
    let distance=f*lengths.reduce((a,b)=>a+b,0);
    for(let i=0;i<lengths.length;i++){
      const n=lengths[i];
      if(distance<=n||i===lengths.length-1){
        const a=points[i],b=points[i+1];
        return [...lerp(a,b,n?distance/n:0),atan2(b[0]-a[0],b[1]-a[1])];
      }
      distance-=n;
    }
  }
  for(let k=0;k<3;k++){
    const len=k===2?10:29;
    for(let j=-len;j<len;j++){
      const a=river(k,j),b=river(k,j+1);
      strip(a,b,2.25,.014,.025,0xe3c77a);
      strip(a,b,1.72,.035,.025,0x3ebcd1);
      pole(0x3ebcd1,a[0],.035,a[1],1.73,.024);
      if(j%2)box(0xa6eced,a[0],.06,a[1],.32,.014,.075);
    }
    const [x,z]=river(k,6);
    for(let n=-2;n<=2;n++)rock(0x9ca293,x+(k===2?0:n*.43),.075,z+(k===2?n*.43:0),.48,.21,.46);
  }
  function district(c,k){
    const [x,z]=camps[k];
    for(let i=0;i<c.roads;i++){
      const pts=path(k,c,i);
      for(let j=1;j<pts.length;j++){
        if(!i&&j===2)continue;
        strip(pts[j-1],pts[j],1.22,.04,.055,c.garage?0x797875:0xd9a962);
      }
    }
    if(c.crossing){
      const [,a,b]=path(k,c,0);
      strip(a,b,1.62,.12,.17,wood);
      for(let i=0;i<10;i++){
        const [u,v]=lerp(a,b,i/9);
        box(0xe4aa67,u,.23,v,.32,.08,1.55,k===2?PI/2:0);
        if(i%3===0)for(const d of [-.78,.78])pole(wood,u+(k===2?d:0),.37,v+(k===2?0:d),.15,.84);
      }
    }
    for(const [i,built] of [c.stable,c.garage].entries())if(built){
      const u=x+5*(k===0?-1:1),v=z+2.6-i*5;
      box(i?steel:wood,u,.68,v,2.4,1.36,1.75);
      roof(i?teams[k]:cream,u,1.68,v,2.78,.84,2.1);
      box(0x332332,u,.59,v+.88,1.45,1.18,.06);
    }
    if(c.station){
      const [u,v]=station(k);
      box(cream,u,.76,v-1.6,3,1.52,1.6);roof(teams[k],u,1.68,v-1.6,3.8,.73,2.5);
      ball(steel,u,1,v-.75,.7,.7,.08);ball(cream,u,1,v-.7,.58,.58,.06);
      if(c.rail){
        const a=[u,v],b=[0,9];
        strip(a,b,1.48,.11,.14,0x847b71);
        for(let i=0;i<36;i++){
          const [rx,rz]=lerp(a,b,i/36);
          box(wood,rx,.2,rz,.21,.07,1.2,k===2?PI/2:0);
        }
        for(const d of [-.38,.38]){
          const offset=([x,z])=>k===2?[x+d,z]:[x,z+d];
          strip(offset(a),offset(b),.085,.27,.09,steel);
        }
      }
    }
    if(c.airport){
      const [u,v]=airport(k);
      box(steel,u,.04,v,11,.08,2.3);
      for(let j=-5;j<=5;j++)box(cream,u+j,.09,v,.62,.025,.12);
      box(cream,u,.83,v-2.6,4.2,1.66,1.9);box(teams[k],u,1.75,v-2.6,4.6,.24,2.3);
      pole(cream,u+3,1.5,v-2.6,.8,3);pole(steel,u+3,3,v-2.6,1.65,.96);
      pole(teams[k],u+3,3.54,v-2.6,1.9,.18);
    }
  }
  function vehicle(kind,k,x,z,yaw,t,y=0){
    const color=teams[k];
    function part(fn,c,u,h,v,w,b,d){
      fn(c,x+u*cos(yaw)+v*sin(yaw),y+h,z+v*cos(yaw)-u*sin(yaw),w,b,d,yaw);
    }
    if(kind==='flight'){
      part(ball,cream,0,.58,0,.99,1,4.7);
      part(ball,steel,0,.69,1.52,.8,.58,1.19);
      part(box,color,0,.54,0,5.4,.15,1);
      part(box,color,0,.75,-1.82,2,.13,.55);
      part(box,color,0,1.08,-1.85,.14,1.18,.59);
      for(const d of [-1,1])part(ball,steel,d*1.41,.32,.16,.5,.49,1.44);
    }else if(kind==='horse'){
      part(ball,wood,0,.8,0,.83,.8,1.68);
      part(ball,wood,0,1.34,.63,.54,1.08,.62);
      part(ball,cream,0,1.52,.95,.48,.41,.58);
      part(ball,steel,0,1.54,.41,.3,.92,.35);
      for(const d of [-1,1])for(const i of [-1,1])
        part(box,wood,d*.21,.38,i*.49+d*i*.18*sin(t*16),.15,.76,.16);
    }else{
      const train=kind==='train';
      part(box,color,0,.64,0,1.29,.62,2.17);
      part(box,steel,0,1.06,-.3,1.13,train?1:.48,1.16);
      part(box,cream,0,train?1.6:1.32,-.3,1.27,.13,1.28);
      if(train)part(pole,steel,0,1.29,.72,.44,.98,.44);
      for(const d of [-1,1])for(const i of [-1,1])part(ball,steel,d*.62,.32,i*.68,.29,.58,.58);
    }
  }
  function transit(w,kind,p){
    const pair=w.row?.departures?.[kind];
    if(!pair)return;
    const [a,b]=pair,air=kind==='flight',f=ramp(p,.12,.9);
    const points=air?[airport(a),airport(b)]:[station(a),[0,9],station(b)];
    return {a,points,f,pose:along(points,f),y:air?.13+6*sin(PI*f):.31};
  }
  function effects(w,p,t){
    for(const kind of ['train','flight']){
      const trip=transit(w,kind,p);
      if(!trip)continue;
      const {a,pose,points,f,y}=trip;
      vehicle(kind,a,...pose,t,y);
      if(kind==='flight'&&y>1){
        for(const d of [-1,1]){
          const u=d*2.58*cos(pose[2]),v=-d*2.58*sin(pose[2]);
          glint(d>0?0xff4a36:0x68ff8f,pose[0]+u,y+.63,pose[1]+v,.14+.05*sin(t*9));
          for(let j=1;j<=16;j++){
            const prior=transit(w,kind,p-j*.006);
            if(prior.y<1)break;
            mist(0xe4f8ff,prior.pose[0]+u,prior.y+.51,prior.pose[1]+v,.2*(1-j/17),.16,.52,pose[2]);
          }
        }
      }else if(kind==='train'){
        for(let i=0;i<8;i++){
          const age=(t*.77+i/8)%1;
          const [x,z,r]=transit(w,kind,p-age*.105).pose;
          mist(0xfff7dc,x+.72*sin(r)+age*.6,2.1+age*2.2,z+.72*cos(r),.17+.77*sin(PI*age));
        }
      }
      if(kind==='train')for(let j=1;j<=2;j++){
        if(f<j*.068)continue;
        const [x,z,r]=along(points,f-j*.068);
        box(wood,x,.92,z,1.23,1.07,2.08,r);box(cream,x,1.51,z,1.34,.17,2.19,r);
      }
    }
  }
  return {path,along,district,vehicle,effects,transit};
};
