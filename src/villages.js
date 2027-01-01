// Painted into the scenery cache. All units are whole pixels in the 1200 × 576 world.
(() => {
  'use strict';
  // Ink, shade, midtone, lit face, trim, glint for the glazed roof tiles.
  const roofs = [
    ['#722e39', '#a42e38', '#d5413e', '#f65c47', '#ff905b', '#ffcb82'],
    ['#2d3967', '#264d98', '#256acc', '#388df1', '#69c5ff', '#beeeff'],
    ['#754015', '#a35c14', '#df881a', '#ffbc28', '#ffe170', '#fff6b8']
  ];
  const ink = '#39293a', wood = '#724039', beam = '#ac6040', oak = '#e59653';
  const warm = '#ffeba6', cream = '#fff6cf', plaster = '#f2cc97', clay = '#c38b63';
  const gold = '#ffc94b', brass = '#d07a30';
  const ash = '#715459', stone = '#aa8980', face = '#e4be99';

  function brush(ctx) {
    return function rect(x,y,w,h,c) {
      ctx.fillStyle = c;
      ctx.fillRect(x,y,w,h);
    };
  }
  function place(ctx,x,y,flip,draw,...args) {
    ctx.save();
    ctx.translate(x,y);
    if(flip) ctx.scale(-1,1);
    draw(brush(ctx),...args);
    ctx.restore();
  }

  function shadow(r,x,y,w) {
    r(x+4,y-1,w,3,'rgba(39,42,38,.22)');
    r(x+1,y-2,w+1,3,'rgba(38,39,42,.35)');
  }

  function stones(r,x,y) {
    r(x-6,y,11,2,'rgba(118,77,46,.23)');
    r(x-4,y,4,1,face); r(x+1,y+1,3,1,plaster);
    r(x-6,y+2,2,1,clay); r(x-2,y+2,3,1,plaster);
    r(x+3,y+3,2,1,face);
  }

  function flag(r,x,y,p) {
    r(x,y-7,1,8,ink);
    r(x,y-7,9,4,p[0]); r(x+1,y-6,9,2,p[3]);
    r(x+1,y-7,4,1,p[4]); r(x+1,y-4,2,2,p[1]); r(x+3,y-4,3,1,p[2]);
    r(x+2,y-6,1,2,gold); r(x+5,y-7,2,1,p[2]);
    r(x+8,y-5,1,1,p[0]); r(x-1,y-8,3,2,wood); r(x-1,y-8,2,1,gold);
  }

  function spire(r,x,y,p) {
    // Conical cap, tapered in uneven steps for a slightly flared eave.
    const half = [6,6,5,4,4,3,3,2,2,1,1,1];
    r(x-5,y+1,11,1,p[0]);
    for(let i=0;i<half.length;i++) {
      const w=half[i];
      r(x-w,y-i,2*w+1,1,ink);
      if (i===0) continue;
      r(x-w+1,y-i,2*w-1,1,i%3===0 ? p[0]:p[1]);
      r(x-w+1,y-i,w,1,i%3===0 ? p[2]:p[3]);
      r(x-w+1,y-i,1,1,p[4]);
      if (w>2) r(x+1,y-i,1,1,p[2]);
    }
    r(x-1,y-11,3,2,brass); r(x-1,y-12,2,2,gold); r(x-1,y-12,1,1,cream);
  }

  function turret(r,x,p,level) {
    r(x-4,-17,9,18,ink); r(x-3,-16,7,16,ash);
    r(x-3,-16,5,15,face); r(x-3,-16,2,15,cream);
    r(x+1,-16,2,15,stone);
    for(let i=0;i<3;i++) {
      r(x+1,-4-i*5,2,1,ash);
      r(x-3+i%2,-4-i*4,2,1,plaster);
      r(x-1,-6-i*4,2,1,clay);
    }
    r(x-4,-2,9,2,ash); r(x-4,-2,6,1,face); r(x-4,-1,2,1,stone);
    // Lancet and stone sill.
    r(x-2,-12,3,4,ash); r(x-1,-13,1,5,ink); r(x-1,-10,1,2,gold);
    r(x-2,-8,3,1,cream);
    r(x-5,-17,11,3,ink); r(x-4,-16,8,2,stone); r(x-4,-16,5,1,cream);
    r(x-3,-14,1,1,ash); r(x+2,-14,1,1,ash);
    if (level>=2) {
      r(x-3,-7,5,4,p[0]); r(x-2,-3,3,1,p[0]);
      r(x-3,-7,4,3,p[3]); r(x-2,-4,2,1,p[2]); r(x-2,-6,2,1,gold);
    }
    spire(r,x,-18,p);
  }

  function hall(r,p,level) {
    stones(r,1,2);
    shadow(r,-17,0,35);
    // Bell tower peeking above the ridge.
    r(-4,-29,9,10,ink); r(-3,-28,7,7,stone);
    r(-3,-28,5,7,cream); r(-2,-27,4,5,ash); r(-1,-28,2,6,ink);
    r(-1,-26,2,3,brass); r(-1,-26,1,2,gold); r(-2,-24,4,1,gold);
    r(-3,-23,7,1,wood);
    flag(r,0,-38,p);
    spire(r,0,-29,p);
    // Main roof and masonry.
    r(-12,-14,25,15,ink); r(-11,-13,23,13,stone);
    r(-11,-12,20,10,face); r(-10,-12,18,9,cream);
    r(-11,-13,23,2,ash); r(-10,-11,19,1,plaster);
    r(-9,-7,2,1,plaster); r(6,-6,2,1,plaster);
    r(-8,-2,17,1,ash); r(-9,-4,18,1,clay);
    for(let i=0;i<10;i++) {
      const w=13-Math.floor(i/2);
      r(-w,-14-i,w*2+1,1,ink);
      r(-w+1,-14-i,w*2-1,1,p[i%3===0?1:3]);
      for(let j=-w+2+i%4;j<w-2;j+=4)
        r(j,-14-i,i%3===0?2:1,1,p[i%3===0?2:4]);
    }
    r(-8,-23,17,1,p[0]); r(-8,-22,17,1,p[4]);
    r(-8,-14,17,1,ink); r(-8,-13,17,1,beam);
    for(const x of [-12,12]) turret(r,x,p,level);
    for(const x of [-7,6]) {
      r(x,-11,2,5,ink); r(x,-10,1,3,gold); r(x,-6,2,1,oak);
    }
    // Projecting gable above the main arch.
    for(let i=0;i<8;i++) {
      r(-i,-20+i,i*2+1,3,ink);
      r(-i+1,-19+i,i*2+1,1,wood);
      r(-i,-20+i,i*2+1,1,p[0]);
      r(-i+1,-20+i,i*2,1,plaster);
      r(-i,-20+i,1,1,p[4]); r(i,-20+i,1,1,p[2]);
    }
    r(-1,-17,3,5,wood); r(-2,-16,5,3,wood); r(-1,-16,3,3,brass);
    r(0,-16,1,3,gold); r(-1,-15,3,1,gold); r(0,-15,1,1,cream);
    r(-7,-12,15,2,wood); r(-6,-12,12,1,oak);
    r(-5,-8,11,8,ash); r(-4,-9,9,9,ink); r(-3,-10,7,9,ink);
    r(-3,-7,7,7,wood); r(-2,-8,5,7,beam);
    r(-3,-6,1,6,beam); r(0,-8,1,8,ink); r(-2,-6,5,1,wood);
    r(-1,-4,1,1,gold); r(1,-4,1,1,gold);
    r(-5,0,11,1,stone); r(-6,1,13,1,ash); r(-5,0,8,1,face);
    if(level>0) {
      for(const x of [-6,5]) {
        r(x,-3,2,2,brass); r(x,-4,2,2,gold); r(x,-4,1,1,cream);
      }
    }
  }

  function chimney(r,x,y) {
    r(x-1,y,4,7,ink); r(x-1,y+1,3,6,clay);
    r(x-1,y+1,1,6,cream); r(x,y+3,2,1,ash);
    r(x-2,y-1,6,2,wood); r(x-2,y-1,4,1,oak);
  }

  function cottage(r,p,variant) {
    stones(r,-3,1);
    shadow(r,-9,0,18);
    // Plaster, timber and small leaded windows.
    r(-9,-9,19,10,ink); r(-8,-8,17,8,wood);
    r(-8,-7,9,6,cream); r(2,-7,6,6,clay);
    r(2,-6,5,5,plaster); r(1,-7,1,6,beam); r(-9,-6,1,5,beam);
    r(-6,-6,5,6,wood); r(-5,-7,3,7,ink); r(-5,-5,3,5,beam);
    r(-5,-5,1,5,oak); r(-3,-3,1,1,gold);
    r(3,-6,4,4,wood); r(4,-5,2,2,gold); r(4,-5,1,2,warm);
    r(2,-2,6,1,beam); r(3,-2,4,1,oak);
    r(-6,0,6,1,face); r(-5,1,5,1,ash);
    chimney(r,variant?2:4,-19);
    // Slated roof with an off-centre gable.
    for(let i=0;i<=8;i++) {
      const left=-4-i+(i===8?1:0), right=5+Math.floor(i*.75);
      r(left,-16+i,right-left+1,2,ink);
      r(left+1,-16+i,right-left-1,1,i%3===2?p[1]:p[3]);
      r(-4+i,-16+i,right-(-4+i),1,i%3===2?p[1]:p[2]);
      r(right-2,-16+i,2,1,p[1]);
      if (i%2===1) r(right-5,-16+i,2,1,p[3]);
      if(i>0) {
        r(left+1,-16+i,i*2-1,1,wood);
        if(i>1) r(left+2,-16+i,i*2-3,1,plaster);
      }
      r(left,-16+i,1,1,p[0]); r(left+1,-16+i,1,1,p[4]);
      r(-4+i,-16+i,1,1,p[0]); r(-3+i,-16+i,1,1,p[4]);
    }
    r(-5,-17,11,1,ink); r(-4,-16,10,1,p[4]);
    r(-10,-9,13,1,wood); r(-8,-9,9,1,beam);
    r(-5,-13,3,4,wood); r(-4,-12,1,2,gold);
    r(3,-8,8,1,p[1]); r(4,-8,3,1,p[2]);
    r(-10,-8,11,1,wood); r(-8,-8,8,1,oak);
    if (variant) {
      // A tiny flower box.
      r(3,-1,5,1,wood); r(2,-2,6,1,'#476333');
      r(3,-3,1,2,'#83ad40'); r(4,-3,1,1,'#ff7461'); r(6,-3,1,1,warm);
    }
    if(!variant) barrel(r,9,1);
  }

  function field(r,dry,index,side) {
    const loss=dry?6:0;
    const wilt=dry;
    r(-11,-12,22,14,'rgba(55,43,37,.28)');
    r(-12,-13,23,14,'#975134'); r(-12,-13,23,1,'#ca783a');
    for(let row=0;row<4;row++) {
      const y=-10+row*3;
      r(-11,y,21,2,'#813f30');
      r(-11,y-1,21,1,'#d27a3c');
      for(let i=0;i<10;i++) {
        const x=-10+i*2, t=((row+2)*13+i*11+row*i*2+side)%7;
        if (t<loss) continue;
        r(x,y-1,2,2,wilt?'#a55635':'#d48228');
        r(x,y-2,1,3,wilt?'#ca894a':'#ffc734');
        r(x,y-2-(t%2),1,1,wilt?'#e7b666':'#fff279');
        if(!wilt&&t===3) r(x+1,y-2,1,1,'#e99e29');
      }
    }
    // Split-rail fence.
    r(-12,0,24,2,wood); r(-12,0,23,1,oak);
    for(let x=-12;x<=10;x+=7) {
      r(x,-2,2,5,wood); r(x,-2,1,4,beam); r(x,-2,2,1,plaster);
    }
  }

  function mill(r,p) {
    shadow(r,-6,0,14);
    for(let i=0;i<16;i++) {
      const w=7-Math.floor(i/5);
      r(-w,-i,w*2+1,1,ink);
      r(-w+1,-i,w*2-1,1,stone); r(-w+1,-i,w+1,1,cream);
      r(0,-i,2,1,plaster);
    }
    r(-7,-1,15,2,wood); r(-6,-1,9,1,beam);
    r(-4,-5,4,6,wood); r(-3,-6,2,6,ink);
    r(-6,-10,13,2,wood); r(-5,-10,8,1,oak);
    spire(r,0,-15,p);
    // Four diagonal linen sails.
    for(const dx of [-1,1]) for(const dy of [-1,1]) {
      for(let i=0;i<10;i++) {
        const x=i*dx, y=-14+i*dy;
        r(x-1,y-1,3,3,wood); r(x,y,1,1,oak);
        if (i>3) {
          r(x+dy-1,y-dx-1,3,3,wood);
          r(x+dy-1,y-dx,3,1,cream); r(x+dy,y-dx-1,1,3,plaster);
        }
      }
    }
    r(-2,-16,5,5,wood); r(-1,-15,3,3,oak); r(-1,-15,2,2,gold);
  }

  function barrel(r,x,y) {
    r(x-2,y-5,5,6,wood); r(x-3,y-4,7,4,ink); r(x-2,y-4,5,4,beam);
    r(x-2,y-4,2,4,oak); r(x-2,y-5,4,1,plaster);
    r(x-2,y-3,5,1,wood); r(x-2,y-1,5,1,wood);
  }

  function stall(r,dry,variant) {
    stones(r,0,2);
    shadow(r,-9,0,19);
    r(-8,-11,17,11,wood); r(-7,-9,15,7,ink);
    r(-8,-10,1,9,oak); r(7,-10,1,9,beam);
    r(-10,-4,21,5,wood); r(-9,-3,19,3,beam);
    for(let i=-9;i<10;i+=4) r(i,-2,1,2,oak);
    r(-10,-4,20,1,plaster);
    for(let i=-6;i<=6;i+=6) {
      r(i-2,-5,5,2,beam); r(i-2,-5,5,1,oak);
      if (!dry || i===0) {
        const cols= i===0?['#a8c841','#699634']:variant===1?['#ffb747','#e67630']:['#fb6450','#be3834'];
        r(i-2,-6,5,2,cols[1]); r(i-1,-7,2,2,cols[0]); r(i+1,-6,2,1,cols[0]);
        r(i-2,-6,1,1,cols[0]); r(i-1,-7,1,1,warm);
      }
    }
    const post=variant?2:-5;
    r(post,-24,1,8,wood); r(post,-24,6,3,brass);
    r(post,-24,5,2,gold); r(post+1,-23,1,1,cream); r(post+5,-23,2,1,gold);
    r(-7,-17,15,2,wood); r(-6,-17,12,1,warm);
    for(let row=0;row<7;row++) {
      const w=7+Math.floor(row*.75);
      r(-w-1,-16+row,2*w+2,2,wood);
      for(let i=0;i<5;i++) {
        const left=Math.round(-w+i*2*w/5), right=Math.round(-w+(i+1)*2*w/5);
        const stripe=i%2===0;
        r(left,-16+row,right-left,1,stripe ? (row===6?brass:gold) : (row===6?clay:cream));
        if(i!==0) r(left,-16+row,1,1,stripe?brass:plaster);
      }
    }
    for(let i=-2;i<=2;i++) {
      r(i*4-2,-10,4,3,wood);
      r(i*4-2,-10,4,2,i%2?plaster:brass); r(i*4-2,-10,3,1,i%2?cream:gold);
    }
    barrel(r,variant===1?7:-7,4);
    if(!dry) {
      const x=variant===1?3:-4;
      r(x-5,6,11,2,'rgba(70,43,33,.25)');
      r(x-4,2,9,5,wood); r(x-3,3,7,3,beam);
      r(x-3,5,7,1,oak); r(x-3,2,7,1,plaster);
      r(x-2,1,5,2,variant===1?'#cc5032':'#82a530');
      r(x-1,0,3,2,variant===1?'#ff7a43':'#c3d95a');
    }
  }

  window.paintVillage = function paintVillage(ctx,index,level,dry) {
    const p=roofs[index];
    place(ctx,0,-2,false,hall,p,level);
    place(ctx,-34,-9+index,false,cottage,p,index!==2);
    place(ctx,index===2?42:34,-7-index,true,cottage,p,index===2);
    if(level>=3) place(ctx,index===1?57:-57,1,false,mill,p);
    place(ctx,-54,index===1?33:16,false,field,dry,index,0);
    place(ctx,54,index===0?33:16,true,field,dry,index,1);
    if(level>=1) place(ctx,-26,31,false,cottage,p,true);
    if(level>=2) place(ctx,26,31,true,cottage,p,false);
  };
  // Lots fan out beside the hall. The same coordinates guide builders.
  const outskirts=[
    [68,-10],[96,-10],[124,-10],[-68,-10],[-96,-10],
    [96,-43],[124,-43],[152,-43],[68,-43],[-68,-43],
    [85,76],[113,76],[141,76],[169,76],[197,76],
    [85,108],[113,108],[141,108],[169,108],[197,108]
  ];
  window.lotPosition=(team,index)=>{
    const {x:X,y:Y}=window.islandMap;
    if(team===2){
      const side=index%2?1:-1, row=Math.floor(index/10);
      return [X(320)+side*(66+28*(Math.floor(index/2)%5)),Y(247)-row*33];
    }
    const [dx,dy]=outskirts[index];
    return [X(team?507:133)+(team?-dx:dx),Y(138)+dy];
  };

  function building(r,p,kind,variant){
    const tall=kind==='townhouse'||kind==='school';
    const roof=kind==='clinic'?roofs[0]:kind==='bakery'?roofs[2]:p;
    const rise=tall?9:0;
    cottage((x,y,w,h,c)=>r(x,y-rise,w,h,c),roof,variant);
    if(tall){
      r(-9,-9,19,10,ink);r(-8,-8,17,7,plaster);
      for(const x of [-7,4]){
        r(x,-7,4,5,wood);r(x+1,-6,2,3,gold);r(x+1,-6,1,2,cream);
      }
      r(-3,-8,6,8,wood);r(-2,-7,4,7,beam);r(-1,-5,1,1,gold);
    }
    if(kind==='school'){
      r(-4,-35,9,8,ink);r(-3,-34,7,6,cream);
      r(0,-33,1,3,wood);r(0,-31,2,1,wood);
      r(-5,-36,11,2,wood);r(-3,-37,7,1,gold);
    }else if(kind==='clinic'){
      r(-5,-15,10,9,ink);r(-4,-14,8,7,'#fffdf2');
      r(-1,-13,2,5,'#e22b48');r(-3,-12,6,2,'#e22b48');
    }else if(kind==='bakery'){
      for(let i=0;i<6;i++)r(-9+3*i,-10,3,5,i%2?cream:'#dd5741');
      r(-9,-4,19,4,wood);
      for(let i=-8;i<8;i+=6){r(i,-6,5,3,oak);r(i+1,-7,3,2,warm);}
    }else if(kind==='workshop'){
      chimney(r,6,-25);chimney(r,6,-20);
      r(-8,-10,12,10,wood);r(-7,-8,10,7,ink);
      r(-6,-4,8,3,'#ec6734');r(-4,-6,3,5,gold);
      r(5,-3,6,3,ash);r(6,-6,3,4,stone);
    }
  }

  window.paintDistrict=(ctx,team,buildings)=>{
    const lots=buildings.map((kind,i)=>[...window.lotPosition(team,i),kind,i]);
    const r=brush(ctx);
    for(const [x,y] of lots){
      r(x-14,y-5,28,12,'#b19156');r(x-14,y-4,28,10,'#edc985');
      for(let k=0;k<4;k++)r(x-13+k*7,y+3,6,2,'#f9dfa2');
    }
    for(const [x,y,kind,i] of lots.sort((a,b)=>a[1]-b[1])){
      place(ctx,x,y,i%2===1,building,roofs[team],kind,i%3);
    }
  };

  window.paintMarket = function paintMarket(ctx,dry) {
    place(ctx,-15,3,false,stall,dry,0);
    place(ctx,15,3,false,stall,dry,1);
  };
})();
