(function(){
  'use strict';
  const ink='#222f40';
  const icons={
    wood:['.........kkk.','.......kkTOOk','.....kkTTooOk','...kkTTToook.','.kkTTTooook..','kOOTToookk...','kYYOkoook....','kYOkOok......','.kkk.k.......'],
    sword:['.........kk','........kwk','.......kwWk','......kwWk.','..k..kwWk..','..kkkwWk...','...kYWk....','...kOk.k...','..kok..kk..','.kok.......','kkk........'],
    shield:['....kkk....','.kkkYYYkkk.','kYYbbYbbYYk','kYbbbYbbbYk','kYbbbYbbbYk','kYbbwwwbbYk','kYbbbYbbbYk','.kYbbYbbYk.','..kYbYbYk..','...kkYkk...','.....k.....'],
    logo:['.......ggg..gg...','......gGGgggGg...','.......gglGGg....','.........gg......','.....kkkkkkk.....','...kkOYYYOook....','..kYwYOOYYOook...','.kYOwYYOOYYOook..','kYwYOYYYOYYYOook.','kYwwYYYYYYYYYoook','kYYYYYYYkYYYkokok','kOYYYYYYkYYYkokok','koOYPPYYYYPPPook.','.kooOYYYYYYOoook.','..kkoOOOOOoookk..','....kkkkkkkkk....'],
    bread:['....kkkkk...','..kkYYOOOk..','.kYwOYYOOOk.','kYYwYOYYOook','kYYYYYYYYOok','kOYYYYYYOOok','.koOOOOoook.','..kkkkkkkk..'],
    crate:['.....kkkkk.....','...kkRRwRRkk...','..kRRwwwRRRRk..','.kRRwwwRRRRRRk.','.kkkkkkkkkkkkk.','..k....k....k..','...k...k...k...','....k..k..k....','...kkkkkkkkk...','...kYOOOOOYk...','...kOYoooYOk...','...koOYwYOok...','...kooOYOook...','...kYYYYYYYk...','...kkkkkkkkk...'],
    sun:['......O......','..O...O...O..','...O.....O...','....OOOOO....','...OYYYYYO...','...OYYwYYO...','OO.OYYYYYO.OO','...OYYYYYO...','...OOYYYOo...','....OOOOO....','...O.....O...','..O...O...O..','......O......'],
    dry:['.......o.......','...o...o...o...','....o.....o....','......ooo......','....ooYYOoo....','....oYwYYOo....','...oYwYYYYOo...','.o.oYYYYYYOo.o.','...oOYYYYOOo...','....oOOOooo....','......ooo......','..kkkk..kkkkkk.','.kOooOkkOYoooOk','kkkOkOYkOOkkkkk','...k.kk.k.k....'],
    theft:['......kkkk...','.....kWWWWk..','....kWkkWWk..','....kWk.kWk..','.....kk.kWk..','..kkkkkkkkkk.','.kppBBBBBBBk.','kpppBBkkkkkkk','kpBBBkwwkkwwk','kBBkkkwwkkwwk','kBkkkkkkkkkkk','.kkTTTTTTTTk.','..kkttttttk..','....kkkkkk...'],
    flask:['....kkkkk....','....kwwwk....','.....kwk.....','.....kwk.....','....kwwwk....','....kwWwk....','...kwwwwWk...','...kwpppWk...','..kwpwwwppk..','.kwpPpPpPPPk.','.kpPpwPPPPPk.','.kPPPPPPPPPk.','..kkkkkkkkk..'],
    heart:['.kkk..kkk.','kRRRkkRRRk','kRwRRRRRRk','kRRRRRRRrk','.krRRRRrk.','..krRRrk..','...krrk...','....kk....'],
    skull:['..kkkkkk..','.kwwwwwwk.','kwwwwwwwwk','kwkkwwkkwk','kwkkwwkkwk','.kwwkkwwk.','..kwwwwk..','..kwkkwk..','..kkkkkk..'],
    hammer:['....kkkk...','...kWwWWk..','..kWwWWWBk.','...kWWBBBWk','....kBBBWk.','...kokkkk..','..koOk.....','.koOk......','koOk.......','kok........','.k.........'],
    people:['.....kkk.....','....kYYYk....','.kk.kTTTk.kk.','kOokktTtkkooK','kTTk.kkk.kTTk','.kk.krrrk.kk.','kBkkRRwRRkkGk','kBBkRRRRRkGGk','kkkkrRRRrkkkk','...kkkkkkk...'],
    castle:['......krrr....','......kRRrr...','......k.......','.k.k.kYk..k.k.','kWkWkYYYkkWkWk','kWWBkYYYkBWWWk','.kWkkkkkkkkWk.','.kWkWwwwwkWk.','.kWkWkkkkkWk.','.kWkWkoookWk.','kWWWkoooookWWk','kkkkkkkkkkkkkk'],
    scroll:['..kkkkkkkkkk.','.kYYYYYYYYYYk','kYkwwwwwwwkYk','kkkwooooowkkk','..kwwwwwwwk..','..kwoooowwk..','..kwwwwwwwk..','..kwooooowk..','..kwwwwwwwk..','.kkkkkkkkwk..','kYYYYYYYYkk..','.kkkkkkkkk...'],
    flag:['.kkk.........','.kYk.kkk.....','.kkkkaaakkkkk','..kkaaAaaaaak','..kkaaAAAAaak','..kkkaaaaAAak','..kk.kkkaaakk','..kk....kkk..','..kk.........','..kk.........','..kk.........','..kk.........','.kkkk........'],
    rain:['....kkkkk....','...kwwwwwk...','.kkwwwwwwwkk.','kwwwwwwwwwwWk','kWWWWWWWWWWWk','.kkkkkkkkkkk.','...b...b..b..','..b...b..b...','....b...b....','...b...b.....']
  };
  const lines={
    play:'M6 4v16l13-8z',pause:'M6 5h4v14H6zM14 5h4v14h-4z',
    reset:'M4 10a8 8 0 1 1 1 7M4 4v6h6',
    fast:'M4 6l7 6-7 6M13 6l7 6-7 6',
    exit:'M19 12H4m6-6-6 6 6 6',
    book:'M12 6q-4-3-10-1v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
    gear:'M10 2h4l.7 2.5 2 .8 2.4-1.1 2.1 3.2-1.6 2 .4 2.3 2 1.6-1.1 3.7-2.7.1-1.6 1.7.1 2.2-4.1 1-1.5-2-2.3-.5-2.1 1L4 18l1.1-2.4-.7-2L2 12.5l.5-4 2.7-.4 1.5-2L6.5 4z M15.5 12a3.5 3.5 0 1 1-7 0 3.5 3.5 0 1 1 7 0',
    expand:'M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6'
  };
  function svg(name,color){
    if(lines[name]){
      const fill=['pause','play'].includes(name);
      return '<svg viewBox="0 0 24 24" fill="'+(fill?'currentColor':'none')+'" stroke="currentColor" stroke-width="'+(fill?1:2.5)+'" stroke-linecap="round" stroke-linejoin="round"><path d="'+lines[name]+'"/></svg>';
    }
    const p={k:ink,K:ink,w:'#fff9e0',Y:'#ffdb65',O:'#f5a536',o:'#ae5c32',g:'#266545',G:'#52b965',l:'#a5e865',P:'#d38aff',p:'#9560d2',R:'#f76951',r:'#bd3c3a',b:'#359de5',B:'#415172',W:'#b4ced5',T:'#ffd598',t:'#c58050',a:color||'#e6684b',A:'#ffffff70'};
    const rows=icons[name]||icons.flag, width=Math.max(...rows.map(s=>s.length));
    const groups={};
    rows.forEach((s,y)=>[...s].forEach((ch,x)=>{
      if(p[ch])groups[ch]=(groups[ch]||'')+'M'+x+' '+y+'h1v1h-1Z';
    }));
    return '<svg viewBox="0 0 '+width+' '+rows.length+'" shape-rendering="crispEdges">'+Object.entries(groups).map(([k,d])=>'<path fill="'+p[k]+'" d="'+d+'"/>').join('')+'</svg>';
  }
  window.icon=(n,c)=>'<i aria-hidden="true">'+svg(n,c)+'</i>';
  document.querySelectorAll('[data-i]').forEach(n=>n.innerHTML=svg(n.dataset.i));
  // Original block lettering, drawn on a nine-pixel grid.
  const glyphs={
    C:[30,51,48,48,48,48,48,51,30],r:[0,0,55,59,48,48,48,48,48],u:[0,0,51,51,51,51,51,55,27],
    m:[0,0,246,219,219,219,219,219,219],b:[48,48,62,51,51,51,51,51,62],
    I:[63,12,12,12,12,12,12,12,63],s:[0,0,31,48,56,30,7,3,62],l:[12,12,12,12,12,12,12,12,14],
    a:[0,0,30,3,31,51,51,51,31],n:[0,0,62,51,51,51,51,51,51],d:[3,3,31,51,51,51,51,51,31]};
  let x=0,path='';
  for(const a of 'Crumb Island'){
    if(a===' '){x+=4;continue;}
    const bits=a==='m'?8:6;
    if(a==='l')x-=2;
    glyphs[a].forEach((row,y)=>{for(let j=0;j<bits;j++)if(row&(1<<(bits-j-1)))path+='M'+(x+j)+' '+y+'h1v1h-1Z';});
    x+=a==='l'?6:bits+1;
  }
  document.querySelector('#word').innerHTML='<svg viewBox="0 0 '+x+' 10" shape-rendering="crispEdges"><path fill="#d2b88a" transform="translate(0 1)" d="'+path+'"/><path fill="'+ink+'" d="'+path+'"/></svg>';
})();
