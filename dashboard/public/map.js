// Coordinates are on the georeferenced 1200 × 1100 survey frame.
const $ = (s, root=document)=>root.querySelector(s);
const $$ = (s, root=document)=>[...root.querySelectorAll(s)];
const clamp = (x,a,b)=>Math.min(b,Math.max(a,x));
const reduced=matchMedia('(prefers-reduced-motion: reduce)');
const labels={critical:'Critical',warning:'Warning',clear:'No alerts',unknown:'No data'};
const dot = risk=>'<i aria-hidden="true" class="dot '+risk+'"></i>';
const Atlas=(()=>{
  const box=$('#viewport'),world=$('#world'),tip=$('#tip'),map=$('#map');
  const pins=new Map(), shapes=new Map(), touches=new Map();
  let w=0,h=0,home=0,focus=null,hover=null,visible=DATA.farms,selected=null;
  let pos=[0,0,1],goal=pos.slice(),velocity=[0,0,0],raf=0,time=0;
  const center=[612,485], scaleMin=()=>Math.max(w/2640,h/2100);
  let frameAnimation;
  const limit=(size,total,k,n)=>size>total*k ? total/2 : clamp(n,size/(2*k),total-size/(2*k));
  function bounded([x,y,k]){
    k=clamp(k,scaleMin(),Math.max(6,home*10));
    return [limit(w,2640,k,x+720)-720,limit(h,2100,k,y+500)-500,k];
  }
  function draw(){
    if(!home)return;
    const [x,y,k]=pos,dx=w/2-x*k,dy=h/2-y*k;
    world.style.transform='translate3d('+dx+'px,'+dy+'px,0) scale('+k+')';
    // Raster and SVG share one transform. Keep line widths in screen pixels.
    world.style.setProperty('--pixel',1/k+'px');
    const detail=clamp((k/home-1.14)/.94,0,1);
    map.style.setProperty('--detail',detail);
    map.classList.toggle('closeup',detail>.38);
    const origin=bounded([...center,home]);
    map.classList.toggle('moved',Math.abs(k-origin[2])>.02||Math.abs(x-origin[0])+Math.abs(y-origin[1])>25);
    for(const f of visible){
      const px=dx+f.x*k,py=dy+f.y*k;
      const pin=pins.get(f);
      pin.style.transform='translate3d('+px+'px,'+py+'px,0)';
      pin.tabIndex=px>0&&px<w&&py>0&&py<h?0:-1;
      if(f===hover){
        tip.style.left=clamp(px,98,w-98)+'px';
        tip.style.top=(py<95?py+92:py-20)+'px';
        tip.hidden=px<0||px>w||py<0||py>h||!!selected;
      }
    }
  }
  // Analytic critical spring. Retargeting keeps both position and velocity.
  function step(now){
    const dt=Math.min(.05,(now-time)/1000),rate=19,exp=Math.exp(-rate*dt);
    time=now;
    let done=true;
    for(let i=0;i<3;i++){
      const displacement=pos[i]-goal[i],c=velocity[i]+rate*displacement;
      pos[i]=goal[i]+(displacement+dt*c)*exp;
      velocity[i]=(velocity[i]-rate*dt*c)*exp;
      if(Math.abs(displacement)+Math.abs(velocity[i])>.0008) done=false;
    }
    pos=bounded(pos);
    if(done) move(goal,true);
    else {draw();raf=requestAnimationFrame(step)}
  }
  function move(next,instant=false){
    goal=bounded(next);
    if(instant||reduced.matches){
      cancelAnimationFrame(raf);raf=0;velocity=[0,0,0];pos=goal.slice();draw();
    } else if(!raf){time=performance.now();raf=requestAnimationFrame(step)}
  }
  function zoom(factor,px=w/2,py=h/2,instant=false){
    const [x,y,k]=instant?pos:goal;
    const z=bounded([x,y,k*factor])[2];
    move([x+(px-w/2)*(1/k-1/z),y+(py-h/2)*(1/k-1/z),z],instant);
  }
  function fit(instant=false){
    move(selected?[selected.x,selected.y,Math.min(w,h)/185]:[...center,home],instant);
  }
  // Keep the camera's relative magnification, target and velocity while the
  // frame grows. The raster, outlines and pins always use the same scale.
  function resize(){
    const {width,height}=box.getBoundingClientRect();
    if(!width||!height||(w===width&&h===height))return;
    const old=home;
    w=width;h=height;
    const padding=clamp(640-w,0,140)+clamp(465-h,0,160);
    home=Math.max(scaleMin(),Math.min(w/1150,h/(1170+padding)));
    if(!old){fit(true);return}
    const ratio=home/old;
    const adjust=([x,y,k])=>bounded([x,y,k*ratio]);
    pos=adjust(pos);
    goal=selected?bounded([selected.x,selected.y,Math.min(w,h)/185]):adjust(goal);
    if(focus)focus=adjust(focus);
    velocity[2]*=ratio;
    if(!raf)pos=goal.slice();
    draw();
  }
  // Measure both layouts. Animate real dimensions so the image is never
  // stretched and controls keep their aspect ratio, even mid-reversal.
  function frame(){
    const rect=map.getBoundingClientRect();
    if(frameAnimation){
      frameAnimation.onfinish=null;
      frameAnimation.cancel();
      frameAnimation=null;
    }
    map.classList.remove('resizing');
    return rect;
  }
  function reframe(before){
    const after=map.getBoundingClientRect();
    if(reduced.matches||!before.width||!after.width||
       ['left','top','width','height'].every(k=>Math.abs(before[k]-after[k])<1)){
      resize();
      return;
    }
    map.classList.add('resizing');
    frameAnimation=map.animate([before,after].map(r=>({
      left:r.left+'px',top:r.top+'px',width:r.width+'px',height:r.height+'px'
    })),{duration:470,easing:'cubic-bezier(.22,.8,.22,1)',fill:'both'});
    frameAnimation.onfinish=()=>{
      map.classList.remove('resizing');
      frameAnimation.cancel();
      frameAnimation=null;
      resize();
    };
    resize();
  }
  function preview(f){
    if(hover){pins.get(hover).classList.remove('hot');shapes.get(hover).classList.remove('hot')}
    hover=f;tip.hidden=true;
    if(f&&!selected){
      pins.get(f).classList.add('hot');shapes.get(f).classList.add('hot');
      tip.innerHTML='<b>'+f.id+' · '+labels[f.risk]+'</b><br>'+f.ec+' dS/m · '+f.palms+' palms';
    }
    draw();
  }
  function filter(farms,risk){
    visible=farms;preview(null);
    for(const f of DATA.farms){
      const show=farms.includes(f);
      pins.get(f).hidden=!show;
      shapes.get(f).style.display=show?'':'none';
    }
    $('#legend').innerHTML=Object.entries(labels).filter(([r])=>DATA.farms.some(f=>f.risk===r))
      .map(([r,label])=>'<button data-risk="'+r+'" aria-pressed="'+(risk===r)+'">'+dot(r)+label+'</button>').join('');
    draw();
  }
  function select(f){
    const before=frame();
    if(!selected&&f)focus=pos.slice();
    selected=f;preview(null);
    map.classList.toggle('focused',!!f);
    for(const item of DATA.farms)for(const el of [pins.get(item),shapes.get(item)])
      el.classList.toggle('chosen',item===f);
    reframe(before);
    if(f)fit();else if(focus){move(focus);focus=null}
  }
  $('#parcels').innerHTML=DATA.farms.map(f=>'<polygon class="'+f.risk+'" points="'+f.polygon.map(p=>p.join(',')).join(' ')+'"/>').join('');
  DATA.farms.forEach((f,i)=>{
    const pin=document.createElement('button'),shape=$('#parcels').children[i];
    pin.className='pin '+f.risk;
    pin.setAttribute('aria-label',f.id+', '+labels[f.risk]+', '+f.ec+' dS/m');
    pin.innerHTML='<span></span>';
    $('#pins').append(pin);pins.set(f,pin);shapes.set(f,shape);
    for(const el of [pin,shape]){
      el.onpointerenter=()=>{if(!touches.size)preview(f)};
      el.onpointerleave=()=>preview(null);
      el.onclick=()=>openFarm(f.id);
    }
    pin.onfocus=()=>preview(f);pin.onblur=()=>preview(null);
  });
  box.onwheel=e=>{
    if(!e.deltaY)return;
    e.preventDefault();const b=box.getBoundingClientRect();
    const delta=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?h:1);
    zoom(Math.exp(-clamp(delta,-180,180)*.0026),e.clientX-b.left,e.clientY-b.top);
  };
  box.ondblclick=e=>{
    if(e.target.closest('button,polygon'))return;
    const b=box.getBoundingClientRect();zoom(1.8,e.clientX-b.left,e.clientY-b.top);
  };
  let dragged=false,start;
  function gesture(){
    const [a,b=a]=[...touches.values()],r=box.getBoundingClientRect();
    return [(a.x+b.x)/2-r.left,(a.y+b.y)/2-r.top,Math.hypot(a.x-b.x,a.y-b.y)];
  }
  box.onpointerdown=e=>{
    if(e.button!==0)return;
    if(!touches.size){dragged=false;start=[e.clientX,e.clientY]}
    touches.set(e.pointerId,{x:e.clientX,y:e.clientY});
    e.target.setPointerCapture(e.pointerId);
    move(pos,true);
  };
  box.onpointermove=e=>{
    if(!touches.has(e.pointerId))return;
    if(!dragged&&touches.size===1&&Math.hypot(e.clientX-start[0],e.clientY-start[1])<4)return;
    dragged=true;preview(null);
    const [x,y,d]=gesture();
    touches.set(e.pointerId,{x:e.clientX,y:e.clientY});
    const [a,b,l]=gesture();
    if(d&&l)zoom(l/d,x,y,true);
    move([pos[0]+(x-a)/pos[2],pos[1]+(y-b)/pos[2],pos[2]],true);
  };
  box.onpointercancel=box.onpointerup=e=>touches.delete(e.pointerId);
  box.addEventListener('click',e=>{if(dragged&&e.detail){e.stopPropagation();dragged=false}},true);
  box.onkeydown=e=>{
    const dir={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
    if(dir){e.preventDefault();move([goal[0]+dir[0]*96/goal[2],goal[1]+dir[1]*96/goal[2],goal[2]])}
    if(e.key==='+'||e.key==='=')zoom(1.5);
    if(e.key==='-')zoom(1/1.5);
    if(e.key==='Home')fit();
  };
  new ResizeObserver(resize).observe(box);
  resize();
  function locate(f){
    resize();
    move([f.x,f.y,Math.min(w,h)/185]);
  }
  return {fit,filter,preview,select,zoom,frame,reframe,locate};
})();
