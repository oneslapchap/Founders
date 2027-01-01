/* All particle positions are functions of replay time, including after a seek. */
window.createEffects=({box,mist,ring,glint,camps})=>{
  const {sin,cos,PI}=Math;
  const bloom=[0xffe678,0xff867d,0x68f7ef,0xffb7e5];
  function burst(x,y,z,f,color){
    if(f<=0||f>=1)return;
    const r=2.2*(1-(1-f)**3);
    for(let i=0;i<24;i++){
      const a=i*2.4,h=1-2*(i+.5)/24,b=Math.sqrt(1-h*h);
      for(const trail of [1,.84]){
        const v=r*trail;
        glint(trail===1?color:0xfff5cc,x+v*b*cos(a),y+v*h-1.6*f*f,z+v*b*sin(a),.16*trail*(1-f));
      }
    }
  }
  function landscape(w,p,t,season,sky){
    for(let k=0;k<3;k++){
      const len=k===2?10:28;
      for(let i=0;i<len;i++){
        const f=(t*.42+i*.73)%1;
        const [x,z]=islandLayout.river(k,2*i-len+f*2);
        const size=.32*sin(PI*f);
        glint(0xbaffff,x,.077,z,k===2?size:.06,.017,k===2?.06:size);
      }
    }
    if(!w.row)return;
    if(['Rain','Showers','Flood'].includes(sky)){
      for(let i=0;i<38;i++){
        const f=(t*1.6+i*.77)%1;
        const [x,z]=islandLayout.river(i%2,26*sin(i*7));
        ring(0xc8faff,x+.36*sin(i),.08,z,f*.8,1,f*.8);
      }
    }else if(season===0||season===2){
      for(const [x,z] of camps.slice(0,w.camps?.length||0)){
        for(let i=0;i<20;i++){
          const f=(t*.26+i*.618)%1;
          const u=x+6*cos(i*7)+3*f+sin(i+3*t)*.44;
          const size=(season===0?.12:.21)*sin(PI*f);
          box(season===0?0xffcad9:i%2?0xd35721:0xffad25,u,4*(1-f),z+sin(i*13)*5,size,.026,size*.62,t+i,t*3,i);
        }
      }
    }else if(season===1){
      for(const [x,z] of camps.slice(0,w.camps?.length||0))for(let i=0;i<18;i++){
        const size=.105*(.5+.5*cos(t*3+i*37));
        glint(0xfffc86,x+sin(i*33)*5+sin(t+i),1+.8*sin(t*1.6+i),z+cos(i*17)*4,size);
      }
    }
    for(const event of w.row.scenes||[]){
      const [x,z]=camps[event.team]||[0,0];
      if(event.kind==='era'||event.kind==='festival'){
        for(let i=0;i<3;i++){
          const f=(p-.26-i*.16)*4;
          const u=x+(i-1)*3.2;
          if(f>-.36&&f<0)glint(0xfff5b5,u,4+f*10,z,.12,.58,.12);
          burst(u,4,z,f,bloom[(i+w.day)%4]);
        }
      }
    }
    if(w.row.finished&&p>.6){
      const f=(p-.6)*2.5;
      for(let i=0;i<20;i++){
        const h=sin(f*PI);
        glint(0x71e9ff,f*1.8*cos(i*5),.5+h*(1.4+sin(i)*.65),-1.7+f*1.8*sin(i*5),.14*h,.24*h,.14*h);
      }
    }
  }
  function actor(a,pose,p,t){
    const {pt:[x,z],ride,walk,facing,job,fight}=pose;
    if(ride||walk&&fight){
      for(let i=0;i<5;i++){
        const f=(t*1.8+i*.2)%1,d=.43+1.5*f;
        mist(0xffe8bd,x-d*sin(facing)+.27*cos(i*5),.16+.42*f,z-d*cos(facing)+.23*sin(i*5),.46*sin(f*PI));
      }
    }
    if(job==='attack'){
      const f=(t*2+a.id*.37)%1;
      for(let i=0;i<7;i++){
        const u=x+.65*sin(facing)+f*cos(i*7),v=z+.65*cos(facing)+f*sin(i*7);
        glint(i%2?0xffa430:0xffed94,u,.93+f*(1.1+sin(i))-.8*f*f,v,.07*(1-f),.23*(1-f),.07,0,i+t);
      }
    }
    if(a.built&&p>.58&&p<.84){
      const f=(p-.58)/.26;
      for(let i=0;i<9;i++){
        const angle=i*2.4,r=.45+1.2*f;
        mist(0xffebc6,x+r*cos(angle),.15+.6*f,z+r*sin(angle),.71*sin(f*PI));
        glint(0xffda73,x+r*cos(angle),.46+sin(f*PI)*(1.1+.65*cos(i)),z+r*sin(angle),.13*(1-f));
      }
    }
    if(job==='farm'||job==='chop'){
      for(let j=0;j<6;j++){
        const f=(t*1.8+j/6)%1;
        box(job==='farm'?0xffce29:0xc98638,x+f*cos(j*4),.26+4*f*(1-f),z+f*sin(j*4),.12,.17,.1,t*3,j);
      }
      if(job==='farm'&&a.harvest>0&&p>.52&&p<.7){
        const f=(p-.52)/.18;
        for(let i=0;i<Math.min(6,a.harvest);i++){
          glint(0xffee8c,x+.86*cos(i*4+f),.3+f*2,z+.86*sin(i*4+f),.14*sin(f*PI),.23*sin(f*PI),.1);
        }
      }
    }
  }
  return {landscape,actor};
};
