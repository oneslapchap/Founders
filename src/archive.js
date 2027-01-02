window.createArchive=({$,open,replay,story,escape,team,paint,colors,year})=>{
  const {camps,scale,coast,river,path,station,airport}=islandLayout;
  const last=replay.length-1;
  function atlas(w){
    const g=$('chart').getContext('2d');
    g.setTransform(4,0,0,4,450,304);
    function line(points,color,width,fill=false){
      g.beginPath();
      points.forEach(([x,z],i)=>i?g.lineTo(x,z):g.moveTo(x,z));
      g.lineWidth=width;g.strokeStyle=color;g.stroke();
      if(fill){g.fillStyle=fill;g.fill();}
    }
    function mark([x,z],label,color){
      g.fillStyle=color;g.fillRect(x-1,z-1,2,2);
      g.fillStyle='#243744';g.font='bold 3.6px sans-serif';g.textAlign='center';
      g.fillText(label,x,z-2.5);
    }
    g.fillStyle='#79c6d6';g.fillRect(-113,-76,226,155);
    line(Array.from({length:129},(_,i)=>{
      const t=i*Math.PI/64,r=coast(t)*scale;
      return [20*r*Math.cos(t),14*r*Math.sin(t)];
    }),'#f6d795',2,'#b8d678');
    for(let k=0;k<3;k++){
      const n=k===2?22:65;
      line(Array.from({length:2*n+1},(_,j)=>river(k,j-n)),'#53afc9',1.8);
    }
    (w.camps||[]).forEach((c,k)=>{
      const [x,z]=camps[k],pop=w.agents.filter(a=>a.alive&&team(a)===k).length;
      const tint=paint[k];
      const homes=c.buildings?.length||0;
      for(let j=0;j<homes;j++){
        g.fillStyle=tint;g.fillRect(x-5+2*(j%5),z-4-1.6*Math.floor(j/5),1.6,1.3);
      }
      for(let i=0;i<c.roads;i++)line(path(k,c,i),'#a76a37',.75);
      if(c.crossing)line(path(k,c,0).slice(1,3),'#502a1d',1.2);
      if(c.rail)line([station(k),[0,9]],'#314152',.64);
      if(c.station)mark(station(k),'Rail',tint);
      if(c.airport)mark(airport(k),'Airport',tint);
      mark([x,z+2],colors[k]+' · '+pop,tint);
    });
    for(const [name,point] of Object.entries({fields:[0,19],forest:[-51,-7],ford:river(1,6)}))
      mark(point,name,paint[w.land?.[name]]||'#fff3cb');
  }
  function browse(map){
    const {date,season,monthly}=window.islandClock;
    open(map?'Historic map':'The Island Gazette',
      '<div class="edition"><output id="edition"></output><input aria-label="Edition" type="range" id="years" min="1" max="'+last+'" value="'+year()+'"><button id="watch">Watch</button></div><div id="issue"></div>');
    function show(){
      const n=+$('years').value,w=replay[n],row=w.log[n-1];
      $('edition').textContent=date(row.day);
      const watch=j=>{$('modal').close();story.setMontage(false);story.visit(n-1,j);};
      $('watch').onclick=()=>watch(0);
      if(map){
        $('issue').innerHTML='<canvas id="chart" width="900" height="620"></canvas><p>Town numbers show population. Colored squares show ownership. Brown roads cross rivers at fords or bridges. Dark lines connect stations to the central junction.</p>'+
          (w.camps||[]).map((c,k)=>'<p><strong>'+colors[k]+'</strong> · '+(c.buildings?.length||0)+' buildings · '+(c.roads||0)+' roads · '+(c.train||0)+' trains · '+(c.flight||0)+' flights received</p>').join('');
        atlas(w);
      }else{
        $('issue').innerHTML='<div class="gazette"><div>ISLAND EDITION &nbsp; ◆ &nbsp; '+row.population+' RESIDENTS</div>'+
          (row.forecast?'<p>'+(monthly?escape(row.forecast[season(row.day)]):row.forecast.map(escape).join(' · '))+'</p>':'')+
          story.all[n-1].map(s=>'<button><strong>'+escape(story.titles[s.kind]||s.kind)+'</strong>'+escape(s.line)+'</button>').join('')+'</div>';
        $('issue').querySelectorAll('button').forEach((el,j)=>el.onclick=()=>watch(j));
      }
    }
    $('years').oninput=show;show();
  }
  for(const id of ['paper','atlas']){
    $(id).disabled=!last;
    $(id).onclick=()=>browse(id==='atlas');
  }
};
