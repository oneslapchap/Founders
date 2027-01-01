/*
 * Island painter. Keep buildings at native pixel scale as the valley widens.
 * Separate, fixed scenery seed so drawing never consumes the agents' RNG.
 */
window.islandMap = {
  width:1200, height:576,
  y:v=>Math.round(v*1.44),
  originalY:y=>y/1.44,
  // Spread the villages apart, keeping the fields close to their houses.
  x:u=>Math.round((u+112+Math.max(-56,Math.min(56,(u-320)/2)))*25/18),
  original:px=>{
    const x=px*18/25;
    return x<264?x-56:x>600?x-168:320+(x-432)/1.5;
  }
};
window.paintIsland = function paintIsland(ctx, dry = false) {
  const {width:W,height:H,x:X,y:Y,original,originalY} = window.islandMap, length = W * H;
  const image = ctx.createImageData(W, H);
  const buffer = new Uint32Array(image.data.buffer);
  let seed = 72431;
  function rand() {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    return seed / 4294967296;
  }
  const int = n => Math.floor(rand() * n);
  const colours = s => s.split(' ').map(str => {
    const n = parseInt(str, 16);
    return (0xff000000 | (n & 255) << 16 | n & 0xff00 | n >> 16) >>> 0;
  });
  const sine = Math.sin;
  const {min, max, abs, round, floor} = Math;
  const noise = Float32Array.from({ length: 65536 }, () => rand() - 0.5);
  function n(x,y) {
    const left = floor(x), top = floor(y);
    let u = x-left, v = y-top;
    u *= u*(3-2*u);
    v *= v*(3-2*v);
    let k = left + 257*top;
    return (1-v) * (noise[k&65535]*(1-u) + noise[(k+1)&65535]*u) +
      v * (noise[(k+257)&65535]*(1-u) + noise[(k+258)&65535]*u);
  }
  function dot(x,y,c) {
    if (x>=0 && x<W && y>=0 && y<H) buffer[x+y*W] = c;
  }
  function line(x,y,w,c) {
    if (y>=0 && y<H && w>0 && x<W && x+w>0) {
      buffer.fill(c,y*W+max(0,x),y*W+min(x+w,W));
    }
  }
  function oval(x,y,rx,ry,c) {
    for(let i=-ry; i<=ry; ++i) {
      const dx = floor(rx * Math.sqrt(1 - (i/(ry+.25))**2));
      line(x-dx,y+i,2*dx+1,c);
    }
  }

  // A signed distance field makes surf, sandbanks and grass share a coastline.
  const inside = new Uint8Array(length);
  function contour(points) {
    points=points.map(([x,y])=>[X(x),Y(y)]);
    for(let y=0; y<H; y++) {
      const hits = [];
      let [ax,ay] = points[points.length-1];
      for(const [bx,by] of points) {
        if ((by>y)!==(ay>y)) hits.push(round(ax+(bx-ax)*(y-ay)/(by-ay)));
        ax=bx; ay=by;
      }
      hits.sort((a,b)=>a-b);
      for(let j=0; j<hits.length; j+=2) inside.fill(1,y*W+hits[j],y*W+hits[j+1]);
    }
  }
  contour([
    [24,128],[46,112],[41,98],[53,82],[81,72],[92,47],[114,37],[153,38],
    [170,30],[205,34],[227,45],[241,43],[270,21],[296,25],[326,17],
    [360,20],[384,37],[396,48],[418,45],[446,30],[476,36],[488,30],
    [531,38],[543,51],[548,68],[570,74],[594,94],[589,108],[615,131],
    [612,156],[595,180],[602,202],[582,218],[546,230],[534,247],
    [507,249],[496,239],[469,252],[461,269],[472,290],[456,307],
    [426,321],[418,341],[394,356],[364,353],[348,371],[321,377],
    [294,370],[266,376],[240,367],[231,355],[208,341],[201,318],
    [183,310],[185,288],[170,278],[122,274],[113,258],[81,256],
    [68,243],[74,231],[50,223],[27,200],[36,180],[24,166],[16,149]
  ]);
  contour([[56,300],[71,293],[102,298],[110,312],[95,325],[65,323],[51,313]]);
  contour([[486,320],[504,305],[531,311],[550,306],[575,316],[578,332],
           [566,340],[530,344],[499,338]]);
  contour([[559,37],[571,28],[591,31],[598,39],[589,49],[570,47]]);
  contour([[22,57],[28,39],[49,38],[61,49],[48,58],[35,63]]);
  contour([[555,263],[579,254],[592,264],[581,273],[564,274]]);
  // Sheltered coves and outlying rocks at the two ends of the bay.
  contour([[-39,133],[-24,106],[2,104],[42,114],[48,183],[9,193],[-22,175]]);
  contour([[593,110],[642,98],[674,124],[674,150],[656,172],[602,191]]);
  contour([[-27,238],[-12,226],[7,231],[14,247],[-5,257],[-27,253]]);
  contour([[632,269],[650,254],[668,257],[678,275],[648,284]]);
  const distance = new Float32Array(length).fill(1000);
  for(let i=W+1;i<length-W-1;i++){
    if(inside[i]!==inside[i-1] || inside[i]!==inside[i-W]) distance[i]=0;
  }
  for(const direction of [1,-1]){
    let k=direction>0?W+1:length-W-2;
    for(let j=W+1; j<length-W-1; j++,k+=direction){
      const up=k-W*direction;
      distance[k]=min(distance[k],distance[up]+1,distance[k-direction]+1,
                      distance[up-1]+1.41,distance[up+1]+1.41);
    }
  }
  const d = new Float32Array(length), grass = new Uint8Array(length);
  const water = colours('15558a 166698 1979a5 208fb4 25a8be 2ec3c7 5cdbcc 86e9d8 b5f6df f7ffeb');
  const shore = colours('cb9561 e3ad70 f3ce82 f9e29b fff0b2');
  const cliff = colours('603e49 895244 a96247 c97c4b d99454 e9b767 f3d580');
  const lawn = colours(dry ? 'b07743 c88a45 d89c50 e1ac57 e9b962 eec96d f3d77e ffe2a3' :
                            '4e9442 6bab42 84be49 9ccb53 a8d85c b5de62 c2e974 d5f385');
  const trail = colours(dry ? 'b57f4d cf9757 e5b56d efc783 f8d894' :
                             'ad954a cea75b e3bd6c efcf81 fae096');
  for(let y=0,k=0;y<H;y++){
    for(let x=0;x<W;x++,k++){
      d[k]=(inside[k]?1:-1)*distance[k]+11*n(x/19,y/14)+5*n(x/7,y/6)+2*n(x/3,y/2);
    }
  }
  // The projection has a short vertical drop at south-facing shores.
  for(let y=0,k=0;y<H;y++){
    for(let x=0;x<W;x++,k++){
      const coast=d[k], surf=n(x/19,y/4), sand=n(x/34+70,y/20);
      const h=7+round(4*n(x/49,y/42)+3*n(x/14,y/9));
      let back=coast;
      for(let i=1;i<=h && i<=y;i++) back=max(back,d[k-i*W]);
      const depth=-back+surf*5+rand()*.45;
      let c;
      if(back<0){
        const chop = n(x/41,y/13)+.35*surf+.25*n(x/10,y/2);
        c=water[depth>31+chop*28? (chop<-.34?0:1) :
                depth>20+chop*13?2:depth>13+chop*10?3:depth>9?4:depth>5?5:depth>2?6:7];
        if ((depth>3 && depth<4 && surf>.04) || (depth>10 && depth<10.8 && surf>.25)) c=water[8];
        if (depth<.8) c=water[9];
      } else if(coast<0){
        let t = -coast/h;
        let z=3+floor(n(x/5,y/15)*4+n(x/11,y/16)*2+.75+rand()*.55-1.6*t);
        if(t>.79) z-=1;
        if(d[k-W]>0) z=2;
        c=cliff[max(0,min(6,z))];
        if(d[k+W]<0 && d[k-(h-1)*W]<0) c=water[8];
      } else if (coast<6+sand*7) {
        const band=coast-7*sand;
        c=shore[coast<1?1:coast<2?2:band<4?3:band<5?4:2];
      } else {
        const tufts = n(x/43,y/31)+n(x/18,y/11)*.5+n(x/6,y/4)*.26;
        const level=max(1,min(6,floor(4.3+tufts*3.1+rand()*.34)));
        grass[k]=level;
        c=lawn[coast<7+sand*7?6:level];
      }
      buffer[k]=c;
    }
  }
  for(let i=0;i<7400;i++){
    const x=int(W),y=int(H),k=x+y*W;
    if(d[k]<-11){
      const j = d[k]<-27?2:5;
      line(x,y,2+int(9),water[j+int(2)]);
      if(rand()<.24) line(x+2,y,1+int(3),water[j+2]);
      if(rand()<.033){
        line(x-1,y,3,water[9]); dot(x,y-1,water[8]); dot(x,y+1,water[8]);
      }
    } else if(d[k]>1 && !grass[k]) line(x,y,1+int(3),shore[1+int(4)]);
  }
  // Delicate, broken meadow texture. Use restrained contrast behind villagers.
  for(let i=0;i<33800;i++){
    const x=int(W),y=int(H),level=grass[x+y*W];
    if(!level) continue;
    const c=lawn[max(1,min(6,level+(rand()<.48?-1:1)))];
    line(x,y,1+int(4),c);
    if(rand()<.23){
      dot(x-1,y-1,c); dot(x+1,y-2,c);
      dot(x,y,lawn[min(7,level+1)]);
    }
  }
  // Roads fan out from the central market. Their width and edges vary.
  const roads=new Uint8Array(length);
  function path(points){
    points=points.map(([x,y])=>[X(x),Y(y)]);
    let [x,y]=points[0];
    for(const [u,v] of points.slice(1)){
      const steps=2*max(abs(u-x),abs(v-y));
      for(let j=0;j<steps;j++){
        const a=round(x+(u-x)*j/steps), b=round(y+(v-y)*j/steps);
        for(let dy=-9;dy<=9;dy++)for(let dx=-10;dx<=10;dx++){
          const k=a+dx+(b+dy)*W;
          roads[k]=max(roads[k],100-dx*dx-1.25*dy*dy);
        }
      }
      x=u;y=v;
    }
  }
  path([[-6,143],[39,154],[73,140],[111,146],[156,145]]);
  path([[483,145],[525,141],[565,156],[612,136],[650,147]]);
  path([[156,145],[187,147],[227,161],[255,161],[276,171],[297,184],[320,188]]);
  path([[483,145],[448,148],[419,160],[390,161],[365,176],[340,185],[320,188]]);
  path([[321,302],[337,302],[344,295],[342,272],[333,258],[322,247],[324,233],[320,211],[320,188]]);
  for(let k=0;k<length;k++) if(roads[k]){
    const x=k%W,y=floor(k/W);
    const r=roads[k]+n(x/10,y/8)*23+rand()*12;
    if(r>67) buffer[k]=trail[r<74?0:r<78?1:r<88?2:rand()<.06?4:3];
    else if(r>54 && rand()<.2) buffer[k]=trail[2];
  }

  // Brook retains a small spring during a drought. Keep the same random
  // sequence in both seasons, so a change of weather never moves a tree.
  const creek = y=>round(X(511)+6*sine((min(y,Y(240))-Y(218))*.14));
  const split = colours('33717a 188e9e 12afbd 39d2cf 81eade d2fbea fffff1');
  const pool = (x,y)=>((x-X(505))/24)**2+((y-Y(218))/19)**2;
  for(let y=Y(201);y<=Y(250);y++){
    for(let x=X(471);x<X(539);x++){
      const r=min((pool(x,y)-1)*8,y>Y(218)?abs(x-creek(y))-7:30)+
        2.8*n(x/7,y/5)+2*n(x/3,y/3);
      if(r>3 || (y>Y(229) && d[x+y*W]<-.2)) continue;
      const ripple=n(x/6,y/2)+rand()*.3;
      const bank=r+(dry?4:0);
      buffer[x+y*W]=bank>2?lawn[1]:bank>1?shore[2]:bank>0?split[0]:bank>-1?split[4]:
        split[ripple<-.2?1:ripple<.2?2:ripple<.5?3:4];
    }
  }
  {
    const x=creek(Y(244)), size=dry?4:9;
    oval(x,Y(259),2*size,4,water[6]); oval(x+2,Y(259),size+5,3,split[5]);
    oval(x+3,Y(259),size+3,2,water[5]);
    for(let a=-9;a<9;a++){
      const tint=2+int(4);
      for(let y=Y(243);y<Y(259);y++){
        const c=split[min(6,tint+(y<Y(246) || y>Y(256) || rand()<.22?1:0))];
        if(abs(a)<=size) dot(x+a,y,c);
      }
    }
    for(let a=0;a<37;a++) oval(x+int(2*size+3)-size-1,Y(256)+int(4),int(3)+1,int(2)+1,split[4+int(3)]);
  }

  // Hand-positioned peaks, with coloured facets following each ridge.
  const rock = colours(dry ? '5e4550 765154 985f51 b9785e cf8960 e7a767 f9c47f fcd9a0' :
                            '3c4855 555366 716575 8b7b79 a38c7d bea181 d5b98d f3dca7');
  const snow = colours('6286a0 82aac5 9cc5d9 bce4ed e6faf3 fffdf3 fffef9');
  function mountain(cx,top,h,w,hill=false) {
    cx=X(cx);top=Y(top);h=Y(h);w=round(w*25/18);
    for(let b=0;b<h+10;b++){
      for(let a=-w-10;a<=w+10;a++){
        const x=cx+a, y=top+b, t=b/h;
        const u=a/w;
        const bend = n(b/13,cx*.5)*.11*t;
        const rim = 4*n(x/6,y/12)+1.5*n(x/3,y/2)+7*t*n(x/15,y/12);
        const radial = (u+bend)/(t+.04);
        const edge = abs(u+bend)*w-.9*w*(t**1.18)-rim-1.6;
        if(edge>0 || b>h-9*abs(u)+6*n(x/16,y/7)+5*n(x/5,y/2)) continue;
        const f = radial + .1*n(x/4,y/7)+.08*n(x/7,y/14);
        let shade = f<-.73?6:f<-.6?3:f<-.45?4:f<-.27?5:f<-.12?6:f<0?4:
                    f<.21?2:f<.31?3:f<.52?1:f<.65?2:1;
        const fracture = n(f*11+y/44,cx/5+t*4)+.65*n(x/3,y/8);
        shade+=round(2.6*fracture);
        if(t>.73) shade+=round(4*n(x/16,y/6)-1);
        if(edge>-1) shade=1;
        const snowLine=.41 + n(f*4,cx/11)*.29+n(x/4,y/6)*.12+n(x/2,y/2)*.05;
        const snowy=!hill && t < (dry ? .68 : 1)*snowLine;
        const index=max(0,min(snowy?6:7,shade));
        dot(x,y,snowy?snow[index]:rock[index]);
        grass[x+y*W]=0;
      }
    }
  }
  mountain(221,54,38,39);
  mountain(407,45,46,47);
  mountain(276,34,52,48);
  mountain(354,23,56,48);
  mountain(306,11,83,72);
  mountain(340,48,48,43);
  mountain(256,59,32,31);

  mountain(127,221,34,32,true);
  mountain(104,228,20,20,true);
  mountain(150,236,19,21,true);
  const woods = (dry ? [
    '604031 824936 a76631 c38435 d8a345 eab74b f7da68',
    '67443c 844533 ac5836 d38238 e69536 f9b446 ffd663',
    '533a38 734433 97522e bc6931 d98639 f5ae4d ffd063',
    '49363c 693e3b 93423b c05434 dd6e32 f49341 fdb148',
    '554334 754e30 905c2b b37e30 d59838 ecb348 ffdd60'
  ] : [
    '194d41 196448 287d47 459a44 73b43e 9cd448 d2ef62',
    '1c5045 166144 1c7d49 27984b 49b444 78ce45 b4ec60',
    '214344 1f5c48 207351 25895a 34a761 63c868 9ee475',
    '74383e 954235 b85c30 d77831 ec9033 ffbc47 fee66b',
    '344b37 435e33 5a8036 83a132 b6c232 e6df43 f7f288'
  ]).map(colours);
  const wood = colours('452e34 6d4136 a1633d db995a');
  const leafy = [
    '       0000',
    '    0005664000',
    '   065665554340',
    '  0565554455430',
    '  04564454433200',
    ' 0644544443332320',
    ' 0554443343303220',
    '05444345443333210',
    '044335455433432210',
    '033343443233322110',
    ' 0322333322322210',
    ' 0231232221110110',
    '  01011011100000',
    '   000  000',
  ];
  const oak = [
    '     00000',
    '   005656400',
    '  06555554430',
    ' 0654454434420',
    ' 0543544343320',
    '064455445432210',
    '055444344432320',
    ' 03333243333210',
    ' 0223222332210',
    '  01221112110',
    '   000000000',
  ];
  const pine = [
    '       0',
    '      060',
    '      050',
    '     05430',
    '    0654320',
    '    0433320',
    '   054332210',
    '   021232100',
    '    0543200',
    '   05443320',
    '  0654332320',
    ' 042333322210',
    ' 000234212100',
    '   05443210',
    '  0543232320',
    ' 054433322210',
    ' 0533232223210',
    '04432223222110',
    ' 022121211100',
    '  001100110',
    '    00  00'
  ];
  const bush = [
    '  000 00',
    ' 06560550',
    '0565544540',
    '0444343320',
    ' 032323210',
    '  0111100'
  ];
  const boulder = [
    '    0000',
    '   077650',
    '  07665330',
    ' 066555320',
    '07554332220',
    '05643221210',
    ' 021111110',
    '  0000000'
  ];
  const pebbles = [' 0000','075420','043220',' 0000'];
  const shadeColours = colours(dry ? 'bd8141 a8683c 8c5734' : '7db449 5b9840 447536');
  function stamp(x,y,rows,pal) {
    const w=rows.reduce((m,r)=>max(m,r.length),0);
    for(let i=0;i<rows.length;i++){
      const row = rows[i];
      for(let j=0;j<row.length;j++){
        const p=row[j];
        if(p!==' ') dot(x+j-(w>>1),y+i+1-rows.length,pal[p]);
      }
    }
  }
  const fruit=colours('992d30 e63932 ffa74d');
  const plants = [];
  function tree(x,y,rows,pal) {
    plants.push({x,y,rows,pal});
  }
  function plant({x,y,rows,pal}) {
    const tall=rows.length>8;
    const size=tall?7:4;
    oval(x+3,y,size+2,tall?3:2,shadeColours[0]);
    oval(x+2,y,size,tall?2:1,shadeColours[1]);
    oval(x+1,y,size-2,1,shadeColours[2]);
    if(tall){
      for(let j=-6;j<=0;j++){
        line(x-2,y+j,5,wood[0]); line(x-1,y+j,3,wood[1]);
        dot(x-1,y+j,wood[2]);
      }
      line(x-3,y+1,7,wood[0]); line(x-1,y,2,wood[2]);
      stamp(x,y-3,rows,pal);
      if(rows!==pine && y>Y(245) && x>X(175) && x<X(478) && !dry) {
        for(const [a,b] of [[-4,-9],[2,-11],[3,-7]]) {
          line(x+a,y+b,2,fruit[1]);
          line(x+a,y+b+1,2,fruit[0]);
          dot(x+a,y+b,fruit[2]);
        }
      }
    } else stamp(x,y,rows,pal);
  }
  function clearing(u,y) {
    if(roads[u+y*W]) return true;
    const x=original(u);
    y=originalY(y);
    if((x<35||x>607)&&y>99&&y<168)return true;
    // Preserve two separate exclusion zones for paths and working areas.
    if((x-320)**2/43**2+(y-188)**2/34**2 < 1) return true;
    if(abs(x-320)<23 && y>183 && y<298) return true;
    if(y>=139 && y<=158 && x>157 && x<483) return true;
    if(x>=156 && x<=483 && abs(155-abs(x-320)*.94-(y-145))<17) return true;

    if((x-156)**2/91**2+(y-145)**2/60**2<1 ||
       (x-483)**2/91**2+(y-145)**2/60**2<1 ||
       (x-321)**2/93**2+(y-300)**2/60**2<1) return true;
    return false;
  }
  const blossom = colours('fff8cf ffc043 fd8361 fde2da f55b6e d8e8ff 879aff');
  for(let i=0;i<1200;i++){
    const x=int(W),y=int(H),pal=int(4);
    if(!grass[x+y*W] || clearing(x,y) && rand()<.85) continue;
    for(let j=0;j<4;j++){
      const a=x+int(13)-6,b=y+int(9)-4;
      if(!grass[a+b*W] || a>=X(471) && a<=X(539) && b>=Y(201) && b<=Y(250) || roads[a+b*W]) continue;
      line(a-1,b+1,3,lawn[1]); dot(a-1,b,lawn[2]);
      dot(a,b,blossom[(pal*2+int(2))%7]);
      dot(a+1,b-1,blossom[(pal*2+1)%7]);
    }
  }
  const grid=[];
  for(let i=0; i<18000; i++){
    const x=9+int(W-18),y=27+int(H-34),k=x+y*W;
    if(d[k]<10 || !grass[k]) continue;
    const mass=n(x/48,y/33)+.45*n(x/17,y/19);
    const tall=rand()>.42;
    if(mass<-.14 && rand()<.86) continue;
    if(clearing(x,y) || tall && (clearing(x,y-15) || clearing(x-7,y) || clearing(x+7,y))) continue;
    if((pool(x,y-6)<1.95 || (abs(x-creek(y))<15 && y>Y(211) && y<Y(267)))) continue;
    if(x>X(200) && x<X(430) && y<Y(95-max(0,abs(original(x)-314)-15)*.27)) continue;
    if(grid.some(p=>abs(p.x-x)<(tall&&p.tall?11:7) && abs(p.y-y)<(tall&&p.tall?8:6))) continue;
    grid.push({x,y,tall});
    const conifer=(y<Y(102) && x>X(204) && x<X(418)) || (y<Y(245) && n(x/93+44,y/82)>.21);
    const autumn=x<333 && y<Y(256) && n(x/44,y/53)>.01;
    const species=autumn?(rand()<.72?3:4):conifer?(rand()<.68?2:1):
                  rand()<.26?1:rand()<.91?0:4;
    const stone=rand()<((y<Y(102) && x>X(204) && x<X(418)) || (y>200 && x<150) ? .27 : .16);
    const shape=stone?(rand()<.54?boulder:pebbles):tall?(conifer?pine:rand()<.45?oak:leafy):bush;
    tree(x,y,shape,stone?rock:woods[species]);
  }
  plants.sort((a,b)=>a.y-b.y).forEach(plant);
  // Reefs. Small pale ripples set the rocks into the water.
  for(let i=0;i<240;i++){
    const x=10+int(W-20), y=10+int(H-20),k=x+y*W;
    if(d[k]>-14 || d[k]<-41 || y>Y(230) && x>X(470) && x<X(550) && y<Y(273)) continue;
    oval(x+1,y+1,7,1,water[6]); line(x+3,y+2,6,water[8]);
    stamp(x,y,rand()<.61?pebbles:boulder,rock);
  }
  ctx.putImageData(image,0,0);
};
