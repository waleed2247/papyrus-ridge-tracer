'use strict';
const $=id=>document.getElementById(id), say=(id,t)=>$(id).textContent=t;
const data=JSON.parse($('bundle').textContent), cases=data.cases;
const labels={marked:'Marked',unclear:'Unclear',original:'Original',ridge:'Native Ridge',bend:'Minimum bending',sampled:'Sampled Ridge',manual:'Redraw',unsure:'Need more CT'};
const methods=['ridge','bend','sampled'], p=2.399, width=397;
const focusName={'Centre':'Centre','Largest move':'Sampled peak','Marker':'Marker'};
const pressed=(el,v)=>el.setAttribute('aria-pressed',String(v)),active=id=>$(id).getAttribute('aria-pressed')==='true';
function button(parent,txt,fn){
 const el=document.createElement('button'); el.textContent=txt; el.onclick=fn; $(parent).append(el);return el;
}
const status=t=>say('feedback',t);
function dirty(){pending=true;status('Unsaved changes');progress();}
function progress(){
 const n=answers.filter(a=>a.decision).length;
 say('progress',n+' / '+cases.length+' recorded');
 [...$('sites').children].forEach((b,i)=>{pressed(b,i===ix);b.classList.toggle('done',!!answers[i].decision)});
}
const fmt=v=>v.map(n=>n.toFixed(2)).join(', ');
const xyz=(frame,x,y)=>frame.f.map((v,i)=>v+x*frame.u[i]+y*frame.v[i]);

let ix=0,jx=0,rec,frame,pan=[0,0],cursor=null,img=null,ticket=0,pending=false;
let answers=cases.map(c=>({site:c.site,decision:'',issue:'',minutes:null,note:'',pins:[],seen:[]}));
const answer=()=>answers[ix];
function viewIndex(f){return rec.frames.indexOf(f)}
function methodsHere(c){return data.trace?[]:methods.filter(m=>c.frames.every(f=>Object.hasOwn(f.paths,m)))}
function setMethod(m){$('method').value=m;showLines(true)}
function choicesFor(c){return data.trace?['marked','unclear']:['original',...methodsHere(c),'manual','unsure']}
function choices(){
 $('choices').replaceChildren();
 for(const v of choicesFor(rec)){
  const el=button('choices',labels[v],()=>{
   if(v==='marked'&&!answer().pins.length){status('Place at least one mark first.');return}
   if(answer().decision===v)answer().decision='';
   else{
    if(['original',...methods].includes(v)&&!answer().seen.some(s=>s.endsWith('/'+v))){
     status('Inspect this contour first, then choose it again.');
     if(v!=='original')setMethod(v);else showLines(true);
     return;
    }
    answer().decision=v;
   }
   choices();dirty()
  });
  pressed(el,answer().decision===v);
 }
}
function select(idx){
 ix=idx;rec=cases[ix];progress();
 say('title',data.trace?'Mark the intended sheet':'Site '+rec.site+'  ·  w'+String(rec.turn).padStart(3,'0')+'  /  row '+rec.center_rc[0]+'  /  col '+rec.center_rc[1]);
 say('brief',rec.notice);
 $('method').replaceChildren();
 for(const m of methodsHere(rec))$('method').add(new Option(labels[m],m));
 if(!$('method').length)$('method').add(new Option('CT only',''));
 $('method').disabled=!$('method').value;
 $('issue').value=answer().issue;$('comment').value=answer().note;$('minutes').value=answer().minutes??'';
 $('focus').replaceChildren();
 const groups=[...new Set(rec.frames.map(f=>f.point))];
 groups.forEach(g=>{const b=button('focus',focusName[g]||g,()=>{
  const all=rec.frames.filter(h=>h.point===g);
  openPlane(viewIndex(all.find(h=>h.kind==='vertical')||all[0]));
 });b.dataset.group=g});
 choices();
 pressed($('pinmode'),false);pressed($('show'),false);pressed($('ghost'),false);
 $('ghost').disabled=!$('method').value;
 openPlane(rec.start);
}
function openPlane(index){
 frame=rec.frames[index];jx=index;cursor=null;pan=[0,0];img=null;$('zoom').value='1';
 [...$('focus').children].forEach(b=>pressed(b,b.dataset.group===frame.point));
 $('slices').replaceChildren();
 rec.frames.forEach((f,i)=>{if(f.point===frame.point){
  const b=button('slices',f.kind==='vertical'&&!data.trace?'Vertical':f.caption,()=>openPlane(i));pressed(b,index===i);
 }});
 say('plane',frame.kind==='vertical'?'Z increases down':'X right · Y down');
 for(const id of ['left','right'])$(id).getContext('2d').clearRect(0,0,1060,1060);
 const seq=++ticket, image=new Image();
 image.onload=()=>{if(seq===ticket){img=image;paint()}};
 image.onerror=()=>{if(seq===ticket)say('error','This CT image is unavailable. Please reopen the verified file.')};
 image.src='data:image/png;base64,'+frame.image;
 updates();pins();
}
function showLines(flag){
 if(data.trace)return;
 pressed($('show'),flag);
 if(!flag)pressed($('ghost'),false);
 paint()
}
function updates(){
 if(data.trace){
  say('leftLabel','CT only');say('leftSub',frame.caption);
  say('instructions',active('pinmode')?'Tap the intended sheet. Finish marking to use tap-to-zoom again.':'Tap to zoom. Enable “Mark a point” to locate the intended sheet in each view.');
  say('pinmode',active('pinmode')?'Finish marking':'Mark a point');return;
 }
 const visible=active('show'),m=$('method').value;
 say('show',visible?'Hide contours':'Show contours');
 say('leftLabel',visible?'Original · native':'CT only');
 say('rightLabel',visible&&m?labels[m]:'CT only');
 say('leftSub',frame.kind==='vertical'?'Vertical section':frame.caption);
 say('rightSub',visible&&m?(m==='sampled'?'11 × 11':'31 × 31'):'Same section');
 say('instructions',active('pinmode')?'Tap a pixel on either side to mark the intended band or a problem. The same point appears on both views. Exit mark mode to zoom.':
 'Tap either image to zoom both. Toggle contours to check the band. Use “Mark a point” to save native XYZ for a correction or a failure.');
 say('pinmode',active('pinmode')?'Finish marking':'Mark a point');
}
function pins(){
 const a=answer().pins;
 $('undo').disabled=!a.length;
 say('count',a.length+' / 24 marks on site '+rec.site);
 $('points').replaceChildren();
 a.forEach((pin,index)=>{
  const f=rec.frames[pin.frame];
  const el=button('points','#'+(index+1)+' · '+(f.kind==='vertical'&&!data.trace?'Vertical':f.caption),()=>{
    openPlane(pin.frame);pan=pin.pixel.map(x=>x-198);cursor=pan.slice();$('zoom').value='3';paint()
  });pressed(el,pin.frame===jx);el.title='XYZ '+fmt(pin.xyz);
 })
}
function nearest(lines,x,y){
 let best=Infinity;
 for(const [a,b,c,d] of lines){
  const dx=c-a,dy=d-b,t=Math.max(0,Math.min(1,((x-a)*dx+(y-b)*dy)/(dx*dx+dy*dy||1)));
  best=Math.min(best,Math.hypot(a+t*dx-x,b+t*dy-y));
 }
 return Number.isFinite(best)?(best*p).toFixed(1)+' µm':'no line';
}
function scene(canvas,key,color){
 const ctx=canvas.getContext('2d'),z=+$('zoom').value,k=canvas.width/width*z;
 const px=530-pan[0]*k,py=530-pan[1]*k;
 ctx.save();ctx.fillStyle='#101b20';ctx.fillRect(0,0,1060,1060);
 ctx.translate(px,py);ctx.scale(k,k);ctx.beginPath();ctx.rect(-198.5,-198.5,397,397);ctx.clip();
 ctx.imageSmoothingEnabled=false;
 if(active('contrast'))ctx.filter='contrast(152%) brightness(112%)';
 ctx.drawImage(img,-198.5,-198.5);ctx.filter='none';
 function stroke(name,colour,dashed=false){
  ctx.beginPath();for(const [a,b,c,d] of frame.paths[name]){ctx.moveTo(a,b);ctx.lineTo(c,d)}
  ctx.lineCap='round';ctx.lineJoin='round';ctx.setLineDash(dashed?[15/k,10/k]:[]);
  ctx.lineWidth=7/k;ctx.strokeStyle='#08171cc9';ctx.stroke();
  ctx.lineWidth=3.3/k;ctx.strokeStyle=colour;ctx.stroke();ctx.setLineDash([]);
 }
 if(active('show')&&key&&!data.trace){
  if(key!=='original'&&active('ghost'))stroke('original','#74f9ed',true);
  stroke(key,color);
 }
 if(cursor){
  const [x,y]=cursor;
  ctx.lineWidth=1.7/k;ctx.strokeStyle='#fff';ctx.beginPath();
  for(const [u,v] of [[1,0],[0,1],[-1,0],[0,-1]]){
   ctx.moveTo(x+u*8/k,y+v*8/k);ctx.lineTo(x+u*23/k,y+v*23/k);
  }ctx.stroke();
 }
 answer().pins.forEach((pin,i)=>{
  if(pin.frame!==jx)return;
  const [x,y]=pin.pixel.map(a=>a-198);
  ctx.beginPath();ctx.arc(x,y,12/k,0,2*Math.PI);ctx.lineWidth=8/k;ctx.strokeStyle='#121922';ctx.stroke();
  ctx.lineWidth=4/k;ctx.strokeStyle='#ffeb63';ctx.stroke();
  ctx.fillStyle='#fff3a0';ctx.font='bold '+(26/k)+'px system-ui';
  ctx.lineWidth=5/k;ctx.strokeText(i+1+'',x+14/k,y-9/k);ctx.fillText(i+1+'',x+14/k,y-9/k)
 });
 ctx.restore();
 const microns=z>2?50:100;
 ctx.fillStyle='#091317d0';ctx.fillRect(16,980,microns/p*k+38,64);
 ctx.fillStyle='white';ctx.fillRect(34,996,microns/p*k,4);ctx.font='23px system-ui';ctx.fillText(microns+' µm',34,1031)
}
function paint(){
 updates();
 if(!img)return;
 const m=$('method').value;
 scene($('left'),'original','#74f9ed');if(!data.trace)scene($('right'),m,'#ffc276');
 const [x,y]=cursor??pan;
 say('loc',(cursor?'Pixel':'Centre')+' XYZ  '+fmt(xyz(frame,x,y)));
 say('dist',active('show')?'To original '+nearest(frame.paths.original,x,y)+(m?'  ·  preview '+nearest(frame.paths[m],x,y):''):'Contours off  ·  '+Math.round(397*p/+$('zoom').value)+' µm field');
 const seen=answer().seen;
 for(const mode of active('show')?['original',...(m?[m]:[])]:['ct']){
  const v=jx+'/'+mode;
  if(!seen.includes(v))seen.push(v)
 }
}
function hit(e){
 const b=e.currentTarget.getBoundingClientRect(),scale=width/+$('zoom').value;
 const q=[Math.round((e.clientX-b.left)/b.width*scale-scale/2+pan[0]),Math.round((e.clientY-b.top)/b.height*scale-scale/2+pan[1])];
 return q.every(x=>Math.abs(x)<=198)?q:null;
}
for(const id of ['left','right']){
 const el=$(id);
 el.onpointermove=e=>{if(e.pointerType==='mouse'){cursor=hit(e);paint()}};
 el.onpointerleave=()=>{cursor=null;paint()};
 el.onclick=e=>{
  if(!img)return;
  const q=hit(e);if(!q)return;
  cursor=q;
  if(active('pinmode')){
   const a=answer().pins;
   if(a.length>=24){status('Mark limit reached for this site.');return}
   if(a.some(h=>h.frame===jx&&h.pixel.every((v,k)=>v===q[k]+198)))return;
   a.push({frame:jx,pixel:q.map(v=>v+198),xyz:xyz(frame,...q)});
   pins();dirty()
  }else{
   pan=q;if(+$('zoom').value===1)$('zoom').value='2'
  }
  paint()
 };
}
$('pinmode').onclick=()=>{pressed($('pinmode'),!active('pinmode'));updates()};
$('undo').onclick=()=>{const last=answer().pins.pop();if(last){if(!answer().pins.length&&answer().decision==='marked'){answer().decision='';choices()}dirty();if(last.frame!==jx)openPlane(last.frame);pins();paint()}};
$('reset').onclick=()=>{cursor=null;pan=[0,0];$('zoom').value='1';paint()};
$('show').onclick=()=>showLines(!active('show'));
$('ghost').onclick=()=>{pressed($('ghost'),!active('ghost'));showLines(true)};
$('method').onchange=()=>showLines(true);
$('zoom').onchange=paint;
$('contrast').onclick=()=>{pressed($('contrast'),!active('contrast'));paint()};
$('issue').onchange=()=>{answer().issue=$('issue').value;dirty()};
$('comment').oninput=()=>{answer().note=$('comment').value;dirty()};
$('minutes').oninput=()=>{
 const el=$('minutes');dirty();
 if(!el.validity.valid){el.value='';status('Minutes must be between 0 and 1440.')}
 answer().minutes=el.value===''?null:el.valueAsNumber
};
$('assist').onchange=dirty;
$('next').onclick=()=>{select((ix+1)%cases.length);$('title').scrollIntoView()};
window.addEventListener('keydown',e=>{
 if(e.ctrlKey||e.metaKey||e.altKey||e.target.matches('input,textarea,select'))return;
 if(e.code==='Space'&&e.target===document.body){e.preventDefault();$('show').click()}
 if(['ArrowLeft','ArrowRight'].includes(e.key)){
  e.preventDefault();openPlane((jx+(e.key==='ArrowRight'?1:-1)+rec.frames.length)%rec.frames.length)
 }
});
function save(){
 const o={schema:2,kit:data.kit,scan:data.scan,assistance:$('assist').value,answers};
 const link=document.createElement('a');
 link.href=URL.createObjectURL(new Blob([JSON.stringify(o,null,2)],{type:'application/json'}));
 link.download='Ridge-feedback-'+data.kit.slice(0,8)+'.json';
 document.body.append(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(link.href),10000);
 pending=false;status('Check your downloaded JSON.')
}
$('save').onclick=$('export').onclick=save;
const opt=(id,v)=>Array.from($(id).options).some(o=>o.value===v);
function check(o){
 const ok=flag=>{if(!flag)throw Error('Incompatible feedback')};
 ok(o.schema===2&&o.kit===data.kit&&o.scan===data.scan&&opt('assist',o.assistance)&&Array.isArray(o.answers)&&o.answers.length===cases.length);
 const exact=(d,k)=>ok(Object.keys(d).sort().join('/')===k.split(' ').sort().join('/'));
 exact(o,'schema kit scan assistance answers');
 o.answers.forEach((a,i)=>{
  const c=cases[i],m=methodsHere(c);
  exact(a,'site decision issue minutes note pins seen');
  ok(a.site===c.site&&['',...choicesFor(c)].includes(a.decision)&&opt('issue',a.issue));
  ok(typeof a.note==='string'&&a.note.length<=1200&&(a.minutes===null||Number.isFinite(a.minutes)&&a.minutes>=0&&a.minutes<=1440));
  ok(Array.isArray(a.seen)&&a.seen.length<=5*c.frames.length&&new Set(a.seen).size===a.seen.length);
  ok(a.seen.every(s=>typeof s==='string'&&c.frames.some((f,k)=>(data.trace?['ct']:['ct','original',...m]).some(b=>s===k+'/'+b))));
  if(['original',...m].includes(a.decision))ok(a.seen.some(s=>s.endsWith('/'+a.decision)));
  ok(Array.isArray(a.pins)&&a.pins.length<=24);
  const keys=new Set();
  for(const q of a.pins){
   exact(q,'frame pixel xyz');
   ok(Number.isInteger(q.frame)&&c.frames[q.frame]&&Array.isArray(q.pixel)&&q.pixel.length===2&&q.pixel.every(v=>Number.isInteger(v)&&v>=0&&v<397));
   ok(a.seen.some(s=>s.startsWith(q.frame+'/')));
   const point=xyz(c.frames[q.frame],...q.pixel.map(v=>v-198));
   ok(Array.isArray(q.xyz)&&q.xyz.length===3&&q.xyz.every((n,j)=>Number.isFinite(n)&&Math.abs(n-point[j])<1e-6));
   keys.add(q.frame+'/'+q.pixel.join('/'))
  }
  ok(keys.size===a.pins.length&&(a.decision!=='marked'||keys.size>0))
 })
}
$('restore').onclick=()=>$('import').click();
$('import').onchange=async e=>{
 const file=e.target.files[0];e.target.value='';if(!file)return;
 try{
  if(file.size>1000000)throw Error();
  const o=JSON.parse(await file.text());check(o);
  if(pending&&!confirm('Replace your unsaved review with this file?'))return;
  answers=o.answers;$('assist').value=o.assistance;pending=false;
  const first=answers.findIndex(a=>!a.decision);select(first<0?0:first);
  say('error','');status('Review loaded.')
 }catch(e){say('error','Could not load this file. Choose a JSON saved by this exact review. Current answers are unchanged.')}
};
window.addEventListener('beforeunload',e=>{if(pending){e.preventDefault();e.returnValue=''}});
say('study',data.study);say('source','Pack '+data.kit.slice(0,12)+' · '+data.source);
cases.forEach((c,i)=>{const b=button('sites','Site '+c.site,()=>select(i));const x=document.createElement('span');if(!data.trace){x.textContent='w'+String(c.turn).padStart(3,'0');b.append(x)}});
if(data.trace){
 document.body.classList.add('trace');
 $('issue').replaceChildren(new Option('Unspecified',''),new Option('Split or tear','split'),new Option('Unclear support','support'),new Option('Other','other'));
 say('question','Could you identify the sheet?');
 say('chooseHelp','Record a mark on each clear section. Uncertainty is useful.');
 $('comment').placeholder='Optional. Which sections are hard to trace?';
 $('tools').lastElementChild.textContent='← →  Change section';
}
if(cases.length===1){$('next').hidden=true;$('sites').hidden=true;$('sites').style.display='none'}
select(data.initial)
