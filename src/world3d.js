/* Crumb Island. Orthographic WebGL scene driven solely by the replay clock. */
(() => {
  'use strict';
  window.createWorld = canvas => {
    const T=window.THREE, surface=document.createElement('canvas');
    const gl=surface.getContext('webgl2',{antialias:true,alpha:false});
    if(!gl){
      document.getElementById('orbit').hidden=true;
      return window.createDuo(canvas);
    }
    const renderer=new T.WebGLRenderer({canvas:surface,context:gl,antialias:true});
    canvas.before(surface);
    surface.className='terrain';
    const hud=canvas.getContext('2d'), mini=document.getElementById('overview').getContext('2d');
    const scene=new T.Scene(), camera=new T.OrthographicCamera(-24,24,15,-15,.1,410);
    const sin=Math.sin,cos=Math.cos,pi=Math.PI, clamp=(x,l=0,h=1)=>Math.min(h,Math.max(l,x));
    const teams=[0xeb503d,0x307adb,0xf5b62a], ink=0x332332, cream=0xffefcd, wood=0x9c5635;
    const css=c=>'#'+c.toString(16).padStart(6,'0');
    const {camps,scale:S,coast,station,airport}=islandLayout, side=a=>a.team??(a.id-1)%2;
    const lerp=(a,b,t)=>a.map((x,i)=>x+(b[i]-x)*t);
    function ramp(x,l,h){const y=clamp((x-l)/(h-l));return y*y*(3-2*y);}
    let seed=68;
    function random(){seed=seed*16807%2147483647;return seed/2147483647;}
    scene.background=new T.Color(0x41bacc);
    scene.add(new T.HemisphereLight(0xfff8ef,0xffddb5,1.67));
    const sun=new T.DirectionalLight(0xfff0cc,2.1);
    sun.position.set(-100,164,73);scene.add(sun);
    sun.castShadow=true;
    Object.assign(sun.shadow.camera,{left:-120,right:120,bottom:-120,top:120,near:1,far:400});
    sun.shadow.mapSize.set(2048,2048);sun.shadow.normalBias=.023;sun.shadow.bias=-.0002;
    renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
    // Geometry is shared by scenery, buildings, tools and articulated characters.
    const geo={box:new T.BoxGeometry(),ball:new T.SphereGeometry(.5,12,9),
      rock:new T.DodecahedronGeometry(.5),pole:new T.CylinderGeometry(.5,.5,1,10),
      pine:new T.ConeGeometry(.5,1,8),roof:new T.ConeGeometry(.707,1,4).rotateY(pi/4)};
    const mat=new T.MeshLambertMaterial(), temp=new T.Object3D(), color=new T.Color();
    geo.mist=geo.rock;
    geo.glint=geo.box;
    const ripple=new T.Shape();
    ripple.absarc(0,0,.5,0,2*pi,false);
    const hole=new T.Shape();
    hole.absarc(0,0,.45,0,2*pi,true);
    ripple.holes.push(hole);
    geo.ring=new T.ExtrudeGeometry(ripple,{depth:.006,bevelEnabled:false}).rotateX(-pi/2);
    const haze=new T.MeshBasicMaterial({transparent:true,opacity:.32,depthWrite:false});
    const special={mist:haze,ring:haze,glint:new T.MeshBasicMaterial()};
    class Batch {
      constructor(){this.bins={};}
      add(kind,c,x,y,z,w,h,d,ry,rz,rx){
        let bin=this.bins[kind];
        if(!bin)bin=this.bins[kind]={n:0,mesh:null};
        if(!bin.mesh||bin.n===bin.mesh.instanceMatrix.count){
          const old=bin.mesh,m=new T.InstancedMesh(geo[kind],special[kind]||mat,old?bin.n*2:128);
          m.castShadow=m.receiveShadow=!special[kind];m.frustumCulled=false;
          if(old){
            m.instanceMatrix.array.set(old.instanceMatrix.array);
            m.setColorAt(0,color);m.instanceColor.array.set(old.instanceColor.array);
            scene.remove(old);old.dispose();
          }
          bin.mesh=m;scene.add(m);
        }
        temp.position.set(x,y,z);temp.scale.set(w,h,d);
        temp.rotation.set(rx,ry,rz,'YXZ');temp.updateMatrix();
        bin.mesh.setMatrixAt(bin.n,temp.matrix);bin.mesh.setColorAt(bin.n++,color.set(c));
      }
      flush(){
        for(const b of Object.values(this.bins)){
          b.mesh.count=b.n;b.n=0;
          b.mesh.instanceMatrix.needsUpdate=true;b.mesh.instanceColor.needsUpdate=true;
        }
      }
    }
    let batch=new Batch();
    const shape=kind=>(c,x,y,z,w,h=w,d=w,yaw=0,roll=0,pitch=0)=>batch.add(kind,c,x,y,z,w,h,d,yaw,roll,pitch);
    const box=shape('box'),ball=shape('ball'),rock=shape('rock'),pole=shape('pole'),pine=shape('pine'),roof=shape('roof');

    function layer(scale,y,h,c){
      const path=new T.Shape();
      for(let j=0;j<=128;j++){
        const a=pi*j/64,r=scale*S*coast(a);
        path[j?'lineTo':'moveTo'](20*r*cos(a),-14*r*sin(a));
      }
      const g=new T.ExtrudeGeometry(path,{depth:h,bevelSegments:2,bevelSize:.14,bevelThickness:.1});
      g.rotateX(-pi/2);g.translate(0,y-h-.1,0);
      const m=new T.Mesh(g,new T.MeshLambertMaterial({color:c}));
      m.receiveShadow=true;scene.add(m);return m;
    }
    layer(1.17,-.87,.15,0x55d6d5);layer(1.08,-.83,.1,0x99ecda);
    layer(1.026,-.79,.1,0xe4fff1);layer(1,-.38,.75,0xffd18a);
    layer(.93,-.14,.36,0xc58750);const grass=layer(.92,0,.2,0xa9d95e);
    function tree(x,z,s,k){
      pole(wood,x,.7*s,z,.34*s,1.4*s);
      if(k%3===0){
        for(let i=0;i<3;i++)pine([0x167568,0x28956a,0x65bb62][i],x,(1.27+.62*i)*s,z,(1.95-i*.33)*s,1.65*s);
      }else{
        const shade=[0x4ea34e,0x81bf44,0xe9952c,0x2ba875][k%4];
        rock(shade,x,1.87*s,z,2.23*s,2.27*s);
        rock(shade,x+.62*s,1.64*s,z+.37*s,1.48*s);
        rock(k%4===2?0xffbe38:0xa8d945,x-.3*s,2.53*s,z,1.46*s,1.29*s);
        for(let i=-1;i<=1;i++)ball(0xff6841,x+i*.53*s,(1.9+.2*sin(i*8))*s,z+.9*s,.25*s);
      }
    }
    function rail(x,z,n){
      for(let j=0;j<=n;j++)box(0xb67542,x+j,.32,z,.15,.65,.15);
      for(const h of [.19,.47])box(0xe4ae68,x+n/2,h,z,n+.1,.12,.1);
    }
    // Raised headlands and forests leave a meadow free for the two armies.
    for(let i=0;i<1150;i++){
      const a=i*2.4,r=.54+random()*.33,x=20*S*cos(a)*r,z=14*S*sin(a)*r;
      if(Math.abs(Math.abs(x)-22)<3||Math.abs(x)<15)continue;
      if(Math.abs(x)<55&&Math.abs(z)<19)continue;
      if(i%3===0)rock(0x81958d,x,.2,z,1+random(),.9+random(),1.3);
      else if(i%3===1)tree(x,z,.58+random()*.8,i);
    }
    for(const [u,v,s] of [[-27,-12,5],[-25,-15,7],[25,-15,6],[27,-12,5],[-16,18,4],[17,18,5],[-7,-23,4],[7,-23,5]]){
      const x=u*2.2,z=v*2.2;
      pine(0x79968c,x,s*.42,z,s*1.17,s);
      pine(0xfff9df,x,s*.79,z,s*.36,s*.31);
    }
    for(let j=0;j<4800;j++){
      const x=170*random()-85,z=110*random()-55;
      if((x/85)**2+(z/55)**2>1||Math.abs(z-1)<1.1)continue;
      const s=.07+random()*.1;
      if(j%6===0){
        for(let i=0;i<3;i++)ball([cream,0xffb825,0xff8094][j%7%3],x+i*.16,.16,z+sin(i*6)*.5,s,.14);
      }else if(j%2)pine(0x83bc49,x,s/2,z,s,s*1.5);
      else pole(j%4?0x99cf52:0xb8de68,x,.005,z,.3+random()*.9,.008,.38);
    }
    for(const dir of [-1,1]){
      for(let i=0;i<4;i++){
        const x=dir*(41+i);
        box(0xb8753b,x,.07,13,.86,.12,3);
        for(let j=0;j<7;j++){
          const z=11.8+j*.39;
          box(0x78a732,x,.17,z,.62,.22,.21);
          for(let k=-1;k<=1;k++)pine(0xffc530,x+.18*k,.35,z,.16,.51);
        }
      }
      rail(dir*42.5-2,14.8,4);
      for(let i=0;i<6;i++)rail(dir*50-3+i,-2.55,1);
    }
    // Timber jetty and moorings.
    for(let i=0;i<18;i++)box(i%2?0xbe7444:0xd08b4f,1,-.03-i*.022,66+i*.42,2,.14,.38);
    for(let j=0;j<5;j++)for(const d of [-1,1])pole(wood,1+d,-.35,66+j*1.75,.2,1.2);
    for(let i=0;i<260;i++){
      const a=random()*pi*2,r=1.03+random()*.95;
      box(i%3?0x82e0df:0xc2f8e9,r*S*20*cos(a),-.77,r*S*14*sin(a),.28+random()*.9,.02,.055);
    }
    for(let i=0;i<18;i++){
      const t=2*pi*i/18;
      rock(0x69848e,110*cos(t),-.88,80*sin(t),1+random(),.9+random()*1.7,1.45);
    }
    function flag(x,z,k,t){
      pole(wood,x,1.62,z,.12,3.24);ball(0xffdf73,x,3.3,z,.25);
      for(let i=0;i<8;i++){
        const h=.86-.035*i;
        box(teams[k],x+.1+i*.18,2.76,z+.12*sin(t*4-i*.64),.19,h,.08);
      }
    }
    function hut(x,z,k,type){
      const tall=type==='townhouse',h=tall?2.45:1.32;
      const roofColor=({clinic:0xf46d5c,school:0x226c77,workshop:0x636284,bakery:0xe99438,granary:0xa46d42})[type]||teams[k];
      box(0xffe6ad,x,h/2,z,1.65,h,1.5);
      box(wood,x,.13,z,1.72,.23,1.58);
      for(const i of [-1,1]){
        box(wood,x+.76*i,h/2,z+.76,.12,h,.1);
        box(0x495969,x+.49*i,.84,z+.76,.32,.43,.08);
        box(0xffdc77,x+.49*i,.84,z+.81,.24,.31,.05);
      }
      box(wood,x,.46,z+.77,.45,.9,.09);ball(0xffd45c,x+.13,.45,z+.84,.08);
      if(tall)for(let i=-1;i<=1;i++)box(0x416378,x+i*.48,1.87,z+.77,.3,.5,.1);
      roof(roofColor,x,h+.53,z,2.18,1.27,2);
      box(0x965340,x+.55,h+.85,z-.19,.28,1,.29);
      if(type==='clinic'){
        box(cream,x,h+.34,z+.65,.56,.15,.18);box(cream,x,h+.34,z+.65,.15,.56,.18);
      }
      if(type==='bakery'||type==='workshop')for(let j=-2;j<=2;j++)box(j%2?cream:roofColor,x+j*.31,1.15,z+.98,.31,.1,.56,0,0,.21);
    }
    function lot(k,i){
      const [x,z]=camps[k], row=Math.floor(i/5);
      const width=k===2?1.73:1.98;
      return [x+((i%5)-2)*width+(row%2 ? 0.34:0),z-(k===2?-3:3.55)-row*1.72];
    }
    function grove(k,j){const [x,z]=camps[k];return [x+(k===2?j-8:(k?1:-1)*(10+sin(j)*.7)),z+(k===2?0:j*1.22-2)];}
    const mist=shape('mist'),glint=shape('glint');
    const effects=window.createEffects({box,mist,glint,ring:shape('ring'),camps});
    const routes=window.createRoutes({box,ball,pole,rock,roof,teams,lerp,ramp,mist,glint});
    const chronicle=window.createChronicle({routes,box,ball,rock,pole,pine,roof,flag,hut,tree,camps,teams,ramp,lerp,lot});
    batch.flush();const buildings=new Batch(),moving=new Batch();
    let landscape='';
    function settlement(w,p){
      const grown=p>.72&&w.nextCamps, list=grown||w.camps||[];
      const key=w.done+'-'+!!grown;
      if(key===landscape)return;
      landscape=key;batch=buildings;
      list.forEach((c,k)=>{
        const [x,z]=camps[k];
        // Open new terminals before the first recorded departure.
        const terminal=w.row?.departures&&w.nextCamps[k];
        routes.district(terminal?{...c,station:terminal.station,rail:terminal.rail,airport:terminal.airport}:c,k);
        if(c.era!=null)chronicle.district(c,k);
        if(!c.buildings?.length){
          roof(teams[k],x,1,z-2.8,3,2,2.7);
          roof(cream,x,.79,z-2.47,2.2,1.68,2.45);
          roof(0x704442,x,.55,z-2.2,1.3,1.21,2.26);
        }
        (c.buildings||[]).forEach((b,i)=>hut(...lot(k,i),k,b));
        for(let j=0;j<c.cabins;j++)hut(x+(j-.5)*2.2,z+2,k,'cabin');
        if(c.granary)hut(x+3,z+1,k,'granary');
        if(c.post){pole(wood,x-2,1,z,.5,2);box(wood,x-2,2,z,1.2,.53,1.2);roof(teams[k],x-2,2.6,z,1.5,.87,1.5);}
        for(let j=0;j<Math.min(c.wood,9);j++)pole(wood,x-1.6,.15+.29*Math.floor(j/3),z-.9+.3*(j%3),.31,1.01,.31,0,pi/2);
        c.trees.forEach((date,i)=>{
          const [u,v]=grove(k,i);
          if(date<=w.day+(grown?1:0))tree(u,v,.85,i);else pole(wood,u,.23,v,.52,.45);
        });
        for(let j=0;j<c.herd;j++){
          const u=x-3+j%3,v=z+4+Math.floor(j/3);
          ball(cream,u,.42,v,.87,.61,.6);ball(ink,u+.24,.58,v+.25,.44);ball(0xf59988,u+.24,.5,v+.44,.32,.18,.19);
          for(const d of [-1,1])box(wood,u+.25*d,.18,v,.12,.38,.3);
        }
      });
      const well=w.work+(grown?w.builders:0);
      for(let j=0;j<12;j++){
        const a=j*pi/6;
        box(j%2?0xa9a798:0xbcb8a7,sin(a),.29,-1.7+cos(a),.53,.58,.34,a);
      }
      pole(0x368899,0,.39,-1.7,1.76,.08);
      if(well>0)for(const d of [-1,1])box(wood,d,1,-1.7,.15,2,.15);
      if(well>=w.needed)roof(0xb65235,0,2.3,-1.7,2.84,.97,2.3);
      buildings.flush();
    }
    const fur=[0xffe6bd,0xf6a157,0xfff9ef,0xa97963,0xadbeda,0xffc48a];
    // Local coordinates for ears, feet, paws, tools and shields. Forward is +Z.
    function character(a,x,z,yaw,s,t,walk,job,fight,focus,lift=0){
      const k=side(a), coat=teams[k], skin=fur[(a.id-1)%fur.length],bunny=a.id%3===1;
      const step=sin(t*12+a.id), bounce=(walk ? 0.085*Math.abs(step):.025*sin(t*4+a.id));
      const swing=job?sin(t*8):0;
      const part=(fn,c,u,y,v,w,h=w,d=w,r=0,p=0)=>fn(c,x+s*(u*cos(yaw)+v*sin(yaw)),s*y+lift,z+s*(v*cos(yaw)-u*sin(yaw)),w*s,h*s,d*s,yaw,r,p);
      part(ball,coat,0,.53+bounce,0,.82,.86,.72);
      part(ball,cream,0,.49+bounce,.24,.55,.57,.29);
      part(ball,skin,0,1.18+bounce,0,1.12,1.02,.99);
      part(ball,cream,0,1.05+bounce,.4,.48,.29,.26);
      part(ball,ink,0,1.12+bounce,.54,.116,.085,.072);
      part(ball,coat,0,.832+bounce,0,1,.21,.94);
      part(box,coat,-.38,.67+bounce,-.35,.2,.48,.13,.43);
      for(const d of [-1,1]){
        part(ball,0x553735,d*.21,.156+(walk?Math.max(0,d*step)*.18:0),walk ? 0.21*d*step:.04,.33,.31,.47);
        part(ball,skin,d*.405,.55+bounce+d*.1*swing,.13+(walk?-.18*d*step:0),.26,.34,.29);
        part(ball,skin,d*.315,(bunny?1.88:1.55)+bounce,0,.36,bunny ? 0.91:.43,.28,-d*.22+.05*step);
        part(ball,0xf69284,d*.325,(bunny?1.92:1.58)+bounce,.092,.19,bunny ? 0.6:.24,.15,-d*.22+.05*step);
        const blink=sin(t*2+a.id)>.997;
        part(ball,ink,d*.217,1.25+bounce,.451,.114,blink ? 0.022:.155,.086);
        if(!blink)part(ball,0xffffff,d*.217+.012,1.277+bounce,.49,.038);
        part(ball,0xff9183,d*.324,1.11+bounce,.388,.133,.071,.062);
      }
      if(fight||job==='attack'||job==='guard'||job==='raid'){
        part(ball,0x415678,0,1.56+bounce,0,1.2,.51,1.08);
        part(box,coat,0,1.84+bounce,0,.14,.21,.54);
        part(box,0xffdf8d,-.48,.63+bounce,.35,.66,.82,.17);
        part(box,coat,-.48,.63+bounce,.45,.53,.69,.08);
        if(a.campaigns>=3)part(ball,0xffd341,0,1.67+bounce,.49,.21);
        part(box,cream,-.48,.63+bounce,.5,.21,.21,.04,.785);
        const angle=.76+swing*.72;
        part(box,0xeaf9ff,.52,.73+.56*cos(angle),.19+.56*sin(angle),.19,1.12,.1,0,angle);
        part(box,0xe99d30,.52,.74,.19,.44,.09,.16);
      }else if(job){
        const angle=.67+swing*.76;
        part(pole,wood,.49,.6+.49*cos(angle),.18+.49*sin(angle),.084,1.27,.084,0,angle);
        part(box,job==='farm'?0xeeb82e:0x516378,.49,.6+cos(angle),.18+sin(angle),job==='farm' ? 0.56:.19,.29,.48,0,angle);
      }
      if(focus)for(let j=0;j<20;j++)part(box,0xfff8b1,.77*sin(j*pi/10),.07,.77*cos(j*pi/10),.17,.045,.086);
    }
    const home=a=>{
      const [x,z]=camps[side(a)],n=a.id-1,r=.9+7*Math.sqrt((n*.618034)%1);
      return [x+(side(a)===1?-1:1)*1.5+sin(n*1.94)*r,z+2+cos(n*1.94)*r*.64];
    };
    function destination(a,w){
      const k=side(a),[x,z]=camps[k],dir=k===1?-1:1;
      switch(a.action){
        case 'voyage':return [1,69];
        case 'rail':case 'station':return station(k);
        case 'airport':return airport(k);
        case 'crossing':return routes.path(k,{crossing:true},0)[1];
        case 'road':return routes.path(k,w.camps[k],w.camps[k].roads).at(-1);
        case 'garage':case 'stable':return [x+5*(k===0?-1:1),z+(a.action==='garage'?-1.35:3.75)];
        case 'hunt':return [x+dir,z+5.25];
        case 'revolt':case 'serve':case 'escape':return [x,z+1];
        case 'wall':case 'catapult':case 'tower':return [x+dir*3,z+2];
        case 'temple':case 'festival':return [x-dir*1.5,z+2];
        case 'invent':return [x+dir*2.6,z-.53];
        case 'chop':{const [u,v]=grove(k,a.tree??0);return [u+dir*.87,v+.5];}
        case 'farm':return [k===2?6:x-dir*(1+a.id%4),k===2?z+1:11.7+a.id%5*.53];
        case 'build':return [-dir*1.35,-1];
        case 'migrate':case 'settle':return camps[a.nextTeam]||home(a);
        case 'befriend':case 'forgive':case 'attack':case 'raid':case 'steal':case 'give':case 'trade':case 'ask':
          if(a.target)return lerp(home(a),home(w.agents[a.target-1]),a.action==='attack' ? 0.47:.75);
          break;
        case 'claim':return [0,4];
        case 'guard':case 'post':return [x+dir*3,z];
        case 'cabin':return [x,z+2];
      }
      if(a.lot!=null){const [u,v]=lot(k,a.lot);return [u,v+1.4];}
      return home(a);
    }
    function rank(style,i,n){
      const cols=Math.min(8,Math.ceil(Math.sqrt(n*2))),row=Math.floor(i/cols);
      const slot=i%cols-(Math.min(n-row*cols,cols)-1)/2;
      if(style==='wedge'){
        const tier=Math.ceil(i/2);
        return [.94*(tier%5)+2.4*Math.floor(tier/5), (i%2?1:-1)*((tier%5)*1.08)];
      }
      if(style==='flank')return [1.32*Math.floor(i/8), (i%2?1:-1)*(2.4+Math.floor(i%8/2)*1.09)];
      return [row*1.12,slot*1.2];
    }
    function pose(a,w,p,t){
      const start=home(a),b=w.battle,army=b?.units.findIndex(group=>group.includes(a.id))??-1;
      const end=destination(a,w), q=army<0?p:p*2.65;
      const k=side(a),c=w.camps?.[k],route={build:0,claim:0,farm:1,chop:2}[a.action];
      const road=c?.roads>route, ride=road&&(c.garage?'car':c.stable?'horse':null);
      const duration=ride==='car'?.11:ride?.16:road?.21:.28;
      const travel=ramp(q,.035,.035+duration)-ramp(q,.98-duration,.98);
      let pt=lerp(start,end,travel),facing=.28*sin(a.id*5),fight=false;
      let walk=travel>0&&travel<1&&Math.hypot(start[0]-end[0],start[1]-end[1])>.1;
      if(walk){
        const points=[start];
        if(road){
          const routePoints=routes.path(k,c,route);
          points.push(routePoints[0]);
          if(route>0)points.push(lerp(routePoints[0],routePoints[1],.86));
        }
        if(route===0||a.action==='road'&&!c?.roads)points.push(...routes.path(k,c,0).slice(1,3));
        if(['give','befriend','forgive','trade','migrate','steal','attack','raid','ask'].includes(a.action)&&a.target){
          const other=side(w.agents[a.target-1]);
          if(k!==other){
            points.push(...routes.path(k,c,0).slice(1,3));
            if(a.action!=='attack')points.push(...routes.path(other,w.camps[other],0).slice(1,3).reverse());
          }
        }
        const [u,v,r]=routes.along([...points,end],travel);
        pt=[u,v];facing=r+(q>.65?pi:0);
      }
      let job=travel===1&&['attack','guard','raid','farm','chop','build','house','post','workshop','cabin','school','bakery','clinic','townhouse','rebuild','temple','wall','tower','catapult','hunt'].includes(a.action)?a.action:null;
      if(job==='chop')facing=side(a)===1?2.16:-2.16;
      if(army>=0&&p>.38){
        const g=b.units[army],i=g.indexOf(a.id),d=army?1:-1,[u,v]=rank(b.formations[army],i,g.length);
        const charge=ramp(p,.51,.69), retreat=ramp(p,.81,.99), march=ramp(p,.38,.51);
        const clash=charge===1&&p<.81;
        // March in formation, then bring opposing front ranks into contact.
        const scale=Math.min(1,Math.sqrt(40/Math.max(...b.units.map(g=>g.length))));
        const contact=clamp(charge*2-1);
        const file=i%8-(Math.min(8,Math.max(...b.units.map(g=>g.length)))-1)/2;
        const line=[d*(5.2-4.39*charge+scale*(u*(1-contact)+Math.floor(i/8)*1.12*contact)
                    +(clash ? 0.26*sin(t*10+i):0)),3+scale*(v*(1-contact)+file*1.2*contact)];
        pt=lerp(start,line,march*(1-retreat));facing=-d*1.36+(retreat?pi:0);
        fight=p<.96;walk=!clash;job=clash?'attack':null;
        if(clash&&i<3){
          const q=(t*4+i*.3)%1;
          for(let j=0;j<4;j++)box(0xffe46b,q*cos(j*2),1.1+q,pt[1]+q*sin(j*2),.08,.21,.08,0,j+q);
        }
      }
      if(b&&army<0&&p>.38){
        const safe=[start[0]*.45+camps[side(a)][0]*.55,start[1]-.58];
        pt=lerp(pt,safe,ramp(p,.38,.55)-ramp(p,.83,1));
      }
      if(w.shot?.kind==='games'&&[w.shot.actor,w.shot.partner].includes(a.id)){
        const [x,z]=camps[w.shot.team],winner=a.id===w.shot.actor;
        pt=lerp(pt,[x+(winner?-.75:.75),z+1],ramp(p,.1,.38)-ramp(p,.81,.99));
        if(p>.38&&p<.81){
          walk=false;job=null;facing=winner?1.3:-1.3;
          if(winner&&p>.5){
            const y=2.2+.12*sin(6*t);
            pole(0xffc530,x-.75,y,z+1,.07,.45);
            ball(0xffdf55,x-.75,y+.22,z+1,.22);
          }
        }
      }
      if(!fight&&w.shot?.actor===a.id&&['trial','revolution','escape','birth'].includes(w.shot.kind)){
        const [x,z]=camps[side(a)];
        const meeting=[x+(w.shot.kind==='escape'?4*ramp(p,.52,.79):0),z+1];
        pt=lerp(pt,meeting,ramp(p,.15,.38)-ramp(p,.81,.99));
        if(p>.38&&p<.81){walk=w.shot.kind==='escape';job=null;facing=.25;}
      }
      return {pt,facing,walk,job,fight,ride:walk&&!fight&&ride};
    }
    let auto=true,zoom=1/S,angle=.32,tx=0,tz=0,hits=[],lastWidth=0;
    const project=new T.Vector3(), indicator=document.getElementById('magnification');
    function screen(x,y,z){
      project.set(x,y,z).project(camera);
      return [320+320*project.x,200-200*project.y];
    }
    function shift(dx,dy){
      dx*=48/640;dy*=48/640/.62;
      tx=clamp(tx+dx*cos(angle)+dy*sin(angle),-125,125);
      tz=clamp(tz+dy*cos(angle)-dx*sin(angle),-80,110);
    }
    const thought=document.getElementById('thought');
    let lastBubble='',expires=0;
    function bubble(w,p,follow,labels,lens){
      thought.hidden=true;
      if(!labels||lens<(auto&&w.shot?1.4:2.5)||!w.row||p<.27||p>.48)return;
      const actor=follow||(auto&&w.shot?.actor);
      const subject=actor?hits.find(h=>h.a.id===actor):hits.reduce((best,h)=>
        Math.hypot(h.u-320,h.v-200)<Math.hypot(best.u-320,best.v-200)?h:best,{u:-999,v:-999});
      if(!subject?.a||subject.u<48||subject.u>592||subject.v>373||subject.v<105)return;
      const id=subject.a.id;
      const notable=w.day%3!==0&&['birth','grudge','friends','rescue','battle','revolution','trial','airport','hunger'].includes(w.shot?.kind);
      if(!notable&&((w.day*37+id*13)%17)>3)return;
      const decision=w.row.decisions.find(d=>d.agent===id);
      if(!decision)return;
      const line=JSON.parse(decision.raw).say;
      if(!line)return;
      const key=w.day+'/'+id;
      if(key!==lastBubble){
        lastBubble=key;expires=performance.now()+2550;
        thought.textContent=line.length>82?line.slice(0,79).replace(/\s+\S*$/,'')+'…':line;
      }
      if(performance.now()>expires)return;
      const x=clamp(subject.u,155,485);
      thought.style.left=x/6.4+'%';
      thought.style.top=clamp((subject.v-16*subject.s*lens-40)/4,24,76)+'%';
      thought.style.setProperty('--tail',50+clamp((subject.u-x)*.35,-35,35)+'%');
      thought.hidden=false;
    }
    let previous='';
    function render(w,p,t,selected,follow,labels){
      const width=Math.min(2200,Math.round(canvas.clientWidth*Math.min(devicePixelRatio,2)));
      if(!width)return;
      const key=[w.done,p,width,follow,labels,angle,zoom,tx,tz,auto,w.shot?.kind,w.shot?.actor].join('/');
      if(previous===key){if(performance.now()>expires)thought.hidden=true;return;}
      previous=key;
      if(width!==lastWidth){
        lastWidth=width;renderer.setSize(width,Math.round(width*.625),false);
        canvas.width=width;canvas.height=surface.height;
        hud.setTransform(width/640,0,0,width/640,0,0);
      }
      settlement(w,p);batch=moving;
      const active=w.agents.filter(a=>a.alive), positions=active.map(a=>pose(a,w,p,t));
      const focus=active.findIndex(a=>a.id===follow);
      if(focus>=0)[tx,tz]=positions[focus].pt;
      const shot=auto&&focus<0?chronicle.aim(w,p,active,positions):null;
      const cinematic=shot?ramp(p,0,.24)-ramp(p,.84,1):0;
      const actionCam=w.battle?cinematic:0;
      const lens=zoom+cinematic*((shot?.[2]||1)-zoom);
      const az=angle+cinematic*(.22*sin(w.day*1.7)+.22*(p-.5)-.24*!!w.battle);
      const cx=tx+cinematic*((shot?.[0]??tx)-tx),cz=tz+cinematic*((shot?.[1]??tz)-tz);
      camera.position.set(cx+sin(az)*144,114-24*cinematic,cz+cos(az)*144);
      camera.lookAt(cx,focus>=0?1:cinematic*.91,cz);
      render.viewX=cx;render.viewZ=cz;
      camera.zoom=lens;camera.updateProjectionMatrix();camera.updateMatrixWorld();
      const magnification=lens.toFixed(1)+'×';
      if(indicator.textContent!==magnification)indicator.textContent=magnification;
      (w.camps||[]).forEach((_,i)=>flag(camps[i][0]-1,camps[i][1]-.65,i,t));
      for(let j=0;j<3;j++){
        const x=-7+j*7+sin(t*.32+j),z=72.9+cos(t*.42+j),y=-.51+.085*sin(t*1.6+j);
        rock(wood,x,y,z,2.4,.74,1.12);pole(wood,x,y+1,z,.1,2);
        box(cream,x+.43,y+1.23,z,.78,1.12,.06,0,.12);box(teams[j],x+.43,y+1.25,z,.8,.23,.09,0,.12);
      }
      const season=window.islandClock.season(w.displayTick||w.day,p),sky=w.forecast?.[season];
      grass.material.color.set(sky?[0xa9d95e,0xd1d35f,0xe5ae5d,0xc3dacd][season]:0xa9d95e);
      const weather=sky?({Showers:2,Rain:2,Flood:2,Cloudy:2,Snow:3,Frost:3,Drought:0,'Heat wave':1}[sky]??-1):w.dry?Math.floor(((w.day||1)-1)/10)%4:-1;
      sun.color.set([0xffdb9c,0xffc089,0xc3e1ff,0xd1edff][weather]??0xfff0cc);
      sun.intensity=weather===2?1:2.1;
      if(weather>=2)for(let j=0;j<320;j++){
        const snow=weather===3;
        const x=cx+34*sin(j*77.1)/lens+sin(j+t),z=cz+22*cos(j*61.7)/lens,y=8*((j*.764+t*(snow ? 0.17:1.4))%1);
        box(snow?0xffffff:0xbcf3ff,x,8-y,z,snow ? 0.087:.035,snow ? 0.1:.46,.04,0,.25);
      }
      if(w.battle&&p>.38&&p<.89){
        for(const [i,k] of w.battle.teams.entries()){
          const d=i?1:-1;
          flag(d*(6-3*ramp(p,.51,.69)),5.4,k,t);
        }
      }
      effects.landscape(w,p,t,season,sky);
      routes.effects(w,p,t);
      if(w.chronicle)chronicle.effects(w,p,t);
      for(const settler of w.arrivals||[]){
        const [x,z]=camps[side(settler)],f=ramp(p,.1,.85);
        character(settler,x+(settler.id%2?-.7:.7),z+1+5*(1-f),pi,1,t,f<1,null,false,false);
      }
      for(const baby of w.newborns||[]){
        if(p<.62)continue;
        const [x,z]=camps[side(baby)];
        const f=ramp(p,.62,.77);
        character(baby,x+.95+(baby.id%3)*.51,z+1.5,.36,.53*f+.001,t,false,null,false,false);
        for(let i=0;i<5;i++)ball(0xffcd46,x+1+cos(1.25*i)*f,1.3+f*.42+sin(i*4+t)*.25,z+1.5+sin(i*1.25)*f,.12);
      }
      hits=[];
      let detailCount=0;
      for(let i=0;i<active.length;i++){
        const a=active[i],{pt:[x,z],facing,walk,job,fight,ride}=positions[i];
        const s=(a.age<(w.adult_age||10) ? 0.64:1)*(active.length>45 ? 0.73:1);
        const [u,v]=screen(x,s,z);
        if(u< -55*zoom||u>640+55*zoom||v< -55*zoom||v>400+55*zoom)continue;
        if(ride)routes.vehicle(ride,side(a),x,z,facing,t,.085);
        character(a,x,z,facing,s,t,walk&&!ride,job,fight,a.id===follow,ride==='horse'?.96:ride?.45:0);
        if(a.id===follow||a.id===w.shot?.actor||detailCount++<32)effects.actor(a,positions[i],p,t);
        hits.push({a,u,v,s});
      }
      bubble(w,p,follow,labels,lens);
      moving.flush();renderer.render(scene,camera);
      hud.clearRect(0,0,640,400);hud.textAlign='center';hud.font='bold 10px DM, sans-serif';
      const occupied=[];
      for(const {a,u,v,s} of hits.sort((a,b)=>(b.a.id===follow)-(a.a.id===follow))){
        if(!labels||(follow&&follow!==a.id&&zoom>3)||(active.length>24&&zoom<2&&a.id!==follow&&!w.battle?.units.some(g=>g.includes(a.id))))continue;
        if(actionCam>.1&&a.id!==follow)continue;
        const r=hud.measureText(a.name).width/2+6;
        const overlaps=y=>occupied.some(([x1,y1,r1])=>Math.abs(u-x1)<r+r1+2&&Math.abs(y-y1)<19);
        let y=v-16*s*lens-9;
        if(active.length<=6&&overlaps(y))y=v+12;
        if(overlaps(y))continue;
        occupied.push([u,y,r]);
        hud.fillStyle='#19283bea';hud.beginPath();hud.roundRect(u-r,y-7,r*2,15,6);hud.fill();
        hud.fillStyle='#fff9ea';hud.fillText(a.name,u,y+4);
        hud.fillStyle=css(teams[side(a)]);hud.fillRect(u-r+3,y+7,(r*2-6)*(a.hp??4)/4,2);
      }
      mini.fillStyle='#42a9be';mini.fillRect(0,0,384,225);mini.fillStyle='#b8d76c';mini.beginPath();
      for(let i=0;i<129;i++){
        const a=i*pi/64;
        mini.lineTo(192+157*cos(a)*coast(a),112+102*sin(a)*coast(a));
      }
      mini.fill();
      positions.forEach(({pt:[x,z]},i)=>{
        mini.fillStyle=css(teams[side(active[i])]);mini.beginPath();mini.arc(192+8*x/S,112+7.5*z/S,6,0,pi*2);mini.fill();
      });
      mini.save();mini.translate(192+8*cx/S,112+7.5*cz/S);mini.rotate(-az);mini.strokeStyle='white';mini.lineWidth=4;
      mini.strokeRect(-192/lens/S,-181/lens/S,384/lens/S,362/lens/S);mini.restore();
    }
    render.pan=(dx,dy)=>{if(auto){tx=render.viewX??tx;tz=render.viewZ??tz;zoom=camera.zoom;}auto=false;shift(dx/zoom,dy/zoom);};
    render.zoom=(f,x=320,y=200)=>{
      if(auto){zoom=camera.zoom;tx=render.viewX??tx;tz=render.viewZ??tz;}
      auto=false;
      const next=clamp(zoom*f,.14,10);
      shift((x-320)*(1/zoom-1/next),(y-200)*(1/zoom-1/next));zoom=next;
    };
    render.center=()=>{auto=true;tx=tz=0;angle=.32;zoom=1/S;};
    render.rotate=d=>angle+=d*pi/6;
    render.goto=(u,v)=>{auto=false;tx=(u-.5)*48*S;tz=(v-.5)*30*S;};
    render.closeUp=()=>{auto=false;zoom=5;};
    render.hit=(x,y)=>{
      let best=Infinity,id=0;
      for(const {a,u,v,s} of hits){
        const dx=Math.abs(u-x),dy=y-v,dist=Math.hypot(dx,dy);
        if(dist<best&&dx<Math.max(17,10*s*camera.zoom)&&dy<Math.max(14,15*s*camera.zoom)&&dy> -16*s*camera.zoom-19){best=dist;id=a.id;}
      }
      return id;
    };
    render.avatar=(ctx,id,k)=>{
      function oval(c,x,y,rx,ry){ctx.fillStyle=css(c);ctx.beginPath();ctx.ellipse(x,y,rx,ry,0,0,pi*2);ctx.fill();}
      const skin=fur[(id-1)%fur.length];
      oval(teams[k],30,58,27,19);
      for(const d of [-1,1]){
        oval(skin,30+d*14,15,8,id%3===1?15:9);oval(0xee9684,30+d*14,14,4,id%3===1?10:4);
      }
      oval(skin,30,32,24,20);oval(cream,30,39,11,7);oval(ink,30,36,3,2);
      for(const d of [-1,1]){oval(ink,30+d*9,31,2.8,3.8);oval(0xfd9494,30+d*15,37,3,2);}
    };
    return render;
  };
})();
