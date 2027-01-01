// Small coastal landmarks. Integer brush strokes keep the sails crisp at every angle.
(() => {
  const ink='#332c42', cedar='#81412d', oak='#d38343', straw='#ffc452',
    linen='#fff8d5', shade='#d6ac80', red='#dc3843', blue='#306cb4';
  function mill(r,x,y,t){
    r(x-17,y,39,3,'#49362d52');
    for(let i=0;i<31;i++){
      const w=14-Math.floor(i/7);
      r(x-w,y-i,2*w+1,1,ink);
      r(x-w+1,y-i,2*w-1,1,shade);
      r(x-w+2,y-i,w+3,1,linen);
      if(i%9===0){r(x-w-1,y-i,2*w+3,3,cedar);r(x-w,y-i,2*w,1,oak);}
    }
    r(x-6,y-9,9,10,cedar);r(x-5,y-8,7,9,ink);r(x-4,y-8,2,9,oak);
    r(x+6,y-16,4,6,ink);r(x+7,y-15,2,3,straw);
    for(let i=0;i<14;i++){
      const w=15-i;
      r(x-w-1,y-30-i,2*w+3,2,ink);
      r(x-w,y-30-i,2*w,1,i%3?'#ac3541':cedar);
      r(x-w,y-30-i,w,1,i%3?'#ff7852':red);
    }
    for(let blade=0;blade<4;blade++){
      const angle=t*.64+.7+blade*Math.PI/2, u=Math.cos(angle),v=Math.sin(angle);
      for(let i=0;i<28;i++)for(let j=0;j<=(i<9?1:6);j++){
        const color=j<2||j===6||i===27||i===9?cedar:i%5===0?shade:linen;
        r(x+Math.round(i*u-j*v),y-27+Math.round(i*v+j*u),2,2,color);
      }
    }
    r(x-3,y-30,7,7,ink);r(x-2,y-29,5,5,oak);r(x-1,y-29,3,3,straw);
  }
  function beacon(r,x,y,t){
    r(x-17,y,38,3,'#31445061');
    for(let h=0;h<36;h++){
      const w=11-Math.floor(h/8), stripe=Math.floor(h/8)%2;
      r(x-w,y-h,w*2+1,1,ink);
      r(x-w+1,y-h,w*2-1,1,stripe?'#af3441':'#9ab1c1');
      r(x-w+1,y-h,w+3,1,stripe?red:linen);
      if(stripe)r(x-w+2,y-h,3,1,'#ff815e');
    }
    r(x-4,y-8,7,9,ink);r(x-3,y-7,4,8,cedar);
    for(const h of [17,30]){r(x-2,y-h,4,6,ink);r(x-1,y-h+1,2,3,straw);}
    r(x-10,y-38,21,4,ink);r(x-9,y-38,19,1,oak);
    r(x-7,y-50,15,12,ink);r(x-5,y-48,11,9,straw);
    r(x-5,y-48,5,9,linen);r(x,y-48,1,9,cedar);
    for(let j=0;j<8;j++){r(x-9+j,y-50-j,19-j*2,1,ink);r(x-8+j,y-50-j,16-j*2,1,red);}
    r(x,y-61,1,5,ink);
    const glint=Math.round(5*Math.sin(t*1.6));
    r(x+glint-2,y-44,5,1,'white');r(x+glint,y-46,1,5,'white');
  }
  function boat(r,x,y,t,color){
    y+=Math.round(1.5*Math.sin(t*2+x));
    r(x-17,y+2,37,2,'#0e578e88');r(x-24,y+3,13,1,'#a4f6e1');
    r(x+9,y+4,10,1,'#70dbdb');r(x-2,y-32,2,31,ink);
    r(x,y-31,10,4,color);r(x,y-31,6,1,linen);
    for(let h=0;h<20;h++){
      const w=1+Math.floor(h*.65);
      r(x-2-w,y-26+h,w,1,h>16?color:linen);
      r(x-3-w,y-26+h,1,1,shade);
      if(h>4)r(x+1,y-26+h,w-3,1,h>16?shade:linen);
    }
    for(let j=0;j<7;j++){
      r(x-17+j,y-6+j,35-2*j,1,ink);
      if(j<5)r(x-15+j,y-5+j,31-2*j,1,j===0?straw:j===2?oak:cedar);
    }
  }
  function garden(r,x,y,dry){
    for(let row=0;row<3;row++){
      const v=y+row*6;
      r(x-18,v,38,5,'#884636');r(x-17,v,36,2,'#d58a45');
      for(let i=-14;i<18;i+=7){
        r(x+i-2,v-1,5,4,dry?'#a95b31':'#2f7240');
        r(x+i-1,v-2,3,3,dry?straw:'#a9dd45');
        r(x+i,v+1,3,2,row===1?'#ff6452':straw);
      }
    }
    for(const dir of [-1,1]){
      const u=x+dir*22;
      r(u-1,y-4,3,23,cedar);r(u,y-4,1,23,oak);
      for(let v=-7;v<=15;v+=10){
        r(u-2,y+v,5,8,cedar);r(u-1,y+v,3,6,oak);r(u-1,y+v,3,2,linen);
      }
    }
  }
  function jetty(r,x,y,length){
    r(x-9,y,20,length+1,'#153e5777');
    for(let i=0;i<length;i+=4){
      r(x-8,y+i,16,4,cedar);r(x-7,y+i,14,3,oak);
      r(x-6,y+i,8,1,shade);
      if(i%16===0)for(const d of [-9,6]){
        r(x+d,y+i-4,4,9,ink);r(x+d+1,y+i-3,2,7,cedar);
        r(x+d+1,y+i-3,2,2,straw);
      }
    }
  }
  window.paintCoast=(r,t,dry)=>{
    const {x:X,y:Y}=window.islandMap;
    mill(r,X(254),Y(290),t);
    mill(r,X(398),Y(291),-t);
    for(const u of [238,266,371,399]){
      garden(r,X(u),Y(298),dry);
      garden(r,X(u),Y(318),dry);
    }
    beacon(r,X(627),Y(138),t);
    beacon(r,X(30),Y(57),-t);
    jetty(r,X(300),Y(128),62);
    jetty(r,X(317),Y(366),58);
    jetty(r,X(82),Y(301),48);
    boat(r,X(282)+Math.round(20*Math.sin(t*.16)),Y(111),t,red);
    boat(r,X(344)+Math.round(13*Math.sin(t*.12)),Y(122),t,blue);
    boat(r,X(105)+Math.round(22*Math.sin(t*.09)),Y(323),t,red);
    boat(r,X(538)+Math.round(24*Math.sin(t*.13)),Y(278),t,blue);
    for(let i=0;i<24;i++){
      const x=X(310)+Math.round(103*Math.sin(i*42.5)+3*Math.sin(t+i));
      const y=Y(110)+Math.round(43*Math.sin(i*15.3));
      if(x>X(310)&&x<X(350)&&y<Y(115))continue;
      r(x,y,4+Math.round(3*Math.sin(i+t)),1,'#cefff688');
    }
  };
})();
