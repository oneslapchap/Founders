/* Tick numbers are one-based in the recording, including birth and due dates. */
window.islandClock=(()=>{
  const unit=window.CRUMB_RECORDING?.[0]?.calendar||'day';
  const monthly=unit==='month',months='Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split(' ');
  const year=tick=>Math.ceil(tick/12);
  function date(tick,compact=false){
    if(monthly)return (compact?'Y':'Year ')+year(tick)+' · '+months[(tick-1)%12];
    return (unit==='year'?(compact?'Y':'Year '):(compact?'D':'Day '))+tick;
  }
  function season(tick,progress){
    return monthly?Math.floor(((tick+9)%12)/3):Math.min(3,Math.floor(progress*4));
  }
  return {unit,monthly,year,date,season};
})();
