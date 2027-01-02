/*
 * Island painter. Keep buildings at native pixel scale as the valley widens.
 * Separate, fixed scenery seed so drawing never consumes the agents' RNG.
 */
const mapScale=Math.sqrt(5);
window.islandMap = {
  // Logical waypoints are shared with the actor paths and the coastal props.
  width:Math.round(1536*mapScale), height:Math.round(900*mapScale), scale:mapScale,
  x:u=>Math.round((768+(u-320)*2.12)*mapScale), y:v=>Math.round(v*2.25*mapScale),
  original:px=>320+(px/mapScale-768)/2.12, originalY:y=>y/mapScale/2.25
};
window.paintIsland = function paintIsland(ctx, dry = false) {
  const {width:W,height:H,x:X,y:Y,original,originalY} = window.islandMap, length = W * H;
  const image = ctx.createImageData(W, H);
  const buffer = new Uint32Array(image.data.buffer);
  let seed = 81567;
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
  // Two headlands shelter the lake. Terraced orchards fill the south coast.
  contour([
    [-24,173],[-12,140],[20,132],[15,111],[47,86],[72,83],[82,61],
    [120,49],[152,59],[177,50],[184,26],[233,13],[267,27],[288,54],
    [318,47],[335,59],[358,42],[382,45],[415,20],[464,14],[487,43],
    [483,66],[509,71],[533,59],[565,66],[587,110],[623,106],[649,133],
    [638,151],[662,181],[638,200],[621,233],[584,242],[550,227],[534,241],
    [520,263],[494,268],[488,297],[459,321],[461,348],[418,375],[377,364],
    [352,382],[292,376],[272,356],[246,369],[203,350],[191,316],[167,306],
    [149,276],[134,274],[114,302],[69,314],[35,287],[42,260],[21,231],
    [31,216],[-5,207]
  ]);
  contour([[5,48],[44,29],[69,46],[55,60],[22,76],[3,66]]);
  contour([[585,47],[615,28],[642,42],[637,68],[610,81],[593,70]]);
  contour([[545,294],[575,278],[615,302],[611,338],[580,348],[548,332]]);
  contour([[480,349],[499,338],[518,343],[510,367],[487,368]]);
  contour([[111,351],[138,330],[166,348],[154,370],[122,371]]);
  contour([[-18,316],[-1,308],[13,328],[4,341],[-19,336]]);
  contour([[630,262],[653,253],[664,277],[643,282]]);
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
                            '328756 509f55 74b955 8bcb5a a1d860 b1e16b c6ec79 e0f99a');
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
  for(let i=0;i<15000;i++){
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
  for(let i=0;i<71000;i++){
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
  // The market sits at the fork of the lake trail and the southern road.
  path([[0,172],[41,164],[74,147],[104,152],[133,143],[164,150],[182,166],
        [206,162],[228,170],[255,172],[269,188],[295,201],[320,198],
        [349,203],[371,187],[386,170],[412,170],[444,157],[472,154],
        [507,145],[533,153],[558,143],[586,150],[620,139],[634,137]]);
  path([[95,156],[86,180],[105,207],[136,206],[169,210],[210,205],[228,170]]);
  path([[551,147],[564,178],[542,207],[504,206],[476,212],[434,202],[412,170]]);
  path([[170,154],[186,126],[207,112],[235,121],[254,141],[246,158],[228,170]]);
  path([[412,170],[392,139],[405,116],[424,112],[458,125],[472,154]]);
  path([[320,198],[314,219],[320,247],[307,273],[311,288],[320,304],
        [338,316],[370,320],[408,304],[435,277],[448,241],[434,202]]);
  path([[320,304],[291,314],[257,313],[231,296],[219,266],[189,242],[169,210]]);
  path([[189,242],[155,247],[114,265],[84,285]]);
  path([[448,241],[475,229],[497,231],[511,235],[544,209]]);
  path([[254,141],[275,153],[303,160],[320,188],[320,198]]);
  path([[303,160],[332,155],[366,147],[392,139]]);
  path([[333,315],[315,335],[318,367]]);
  for(let a=0;a<6.3;a+=.1){
    const u=320+18*Math.cos(a),v=194+11*sine(a);
    path([[320,194],[u,v]]);
  }
  for(let k=0;k<length;k++) if(roads[k]){
    const x=k%W,y=floor(k/W);
    const r=roads[k]+n(x/10,y/8)*23+rand()*12;
    if(r>67) buffer[k]=trail[r<74?0:r<78?1:r<88?2:rand()<.06?4:3];
    else if(r>54 && rand()<.2) buffer[k]=trail[2];
  }

  // Spring-fed lagoon, with a small wooded island and a ford on the east.
  const teal=colours('175e7c 157d99 129eb4 26bfca 4bdcd3 88eee0 e8fff1');
  for(let y=Y(58);y<Y(272);y++){
    for(let x=X(238);x<X(552);x++){
      const u=original(x), v=originalY(y),k=x+y*W;
      const basin=Math.hypot((u-313)/65,(v-107)/39);
      const islet=Math.hypot((u-330)/14,(v-101)/10);
      const inlet=Math.hypot((u-267)/22,(v-117)/19);
      const stream=abs(u-510-9*sine((v-235)/13));
      const spring=Math.hypot((u-502)/18,(v-216)/9);
      let depth=max(min(max((1-basin)*70,(1-inlet)*40),(islet-1)*23),
                    (1-spring)*28,v>215?14-2*stream:-50);
      depth+=n(x/19,y/13)*10+n(x/4,y/5)*3;
      if(depth< -5||d[k]<0)continue;
      grass[k]=0;
      const level=depth+(dry?-3:0)+n(x/12,y/3)*3;
      buffer[k]=level< -2?lawn[1]:level<0?shore[2]:level<2?teal[6]:
        teal[level<4?5:level<9?4:level<15?3:level<22?2:level<30?1:0];
      if(level>6&&n(x/6,y*2)>.41)buffer[k]=teal[level>20?2:5];
    }
  }

  // Hand-positioned peaks, with coloured facets following each ridge.
  const rock = colours(dry ? '5e4550 765154 985f51 b9785e cf8960 e7a767 f9c47f fcd9a0' :
                            '3c4855 555366 716575 8b7b79 a38c7d bea181 d5b98d f3dca7');
  const snow = colours('6286a0 82aac5 9cc5d9 bce4ed e6faf3 fffdf3 fffef9');
  function mountain(cx,top,h,w,hill=false) {
    cx=X(cx);top=Y(top);h=Y(h);w=round(w*2.12*mapScale);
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
  mountain(196,37,44,36);
  mountain(260,42,37,32);
  mountain(228,10,69,55);
  mountain(246,49,35,27);
  mountain(407,35,45,38);
  mountain(449,13,62,47);
  mountain(470,38,43,33);
  mountain(427,51,33,27);
  mountain(60,223,46,31,true);
  mountain(85,243,21,23,true);
  mountain(583,294,34,23,true);
  const cherry=colours('843a5e b54c6b d76b83 f58c9c ffafb1 ffd0c6 fff0db');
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
    const west=min(x,640-x);
    if(west<35 && y>118&&y<188)return true;
    if(west>82 && west<235 && y>96 && y<194)return true;
    if(west>41 && west<121 && y>165 && y<207)return true;
    if(abs(x-320)<112 && y>219 && y<268)return true;
    if((x-320)**2/52**2+(y-195)**2/32**2 < 1)return true;
    if((x-320)**2/100**2+(y-302)**2/40**2 < 1)return true;
    if((x-313)**2/17**2+(y-165)**2/14**2 < 1)return true;
    return false;
  }
  const blossom = colours('fff8cf ffc043 fd8361 fde2da f55b6e d8e8ff 879aff');
  for(let i=0;i<2600;i++){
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
  const crowded=new Uint8Array(length);
  for(let i=0; i<36000; i++){
    const x=9+int(W-18),y=27+int(H-34),k=x+y*W;
    if(d[k]<10 || !grass[k]) continue;
    const mass=n(x/48,y/33)+.45*n(x/17,y/19);
    const tall=rand()>.42;
    if(mass<-.14 && rand()<.86) continue;
    if(clearing(x,y) || tall && (clearing(x,y-15) || clearing(x-7,y) || clearing(x+7,y))) continue;
    if(crowded[k])continue;
    const rx=tall?11:7,ry=tall?8:6;
    for(let row=y-ry;row<=y+ry;row++)
      crowded.fill(1,row*W+x-rx,row*W+x+rx+1);
    const conifer=(y<Y(102) && x>X(204) && x<X(418)) || (y<Y(245) && n(x/93+44,y/82)>.21);
    const autumn=x<333 && y<Y(256) && n(x/44,y/53)>.01;
    const species=autumn?(rand()<.72?3:4):conifer?(rand()<.68?2:1):
                  rand()<.26?1:rand()<.91?0:4;
    const stone=rand()<((y<Y(102) && x>X(204) && x<X(418)) || (y>200 && x<150) ? .27 : .16);
    const shape=stone?(rand()<.54?boulder:pebbles):tall?(conifer?pine:rand()<.45?oak:leafy):bush;
    const pink=!dry && ((y<Y(170)&&x>X(220)&&x<X(400)) || n(x/97,y/76)>.25);
    tree(x,y,shape,stone?rock:pink?cherry:woods[species]);
  }
  plants.sort((a,b)=>a.y-b.y).forEach(plant);
  // Reefs. Small pale ripples set the rocks into the water.
  for(let i=0;i<440;i++){
    const x=10+int(W-20), y=10+int(H-20),k=x+y*W;
    if(d[k]>-14 || d[k]<-41 || y>Y(230) && x>X(470) && x<X(550) && y<Y(273)) continue;
    oval(x+1,y+1,7,1,water[6]); line(x+3,y+2,6,water[8]);
    stamp(x,y,rand()<.61?pebbles:boulder,rock);
  }
  ctx.putImageData(image,0,0);
};
