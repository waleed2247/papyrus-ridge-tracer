"""Self-contained diagnostic viewer. No dependency on web assets or a server."""
import json


def render(records: list[dict]) -> str:
    """Embed review reports plus site, original_xyz and alternatives_xyz in a local page."""
    if not records:
        raise ValueError("At least one review is required")
    keep = ('site', 'scan', 'turn', 'pitch_um', 'stride', 'decision', 'selection',
            'origin_rc', 'center_rc', 'unchecked_rim_rc', 'reasons', 'metrics', 'fixed_points',
            'original_xyz', 'alternatives_xyz')
    cases = []
    for i, record in enumerate(records, 1):
        if record.get('automatic_write') is not False or record.get('mode') != 'review_only':
            raise ValueError("Expected a read-only review")
        if record['decision'] not in ('HOLD', 'KEEP', 'REDRAW'):
            raise ValueError("Unexpected decision")
        entry = {k: record[k] for k in keep if k in record}
        entry.setdefault('site', i)
        n = 10 * entry['stride'] + 1
        for xyz in [entry['original_xyz'], *entry['alternatives_xyz'].values()]:
            if len(xyz) != n or any(len(row) != n or any(len(p) != 3 for p in row) for row in xyz):
                raise ValueError("XYZ does not match the native review grid")
        cases.append(entry)
    data = json.dumps(cases, ensure_ascii=True, allow_nan=False, separators=(',', ':'))
    return _HTML.replace('@@DATA@@', data.replace('<', r'\u003c').replace('>', r'\u003e').replace('&', r'\u0026'))


_HTML = """<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';script-src 'unsafe-inline';style-src 'unsafe-inline';base-uri 'none';form-action 'none'">
<title>Papyrus Ridge · Native grid review</title>
<style>
*{box-sizing:border-box}
body{margin:0;background:#f1f3ee;color:#1b3639;font:15px/1.45 system-ui,sans-serif}
main{max-width:1100px;margin:auto;padding:18px}
header,nav,.row{display:flex;gap:10px;align-items:center;flex-wrap:wrap;justify-content:space-between}
header{border-bottom:1px solid #aac2bb;padding-bottom:10px;font:700 12px/1.6 system-ui;letter-spacing:.1em;color:#12695e}
h1,h2,p{margin:0}h1{font:normal 28px/1.3 Georgia,serif}h2{font-size:16px}
small,.note,footer{font-size:13px;color:#506566}footer{margin-top:14px}
nav{margin:15px 0;justify-content:flex-start}
button,select{border:1px solid #b3c8c4;border-radius:5px;padding:7px 10px;font:inherit;color:inherit;background:#fff;cursor:pointer}
button:hover{border-color:#116c60}button[aria-pressed=true]{background:#12685c;color:white}
button:focus-visible,canvas:focus-visible,select:focus-visible{outline:3px solid #328ac1;outline-offset:3px}
#status{margin:14px 0;padding:12px 16px;background:#def3e9;border-left:4px solid #066854}
#status.hold{background:#ffeddb;color:#793706;border-color:#a84700}
#decision{font-size:19px}#reasons{font:13px/1.7 monospace;overflow-wrap:anywhere}
.columns{display:grid;grid-template-columns:1fr 1.2fr;gap:15px;align-items:start}
article{background:white;padding:16px;border-radius:8px;min-width:0;border:1px solid #d9e1dc}
canvas{display:block;width:100%;margin:10px auto;cursor:crosshair}
#map{max-width:410px;touch-action:manipulation}
#legend{display:flex;gap:8px;align-items:center;font:13px system-ui}
#legend span{flex:1;height:11px;background:linear-gradient(90deg,#e8f4eb,#1b897f,#123047);border-radius:4px}
#right{display:grid;gap:13px;min-width:0}
dl{display:grid;grid-template-columns:62px 1fr;gap:4px;margin:9px 0;font-size:14px}
dd{margin:0;word-break:break-word;font-family:monospace}dt{color:#435859}
#xy{font-weight:bold}#motion{font-size:18px;color:#096559}#xy,#checks,#gapValues{overflow-wrap:anywhere}
#plot{margin:3px 0;width:100%}#checks{margin-top:8px}#gapValues{font-weight:600;font-size:14px}
@media(max-width:725px){main{padding:10px}.columns{grid-template-columns:1fr}h1{font-size:23px}article{padding:12px}nav{gap:5px}button{padding:6px}}
</style></head>
<body><main>
<header><span>PAPYRUS RIDGE &nbsp; / &nbsp; NEIGHBOUR REVIEW</span><span>OFFLINE · READ ONLY</span></header>
<nav aria-label="Choose site" id="sites"></nav>
<div class="row"><h1 id="title"></h1><small id="scan"></small></div>
<section id="status" aria-live="polite"><strong id="decision"></strong><div id="reasons"></div></section>
<div class="columns">
<article>
<div class="row"><h2>Native point movement</h2><select id="method" aria-label="Preview method"></select></div>
<canvas width="930" height="930" tabindex="0" id="map" aria-label="Movement at each mesh point. Use arrow keys to inspect."></canvas>
<div id="legend">0<span></span><b id="limit"></b></div>
<p id="boundary" class="note"></p>
</article>
<div id="right">
<article><div class="row"><h2 id="xy"></h2><b id="motion"></b></div>
<dl><dt>Before</dt><dd id="before"></dd><dt>Preview</dt><dd id="after"></dd></dl>
<p class="note">Native XYZ voxels · zero-based indices. Hover, tap or use the arrow keys on the grid.</p>
<div class="row" style="margin-top:10px"><button id="center">Centre</button><button id="peak">Largest move</button></div>
</article>
<article><h2 id="gapTitle"></h2>
<canvas id="plot" width="900" height="310" aria-label="Original centre-row gaps to the previous and next turns in micrometres"></canvas>
<p id="gapValues"></p><p class="note" id="support"></p></article>
<article><h2>Geometry warnings</h2><p id="checks" class="note"></p></article>
</div></div>
<footer>Diagnostic comparison only. Check the sheet in raw CT before editing. No CT is displayed here. No mesh is changed or exported.<br>
AI-assisted analysis · Papyrus Ridge · Mesh derivatives CC BY-NC 4.0 · Vesuvius Challenge / G. Angelotti et al. · spiral-fit-repair by Abd Elilah and VOLUTA by AndreasHad04</footer>
</main>
<script type="application/json" id="records">@@DATA@@</script>
<script>
'use strict';
const $=id=>document.getElementById(id), show=(id,s)=>$(id).textContent=s;
const records=JSON.parse($('records').textContent), menu=$('method'), map=$('map'), plot=$('plot');
const names={ridge:'Ridge',bend:'Minimum bending',point:'One point'}, clamp=x=>Math.min(n-1,Math.max(0,x));
let rec,n,r,c,grid,move,alt,peak,limit,unchecked;
const locked=(i,j)=>Math.min(i,j,n-1-i,n-1-j)<=rec.stride;
const motion=(a,b)=>Math.hypot(...a.map((x,i)=>x-b[i]))*rec.pitch_um;
const number=x=>Number.isFinite(x)?x.toFixed(1)+' µm':'unknown';
const turnLabel=offset=>(rec.scan==='20260102150214'?'w':'t')+String(rec.turn+offset).padStart(3,'0');
const reasonLabel=s=>({
 untrusted_rim:'Some fixed points lack support',
 unsupported_boundary:'The rim lacks two reliable neighbours',
 possible_sheet_switch:'Opposing gap changes across columns',
 uncertain_original_neighbours:'Neighbour evidence is incomplete',
 locked_interior:'Protected points in the interior',
 tear_or_intentional_cut:'Declared tear or cut',
 original_near_contact:'Original comes within 30 µm of a neighbour',
 original_not_bracketed:'Both neighbours can lie on the same side',
 boundary_contact:'Rim comes within 30 µm of a neighbour'
})[s]||s.replaceAll('_',' ');
function load(k){
 rec=records[k]; n=rec.original_xyz.length;
 [...$('sites').children].forEach((b,i)=>b.setAttribute('aria-pressed',i===k?'true':'false'));
 const label=rec.scan==='20260102150214'?'w':'t';
 show('title','Site '+rec.site+'  ·  '+label+String(rec.turn).padStart(3,'0')+'  ·  centre '+rec.center_rc.join(', '));
 show('scan',rec.scan+'  ·  '+rec.pitch_um+' µm/voxel');
 $('status').className=rec.decision==='HOLD'?'hold':'';
 show('decision',rec.decision+'  ·  '+({HOLD:'No edit. Inspect the surrounding sheets.',KEEP:'Retain the original surface.',REDRAW:'Review the '+names[rec.selection]+' proposal in CT.'})[rec.decision]);
 show('reasons',rec.reasons.map(reasonLabel).join(' · '));
 unchecked=new Set((rec.unchecked_rim_rc||[]).map(([i,j])=>(i-rec.origin_rc[0])*n+(j-rec.origin_rc[1])));
 const prior=menu.value;
 menu.replaceChildren();
 for(const key of Object.keys(names))if(rec.alternatives_xyz[key])menu.add(new Option(names[key],key));
 menu.disabled=!menu.length;
 if(menu.disabled)menu.add(new Option('No preview',''));
 if(rec.alternatives_xyz[prior])menu.value=prior;
 r=c=(n-1)/2;
 limit=Math.max(1,...Object.values(rec.metrics||{}).map(x=>x.move_um||0));
 show('gapTitle','Original gaps · row '+rec.center_rc[0]);
 show('boundary','Grey rim · '+rec.fixed_points+' fixed points. '+(unchecked.size?'Ochre marks '+unchecked.size+' untrusted rim points. ':'')+(menu.disabled?'':'Scale shared across previews at this site.'));
 change();
}
function change(){
 alt=rec.alternatives_xyz[menu.value];
 peak=[0,0];
 move=rec.original_xyz.map((row,i)=>row.map((a,j)=>alt?motion(a,alt[i][j]):0));
 for(let i=0;i<n;i++)for(let j=0;j<n;j++)if(move[i][j]>move[peak[0]][peak[1]])peak=[i,j];
 limit=Math.max(limit,move[peak[0]][peak[1]]);
 $('peak').disabled=!alt;
 $('legend').style.display=alt?'flex':'none';
 show('limit',number(limit));
 const flags=key=>rec.metrics?.[key]?.flags?.map(reasonLabel).join(', ')||'none recorded';
 show('checks',alt?'Original — '+flags('original')+'. '+names[menu.value]+' — '+flags(menu.value)+'.':'No proposal available. See the hold reasons above.');
 grid=document.createElement('canvas');grid.width=grid.height=map.width;
 const ctx=grid.getContext('2d'),s=grid.width/n;
 ctx.fillStyle='#f8fbf9';ctx.fillRect(0,0,grid.width,grid.height);
 for(let i=0;i<n;i++)for(let j=0;j<n;j++){
  const u=2*move[i][j]/limit, t=u<1?u:u-1;
  const [a,b]=u<1?[[232,244,235],[27,137,127]]:[[27,137,127],[18,48,71]];
  ctx.fillStyle=unchecked.has(i*n+j)?'#d49543':locked(i,j)?'#bccdcb':!alt?'#ecedec':'rgb('+a.map((x,h)=>Math.round(x+(b[h]-x)*t)).join(',')+')';
  ctx.fillRect(j*s,i*s,s-1.5,s-1.5);
 }
 draw();
}
function draw(){
 const ctx=map.getContext('2d'),s=map.width/n;
 ctx.drawImage(grid,0,0);
 ctx.strokeStyle='white';ctx.lineWidth=9;ctx.strokeRect(c*s+4,r*s+4,s-9,s-9);
 ctx.strokeStyle='#b54300';ctx.lineWidth=5;ctx.strokeRect(c*s+4,r*s+4,s-9,s-9);
 show('xy','Row '+(r+rec.origin_rc[0])+' · column '+(c+rec.origin_rc[1])+(unchecked.has(r*n+c)?' · fixed, untrusted':locked(r,c)?' · fixed':''));
 show('motion',alt?number(move[r][c]):'No preview');
 show('before',rec.original_xyz[r][c].join(', '));
 show('after',alt?alt[r][c].join(', '):'Unavailable');
 gaps();
}
function gaps(){
 const m=rec.metrics?.original;
 plot.hidden=!m;plot.style.display=m?'block':'none';
 if(!m){show('gapValues','Unknown');show('support','No distances were measured.');return;}
 const row=m.centre_row_um,mask=m.centre_row_supported;
 const ok=i=>row[i].every(Number.isFinite)&&(mask?mask[i]===true:m.untrusted_points===0&&m.nonbracketed_points===0);
 const g=plot.getContext('2d'),x=i=>78+782*i/(n-1);
 const high=Math.max(50,Math.ceil(Math.max(...row.flat(),0)/50)*50);
 const y=d=>245-195*d/high;
 g.clearRect(0,0,900,310);g.font='23px system-ui';
 for(let i=0;i<n;i++)if(!ok(i)){
   g.fillStyle='#f0ede6';const w=782/(n-1);
   g.fillRect(x(i)-w*.42,42,w*.84,203);
 }
 g.fillStyle='#536469';g.textAlign='right';g.lineWidth=1;g.strokeStyle='#b5c6c2';
 for(const v of [0,high/2,high]){
  g.beginPath();g.moveTo(78,y(v));g.lineTo(860,y(v));g.stroke();g.fillText(v,65,y(v)+7);
 }
 g.textAlign='center';
 for(const j of [0,(n-1)/2,n-1])g.fillText(rec.origin_rc[1]+j,x(j),282);
 g.fillStyle='#596469';g.fillText('µm',40,25);
 g.strokeStyle='#813f14';g.lineWidth=2;g.beginPath();g.moveTo(x(c),42);g.lineTo(x(c),245);g.stroke();
 for(const k of [0,1]){
  g.fillStyle=g.strokeStyle=k?'#a34912':'#006c64';g.lineWidth=4;
  g.fillText(turnLabel(k?1:-1),k?577:319,27);
  for(let i=0;i<n;i++)if(ok(i)){
   const v=y(row[i][k]);g.beginPath();
   if(i>0&&ok(i-1)){g.moveTo(x(i-1),y(row[i-1][k]));g.lineTo(x(i),v);g.stroke();}
   g.beginPath();g.arc(x(i),v,i===c?8:4.8,0,2*Math.PI);g.fill();
  }
 }
 show('gapValues','Column '+(c+rec.origin_rc[1])+' · '+(ok(c)?turnLabel(-1)+' '+number(row[c][0])+' · '+turnLabel(1)+' '+number(row[c][1]):'Unknown pair'));
 show('support',row.filter((_,i)=>ok(i)).length+' of '+n+' supported pairs. Shaded columns lack reliable two-sided support. The profile always uses the centre row.');
}
function select(i,j){r=clamp(i);c=clamp(j);draw();}
map.onpointermove=map.onpointerdown=e=>{
 const box=map.getBoundingClientRect();
 select(Math.floor((e.clientY-box.top)/box.height*n),Math.floor((e.clientX-box.left)/box.width*n));
};
plot.onpointerdown=e=>{const a=plot.getBoundingClientRect();select((n-1)/2,Math.round(((e.clientX-a.left)*900/a.width-78)*(n-1)/782));};
map.onkeydown=e=>{
 const delta={ArrowLeft:[0,-1],ArrowRight:[0,1],ArrowUp:[-1,0],ArrowDown:[1,0]}[e.key];
 if(delta){e.preventDefault();select(r+delta[0],c+delta[1]);}
};
$('center').onclick=()=>select((n-1)/2,(n-1)/2);
$('peak').onclick=()=>select(...peak);
menu.onchange=change;
records.forEach((d,i)=>{const b=document.createElement('button');b.textContent='Site '+d.site;b.onclick=()=>load(i);$('sites').append(b);});
load(0);
</script></body></html>"""
