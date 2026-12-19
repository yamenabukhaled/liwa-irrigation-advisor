const {farms,totals:T,past,weather}=DATA;
const nf=new Intl.NumberFormat('en-US',{maximumFractionDigits:1});
const num=n=>nf.format(n);
const litres=n=>num(n)+' L';
const fmt=(s,options={day:'numeric',month:'short'})=>new Date(s+'T12:00:00Z').toLocaleDateString('en-GB',{...options,timeZone:'UTC'});
const week=fmt(weather[0][0])+' – '+fmt(weather[6][0]);
const short=n=>Math.abs(n)>=1e6?(n/1e6).toFixed(2)+'M':Math.abs(n)>=10000?(n/1000).toFixed(1)+'K':num(n);
const cap=s=>s[0].toUpperCase()+s.slice(1);
const sum=(arr,fn)=>arr.reduce((a,f)=>a+fn(f),0);
const count=(key)=>farms.filter(f=>f.risk===key).length;
const compareRisk=(a,b)=>['critical','warning','clear','unknown'].indexOf(a.risk)-['critical','warning','clear','unknown'].indexOf(b.risk)
  ||(b.delta>=3)-(a.delta>=3)||(b.delta>=3?b.delta-a.delta:b.ec-a.ec)||a.net-b.net;
const attention=farms.filter(f=>f.alerts.length).sort(compareRisk);
const behavior=f=>f.net<0?'Below':f.usual<=1.05*f.need?'Close':'Above';
const states={Above:'Above demand',Close:'Near demand',Below:'Below demand'};
const state={view:'overview',list:'Attention',query:'',method:'',risk:'',water:'',reason:'',topic:'Water use',chartMethod:'',farm:null,detail:'Summary',reach:1000,adherence:80};
const sheet=$('#sheet'),left=$('#left'),analytics=$('#analytics'),region=$('#region');
const arrow='<span aria-hidden="true" class="arrow">→</span>';
const btn=(action,text,cls='link')=>'<button class="'+cls+'" data-action="'+action+'">'+text+'</button>';
const row=(name,value)=>'<div class="row"><span>'+name+'</span><b>'+value+'</b></div>';
const segment=(key,values)=>'<div class="segment">'+values.map(v=>'<button data-set="'+key+'" data-value="'+v+'" aria-pressed="'+(state[key]===v)+'">'+v+'</button>').join('')+'</div>';
const options=(items,v)=>Object.entries(items).map(([a,b])=>'<option value="'+a+'" '+(v===a?'selected':'')+'>'+b+'</option>').join('');
const methods={'':'All methods',bubbler:'Bubbler',drip:'Drip',flood:'Flood'};
const reasonNames={rise:'Rapid increase',high:'High salinity',silent:'No recent reply',salt:'Elevated salinity',short:'Water deficit'};
let listed=farms,group=farms;
$('#today').textContent=fmt(DATA.today,{day:'numeric',month:'long',year:'numeric'});
$('#source').textContent=({live:'Live forecast',cached:'Cached forecast',snapshot:'Forecast snapshot'})[DATA.source]+' · '+week;
$('#lines').innerHTML=Array.from({length:32},(_,i)=>'<path transform="translate('+(i*5)+' '+(-i*8)+')" d="M-220 470C 90 10 295 418 531 176 S880 278 1190 -86 S1660 83 2040 -190"/>').join('');

function overview(){
  left.innerHTML=`<div class="summary">
    <div class="readout reveal">
      <span class="eyebrow">${week}</span>
      <h1><span>${short(Math.abs(T.net))}</span> <em>L</em></h1>
      <p class="statement">${T.net>=0?'could be saved':'more needed'} this week</p>
      <p class="ratio"><mark>${Math.abs(T.pct).toFixed(1)}%</mark> ${T.net>=0?'less':'more'} than usual across ${farms.length} farms</p>
      ${btn('breakdown','View breakdown '+arrow)}
    </div>
    <div class="needs reveal">
      <div class="needsHead"><h2>Needs attention today</h2>${btn('attention','View all '+attention.length+' '+arrow)}</div>
      <div class="counts">${dot('critical')}${count('critical')} critical <span></span>${dot('warning')}${count('warning')} warnings</div>
      ${attention.slice(0,2).map(f=>`<button class="preview" data-farm="${f.id}"><b>${f.id}</b><span>${f.alerts[0][1]}<small>${f.alerts[0][2]}</small></span><span class="chev">›</span></button>`).join('')}
    </div></div>`;
  listed=farms.filter(f=>!state.risk||f.risk===state.risk);
  Atlas.filter(listed,state.risk);
}
function directory(){
  left.innerHTML=`<div class="directory reveal">
    <h1 id="farmTitle"></h1>
    ${segment('list',['Attention','All farms','Opportunities'])}
    <div class="tools"><input id="search" type="search" placeholder="Search farms" aria-label="Search farms by ID or method">
      ${btn('filters','Filters','pill')}</div>
    <div id="chips"></div><div class="directoryRows" id="rows"></div></div>`;
  $('#search').value=state.query;
  $('#search').oninput=e=>{state.query=e.target.value;refreshList()};
  refreshList();
}
function refreshList(){
  const q=state.query.trim().toLowerCase();
  const opportunity=state.list==='Opportunities';
  const base=opportunity?farms.filter(f=>f.net>0).sort((a,b)=>b.net-a.net):state.list==='Attention'?attention:farms;
  listed=base.filter(f=>(!state.risk||f.risk===state.risk)&&(!state.method||state.method===f.method)
    &&(!state.water||behavior(f)===state.water)&&(!state.reason||f.alerts.some(a=>a[0]===state.reason))
    &&(f.id+' '+f.method).toLowerCase().includes(q));
  $('#farmTitle').textContent=listed.length+' farm'+(listed.length===1?'':'s')+(opportunity?' could use less':state.list==='Attention'?(listed.length===1?' needs':' need')+' attention':' in Liwa');
  $('#chips').innerHTML=Object.entries({method:methods,risk:labels,water:states,reason:reasonNames}).filter(([key])=>state[key])
    .map(([key,dict])=>'<button data-clear="'+key+'">'+dict[state[key]]+' ×</button>').join('');
  $('#rows').innerHTML=listed.map(f=>{
    const reason=f.alerts[0],title=opportunity?litres(f.net)+' potential':f.ec+' dS/m';
    return `<button class="farmRow" data-farm="${f.id}">
      <span class="line">${dot(f.risk)}<b>${f.id}</b><span class="end">${title}</span></span>
      <span>${opportunity?num(100*f.net/f.usual)+'% below usual consumption':reason?.[1]||cap(f.method)+' · '+f.palms+' palms'}</span>
      <small>${opportunity?'Review current pump time.':reason?.[2]||'No active alerts.'}${!opportunity&&f.alerts.length>1?' +'+(f.alerts.length-1)+' more':''}</small></button>`;
  }).join('')||'<p class="empty">No farms match. '+btn('reset','Reset filters')+'</p>';
  $('#rows').scrollTop=0;
  Atlas.filter(listed,state.risk);
}
function filters(){
  show('Filter farms',`<form id="filterForm">${Object.entries({method:['Irrigation',methods],water:['Water use',{'':'All schedules',...states}],risk:['Priority',{'':'All priorities',...labels}],reason:['Reason',{'':'Any reason',...reasonNames}]}).map(([k,[text,items]])=>
    '<label class="row">'+text+'<select name="'+k+'">'+options(items,state[k])+'</select></label>').join('')}
    <p>Near demand includes usual schedules from 100% to 105% of the recommendation.</p>
    <div class="line"><button type="button" data-action="reset" class="link">Clear all</button><button class="pill solid end">Apply filters</button></div></form>`);
  $('#filterForm').onsubmit=e=>{e.preventDefault();Object.assign(state,Object.fromEntries(new FormData(e.target)));closeSheet();refreshList();Atlas.fit()};
}
function reset(){Object.assign(state,{risk:'',method:'',water:'',query:'',reason:''})}
function go(view,params={}){
  if(sheet.open)closeSheet();
  if($('#map').classList.contains('expanded'))expand();
  reset();Object.assign(state,{view},params);
  const mapped=['overview','farms'].includes(view);
  const before=Atlas.frame();
  region.hidden=!mapped;analytics.hidden=mapped;
  document.body.dataset.page=view;
  $$('nav button').forEach((b,i)=>{
    b.setAttribute('aria-pressed',b.dataset.view===view);
    if(b.dataset.view===view)$('#indicator').style.transform='translateX('+i*100+'%)';
  });
  ({overview,farms:directory,insights,impact})[view]();
  window.scrollTo(0,0);
  if(mapped)Atlas.reframe(before);
}
function expand(){
  const before=Atlas.frame();
  const on=$('#map').classList.toggle('expanded');
  $('.expand').setAttribute('aria-label',on?'Restore map':'Expand map');
  $('header').inert=left.inert=$('footer').inert=on;
  $('.expand').focus({preventScroll:true});
  Atlas.reframe(before);
}

function show(title,content,cls=''){
  sheet.className=cls;
  sheet.innerHTML='<div class="sheetHead"><h2 id="sheetTitle">'+title+'</h2>'+btn('close','×','round')+'</div><div class="sheetScroll" tabindex="0">'+content+'</div>';
  $('button[data-action="close"]',sheet).setAttribute('aria-label','Close');
  if(!sheet.open)sheet.showModal();
  $('.sheetScroll',sheet).scrollTop=0;
}
function closeSheet(){
  if(!sheet.open)return;
  sheet.close();
  if(state.farm){state.farm=null;Atlas.select(null)}
}
sheet.oncancel=e=>{e.preventDefault();closeSheet()};
sheet.onclick=e=>{
  const r=sheet.getBoundingClientRect();
  if(e.target===sheet&&(e.clientX<r.x||e.clientX>r.right||e.clientY<r.y||e.clientY>r.bottom))closeSheet();
};
function breakdown(){
  show('Groundwater outlook',`<p>${week} · ${farms.length} simulated farms · ${num(T.palms)} palms</p>
    ${row('Usual pump schedule',litres(T.usual))}
    ${row('Recommended, including flushes',litres(T.need))}
    ${row('Potential reductions',litres(T.gross))}
    ${row('Additional water needed',litres(T.deficit))}
    <div class="result">${row(T.net>=0?'Could be saved':'Net increase',litres(Math.abs(T.net)))}</div>
    <p>We subtract the additional demand of farms watering below advice before computing the regional reduction. The percentage uses total usual consumption.</p>
    ${btn('opportunities','Explore opportunities '+arrow)}`);
}
function about(){
  show('About this outlook',`
    <p>Liwa Oasis, Al Dhafra · ${num(T.palms)} date palms on 42 simulated farms. This demo uses no personal data or live bot messages.</p>
    <h3>Source and dates</h3>
    <p>${$('#source').textContent}. <a href="https://open-meteo.com/" target="_blank" rel="noopener">Open-Meteo</a> daily reference evapotranspiration near 23.1583° N, 53.759° E. All dates, including “today”, follow the forecast’s UAE issue day, ${fmt(DATA.today,{dateStyle:'long'})}. ${DATA.source==='snapshot'?'This is a fixed reference week.':'Reload to pick up refreshed data.'}</p>
    <h3>Water model</h3>
    <p>FAO-56 crop demand and FAO-29 leaching in irrigation.py. Weekly volume includes one flush allocated to Saturday. The bot can adjust its upcoming Saturday estimate as forecasts change.</p>
    <p>Usual pump times were simulated against the reference week and held fixed. Figures are potential changes, never measured withdrawals. Confirmations are self-reports.</p>
    <h3>Review rules</h3>
    <p>Critical at well EC ≥16 dS/m or a rise ≥3 in 30 days. Warning at 7 to under 16, no reply for at least seven days, or usual watering below advice. These are proposed review thresholds for well water, distinct from soil readings.</p>
    <h3>Map</h3><p>Illustrative outlines traced from <a href="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer" target="_blank" rel="noopener">Esri World Imagery</a> in one part of Liwa. They do not identify real participants or legal boundaries. Source imagery © Esri, Maxar, Earthstar Geographics and the GIS User Community.</p>`);
}
function openFarm(id){
  const f=farms.find(f=>f.id===id);
  if(!f)return;
  if(!state.farm)state.detail='Summary';
  if(!listed.includes(f)){
    state.risk='';
    listed=farms;
    Atlas.filter(farms,'');
  }
  state.farm=f;
  Atlas.select(f);
  drawFarm();
}
function drawFarm(){
  const f=state.farm;
  const title=dot(f.risk)+f.id;
  const name=state.detail;
  const reply=f.gap===0?'Today':f.gap===1?'Yesterday':f.gap+' days ago';
  let body='';
  if(name==='Summary')body=`
    <div class="measurement"><strong>${f.ec}</strong> dS/m <span>${f.delta>0?'+':''}${f.delta} in 30 days</span></div>
    <div class="muted">Well salinity · ${fmt(f.history.at(-1)[0])}</div>
    <div class="alerts">${f.alerts.map(a=>'<div><b>'+a[1]+'</b><p>'+a[2]+'</p></div>').join('')||'No active alerts. Continue routine monitoring.'}</div>
    ${row('Date palms',f.palms)}${row('Irrigation',cap(f.method))}${row('Last confirmation',reply)}
    ${row('Location',f.lat.toFixed(4)+'° N, '+f.lon.toFixed(4)+'° E')}`;
  if(name==='Irrigation'){
    const max=Math.max(...f.schedule.map(d=>d.minutes+d.flush));
    body=`<h3>Pump minutes per palm</h3>
      <div class="pump">${f.schedule.map(d=>`<div title="${fmt(d.date)} · ${litres(d.litres)} total">
        <small>${num(d.minutes+d.flush)}</small><div style="height:${(d.minutes+d.flush)/max*100}px">
        <i style="height:${100*d.flush/(d.minutes+d.flush)}%"></i></div><small>${fmt(d.date,{weekday:'short'})}</small></div>`).join('')}</div>
      <p>${f.schedule.some(d=>d.flush)?'Lime shows the extra '+f.schedule.find(d=>d.flush).flush+' min for Saturday’s salt flush.':'No additional salt flush required this week.'}</p>
      ${row('Simulated flow per palm',f.flow+' L/min')}${row('Usual run time',f.minutes+' min/day')}${row('Usual week',litres(f.usual))}${row('Recommended week',litres(f.need))}
      ${row(f.net>=0?'Could be saved':'Additional need',litres(Math.abs(f.net)))}`;
  }
  if(name==='History'){
    const points=f.history.map(([date,ec])=>[past.indexOf(date)/55*305+33,112-ec*5.5]);
    body=`<h3>Well salinity · dS/m</h3>
    <svg class="history" viewBox="0 0 365 130"><path d="M27 24H350M27 73.5H350" stroke="#647957" opacity=".35" stroke-dasharray="4 5"/>
      <g font-size="11" fill="#5e715f"><text x="4" y="28">16</text><text x="9" y="77">7</text><text x="33" y="124">${fmt(past[0])}</text><text x="338" y="124" text-anchor="end">${fmt(DATA.today)}</text></g>
      <polyline fill="none" stroke="#24543d" stroke-width="2.5" points="${points.join(' ')}"/>
      ${points.map(([x,y],i)=>'<circle tabindex="0" data-reading="'+i+'" cx="'+x+'" cy="'+y+'" r="5"><title>'+f.history[i].join(' · ')+'</title></circle>').join('')}</svg>
    <div id="reading" class="line"></div>
    <h3>Watering confirmations</h3>
    <div class="calendar">${past.map(date=>'<i title="'+fmt(date)+' · '+(f.replies.includes(date)?'Confirmed':f.failed.includes(date)?'Delivery failed':'No reply')+'" class="'+(f.replies.includes(date)?'yes':f.failed.includes(date)?'failed':'')+'"></i>').join('')}</div>
    <p>${f.replies.length} of 56 days confirmed in green · ${f.failed.length} failed deliveries in amber. Empty dates have no reply.</p>
    <div class="line muted">${fmt(past[0])}<span class="end">${fmt(DATA.today)}</span></div>`;
  }
  show(title,`<div class="line farmSub">${labels[f.risk]} · Liwa Oasis<span class="end">${btn('prev','‹','round')}${btn('next','›','round')}</span></div>
    ${segment('detail',['Summary','Irrigation','History'])}<div class="farmBody reveal">${body}</div>
    ${btn('locate','Locate on map '+arrow)}`,'farmSheet');
  $('[data-action=prev]').setAttribute('aria-label','Previous farm');
  $('[data-action=next]').setAttribute('aria-label','Next farm');
  if(name==='History'){
    function read(i){$('#reading').innerHTML=fmt(f.history[i][0])+'<b class="end">'+f.history[i][1]+' dS/m</b>'}
    $$('[data-reading]').forEach((el,i)=>el.onfocus=el.onpointerenter=()=>read(i));
    read(f.history.length-1);
  }
}
function adjacent(dir){
  const set=listed.includes(state.farm)?listed:farms;
  openFarm(set[(set.indexOf(state.farm)+dir+set.length)%set.length].id);
}

function insights(){
  const water=state.topic==='Water use',salt=state.topic==='Salinity';
  group=farms.filter(f=>!state.chartMethod||f.method===state.chartMethod);
  const summary=water?['Weekly demand',short(sum(group,f=>f.need))+' L','recommended for '+week]:
    salt?['Well salinity',num(quantile(group.map(f=>f.ec),.5))+' dS/m','median of the latest readings']:
    ['Participation',group.filter(f=>f.gap<7).length+' of '+group.length,'farms confirmed in the last 7 days'];
  const links=water?Object.entries(states).map(([k,label])=>[label,group.filter(f=>behavior(f)===k).length,'water',k]):
    salt?[['Rapid increase','rise'],['EC ≥ 16 dS/m','high'],['EC 7 to <16 dS/m','salt']].map(([label,k])=>[label,group.filter(f=>f.alerts.some(a=>a[0]===k)).length,'reason',k]):
    [['No recent reply',group.filter(f=>f.gap>=7).length,'reason','silent'],['Delivery failures',sum(group,f=>f.failed.length)]];
  analytics.innerHTML=`<div class="analysis reveal">
    <div class="analysisHead">${segment('topic',['Water use','Salinity','Engagement'])}
      <select aria-label="Irrigation method" id="method">${options(methods,state.chartMethod)}</select></div>
    <div class="analysisGrid"><div><h2>${summary[0]}</h2><div class="mediumNum">${summary[1]}</div>
    <p>${summary[2]}</p><div class="stats">${links.map(([label,value,key,v])=>key?`<button class="row" data-drill="${key}" data-value="${v}">${label}<b>${value} ${arrow}</b></button>`:row(label,value)).join('')}</div>
    <p class="note">${water?'Near demand is up to 5% above advice. Saturday includes any salt flushing.':salt?'Well water, measured in dS/m. A farm can have more than one alert.':'Confirmations indicate participation, not measured pump usage. Failures cover the last 56 days.'}</p></div>
    <div class="graph">
      <div class="keys">${water?'<b>Recommended</b><span>Usual</span>':salt?'<b>Median</b><span>Middle 50%</span>':'<b>Farms confirming</b>'}</div>
      <div id="plot"></div><output id="hoverValue"></output>
    </div></div></div>`;
  $('#method').onchange=e=>{state.chartMethod=e.target.value;insights()};
  const points=water?weather.map(([d],i)=>({date:d,a:sum(group,f=>f.schedule[i].litres),b:sum(group,f=>f.usual)/7})):
    salt?group[0].history.map(([d],i)=>{
      const vals=group.map(f=>f.history[i][1]);
      return {date:d,a:quantile(vals,.5),lo:quantile(vals,.25),hi:quantile(vals,.75)};
    }):past.map(d=>({date:d,a:group.filter(f=>f.replies.includes(d)).length}));
  chart(points,water,salt);
}
function quantile(values,p){
  const sorted=values.slice().sort((a,b)=>a-b),i=(sorted.length-1)*p;
  return sorted[Math.floor(i)]+(sorted[Math.ceil(i)]-sorted[Math.floor(i)])*(i%1);
}
function chart(points,water,salt){
  const max=Math.max(1,...points.map(p=>Math.max(p.a,p.b||0,p.hi||0)));
  const tick=water?Math.ceil(max/400000)*100000:Math.ceil(max/4);
  const y=n=>315-n/(4*tick)*280;
  const x=p=>60+630*(water?(points.indexOf(p)+.5)/7:past.indexOf(p.date)/55);
  const grid=Array.from({length:5},(_,i)=>'<path d="M60 '+y(tick*i)+'H690"/><text x="48" y="'+(y(tick*i)+5)+'" text-anchor="end">'+(water?num(i*tick/1e6)+'M':i*tick)+'</text>').join('');
  const line=key=>points.map(p=>x(p)+','+y(p[key])).join(' ');
  const shape=water?points.map(p=>`<rect x="${x(p)-25}" y="${y(p.b)}" width="23" height="${315-y(p.b)}" rx="6" fill="#aec2a1"/><rect x="${x(p)+2}" y="${y(p.a)}" width="23" height="${315-y(p.a)}" rx="6" fill="#26583e"/>`).join(''):
    (salt?'<polygon fill="#b7cba990" points="'+line('lo')+' '+points.slice().reverse().map(p=>x(p)+','+y(p.hi)).join(' ')+'"/>':'')+
    '<polyline fill="none" stroke="#24543d" stroke-linejoin="round" stroke-width="3" points="'+line('a')+'"/>';
  const ticks=points.filter((p,i)=>water||(salt?i%2===0:i%11===0)).map(p=>'<text x="'+x(p)+'" y="345" text-anchor="middle">'+fmt(p.date)+'</text>').join('');
  $('#plot').innerHTML=`<svg viewBox="0 0 730 365" role="img" aria-label="${state.topic} by date" tabindex="0">
    <g class="grid">${grid}</g>${shape}${ticks}
    <g id="cursor" pointer-events="none"><path stroke="#527750" stroke-dasharray="4 4" d="M0 16V315"/><circle r="6" stroke="white" stroke-width="2" fill="#24543d"/></g></svg>`;
  const svg=$('#plot svg');
  let idx;
  function inspect(i){
    idx=clamp(i,0,points.length-1);
    const p=points[idx];
    $('#cursor').setAttribute('transform','translate('+(x(p)+(water?13:0))+' 0)');
    $('#cursor circle').setAttribute('cy',y(p.a));
    $('#hoverValue').textContent=fmt(p.date)+' · '+(water?litres(p.a)+' advised / '+litres(Math.round(p.b))+' usual':salt?num(p.a)+' dS/m · middle half '+num(p.lo)+'–'+num(p.hi):p.a+' of '+group.length+' farms confirmed');
  }
  svg.onpointermove=svg.onpointerdown=e=>{
    const r=svg.getBoundingClientRect(),px=(e.clientX-r.left)/r.width*730;
    inspect(points.reduce((i,p,j)=>Math.abs(x(points[i])-px)<Math.abs(x(p)-px)?i:j,0));
  };
  svg.onkeydown=e=>{if(['ArrowLeft','ArrowRight'].includes(e.key)){e.preventDefault();inspect(idx+(e.key==='ArrowRight'?1:-1))}};
  inspect(water?0:points.length-1);
}

function impact(){
  analytics.innerHTML=`<div class="impact reveal">
    <div class="scenario">
      <p class="question">What if <b id="reach"></b> farms joined?</p>
      <h1><span id="projected"></span> <em>L</em></h1>
      <h2 id="projectLabel"></h2>
      <p id="equiv"></p>
      <div class="sliders">
      ${[['reach','Participating farms',10,5000],['adherence','Adherence',0,100]].map(([key,label,min,max])=>
        `<label>${label}<output id="${key}Value"></output><input type="range" name="${key}" min="${min}" max="${max}" value="${state[key]}"></label>`).join('')}
      </div>
      ${btn('assumptions','How this is estimated '+arrow)}
    </div>
    <div class="land"><svg viewBox="0 0 660 540" id="grove" aria-hidden="true"></svg>
      <p>Illustrative planting pattern · each plot represents up to 10 farms</p></div>
  </div>`;
  // 500 isometric plots. Fill the nearest terraces first as participation rises.
  let cells=[];
  for(let a=0;a<25;a++)for(let b=0;b<20;b++){
    const i=a-12,j=b-9.5,z=Math.sin(i*.37+j*.14)*21+Math.sin(j*.47)*15;
    cells.push({x:330+(i-j)*13.8,y:271+(i+j)*9.4+z,d:Math.hypot(i,j)+Math.sin(a*39+b)*1.3,shade:(a*87+b*151)%5});
  }
  cells.slice().sort((a,b)=>a.d-b.d).forEach((c,i)=>c.index=i);
  $('#grove').innerHTML=cells.map(c=>`<g data-plot="${c.index}" transform="translate(${c.x} ${c.y})" style="--shade:${['#497343','#749452','#9ab960','#386646','#c3d986'][c.shade]}">
  <path d="M-13 0L0 9L13 0V6L0 15L-13 6Z" fill="#c1c6a7"/><path d="M0 9L13 0V6L0 15Z" fill="#a3b194"/>
  <path class="field" d="M-13 0L0 -9L13 0L0 9Z"/>
  <path class="ridge" d="M-7 2L4 -5 M-3 5L7 -2" fill="none" stroke="#ffffff70" stroke-width="1.4"/></g>`).join('');
  const plots=$$('#grove g');
  function update(){
    const projected=Math.round(T.net/farms.length*state.reach*state.adherence/100);
    $('#reach').textContent=num(state.reach);
    $('#projected').textContent=short(Math.abs(projected));
    $('#projectLabel').textContent=projected>=0?'could be saved this week':'more needed this week';
    $('#equiv').textContent=num(Math.round(Math.abs(projected)/1000))+' m³ · about '+num(Math.round(T.palms/farms.length*state.reach))+' palms';
    for(const el of $$('.sliders input')){
      $('#'+el.name+'Value').textContent=num(+el.value)+(el.name==='adherence'?'%':'');
      el.style.setProperty('--fill',100*(el.value-el.min)/(el.max-el.min)+'%');
    }
    for(const plot of plots)plot.classList.toggle('planted',+plot.dataset.plot*10<state.reach);
  }
  $$('.sliders input').forEach(el=>el.oninput=()=>{state[el.name]=+el.value;update()});
  update();
}
function assumptions(){
  show('Scenario assumptions',`<p>We apply the average net change per simulated farm to the chosen number of participating farms. Adherence scales that change from zero to the full recommendation.</p>
    ${row('Reference week',week)}${row('Average weekly reduction',litres(T.net/farms.length))}
    ${row('Participating farms',num(state.reach))}${row('Adherence',state.adherence+'%')}
    ${row('Projected net reduction',litres(Math.round(T.net/farms.length*state.reach*state.adherence/100)))}
    <p>Assumes the same weather and mix of farm sizes, irrigation methods and salinity. This is a scenario, not a regional forecast. The illustration indicates participation only.</p>`);
}
const actions={
  about,breakdown,filters,assumptions,close:closeSheet,expand,
  attention:()=>go('farms',{list:'Attention'}),opportunities:()=>go('farms',{list:'Opportunities'}),
  zoomIn:()=>Atlas.zoom(1.5),zoomOut:()=>Atlas.zoom(1/1.5),fit:()=>Atlas.fit(),
  prev:()=>adjacent(-1),next:()=>adjacent(1),
  reset:()=>{closeSheet();reset();directory();Atlas.fit()},
  locate:()=>{
    const f=state.farm;closeSheet();
    if(region.hidden)go('farms',{list:'All farms'});
    if(!$('#map').classList.contains('expanded'))expand();
    Atlas.locate(f);
  }
};
document.addEventListener('click',e=>{
  const b=e.target.closest('button');
  if(!b)return;
  const d=b.dataset;
  if(d.action)actions[d.action]();
  if(d.view)go(d.view,d.view==='farms'?{list:'Attention'}:{});
  if(d.farm)openFarm(d.farm);
  if(d.drill)go('farms',{list:'All farms',method:state.chartMethod,[d.drill]:d.value});
  if(d.clear){state[d.clear]='';refreshList();Atlas.fit()}
  if(d.set){
    if(d.set==='list'){reset();state.list=d.value;directory();Atlas.fit()}
    if(d.set==='detail'){state.detail=d.value;drawFarm()}
    if(d.set==='topic'){state.topic=d.value;insights()}
    $('[data-set="'+d.set+'"][aria-pressed=true]')?.focus({preventScroll:true});
  }
  if(d.risk){
    state.risk=state.risk===d.risk?'':d.risk;
    if(state.view==='farms'){
      if(state.risk==='clear'&&state.list==='Attention'){state.list='All farms';directory()}
      else refreshList();
    }else overview();
    Atlas.fit();
  }
});
left.addEventListener('pointerover',e=>{
  const id=e.target.closest('[data-farm]')?.dataset.farm;
  Atlas.preview(farms.find(f=>f.id===id));
});
left.onpointerleave=()=>Atlas.preview(null);
document.addEventListener('keydown',e=>{
  if(sheet.open&&state.farm){
    if(e.key==='ArrowLeft')adjacent(-1);
    if(e.key==='ArrowRight')adjacent(1);
  }else if(!sheet.open&&e.key==='Escape'&&$('#map').classList.contains('expanded'))expand();
});
go('overview');
