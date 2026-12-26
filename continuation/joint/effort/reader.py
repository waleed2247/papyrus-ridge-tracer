"""Build a local, seed-only PHerc. 332 landmark reader, with no online dependencies."""
import argparse
import base64
from io import BytesIO
from PIL import Image
import csv
from hashlib import sha256
import json
from pathlib import Path
import sys

import numpy as np
from scipy.ndimage import map_coordinates

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
EXT = ROOT/'fibers/coverage/rescue/external'
sys.path[:0] = [str(HERE.parent), str(ROOT)]
from edge_grid import frame
from plate import _read, _section, _uri

# Pixel (X0, Y0) is the center of the last approved vertex in row 20.
X0, Y0, WIDTH, HEIGHT = 95, 170, 268, 341
OFFSETS = (-8, -4, 0, 4, 8)
INNER, OUTER = 140, 155
TAGS = ('4500', '5500', '_graph', '_next', '_lower')


def _inputs(work, pred, patch):
    """Only the first 40 approved columns enter this calculation."""
    if patch.startswith('fresh_'):
        with (HERE/'fresh.csv').open(newline='') as f:
            record, = [r for r in csv.DictReader(f) if r['case']==patch]
        pin = record['start_sha256']
        pins = {}
        for tag in TAGS:
            for key,value in json.loads((EXT/('ct'+tag+'.json')).read_text()).items():
                if pins.setdefault(key,value)!=value:
                    raise ValueError('inconsistent CT pins')
        if len(pins)!=358:
            raise ValueError('incomplete CT manifest')
    else:
        pin = None
        for tag in TAGS:
            with (EXT/('pilot'+tag+'.csv')).open(newline='') as f:
                for item in csv.DictReader(f):
                    if item['patch'] == patch:
                        pin = item['start_sha256']
                        break
            if pin:
                break
        if not pin:
            raise ValueError('unknown patch')
        pins = json.loads((EXT/('ct'+tag+'.json')).read_text())
    with np.load(Path(pred)/(patch+'.npz'), allow_pickle=False) as file:
        seed = np.array(file['wide'][:, :40], dtype='<f4', copy=True)
    if seed.shape != (40,40,3) or sha256(seed.tobytes()).hexdigest() != pin:
        raise ValueError('approved strip mismatch')
    seed = seed.astype(float)
    axis, across, normal = frame(seed)
    basis = np.stack((axis,normal,across))
    if not np.allclose(basis@basis.T, np.eye(3), atol=1e-8):
        raise ValueError('invalid frame')
    origin = seed[20,-1]
    return seed, origin, basis, Path(work)/'ct', pins


def _slices(origin,basis,cache,pins,offsets):
    # One display pixel per level-2 voxel. CT is sampled at level 3.
    t,y,x = np.meshgrid(offsets,np.arange(HEIGHT)-Y0,np.arange(WIDTH)-X0,indexing='ij')
    xyz = (np.stack((x,y,t),-1)@basis + origin - .5)/2
    lo = np.floor(xyz.min((0,1,2))).astype(int)-1
    hi = np.ceil(xyz.max((0,1,2))).astype(int)+1
    ct = _read(cache,lo,hi,pins)
    return map_coordinates(ct,np.moveaxis((xyz-lo)[...,::-1],-1,0),order=1)


def validate_mark(work, pred, patch, xyz):
    """Require the central section, a valid displayed pixel and the target arc."""
    _,origin,basis,cache,pins = _inputs(work,pred,patch)
    xyz = np.asarray(xyz,float)
    if xyz.shape!=(3,) or not np.isfinite(xyz).all():
        raise ValueError('expected finite level-2 XYZ')
    x,y,z = (xyz-origin) @ basis.T
    radius = np.hypot(x,y)
    if abs(z)>2e-6 or x < -2e-6 or not INNER-2e-6 <= radius <= OUTER+2e-6:
        raise ValueError('outside central target arc')
    # The reader snaps to pixel centers, then exports six-decimal XYZ.
    col,row = round(x)+X0,round(y)+Y0
    if abs(x-round(x))>2e-6 or abs(y-round(y))>2e-6:
        raise ValueError('mark must be at a displayed pixel center')
    image = _slices(origin,basis,cache,pins,[0])[0]
    if not np.isfinite(image[row,col]):
        raise ValueError('mark on uncached CT')
    return True


def compact(view,lo,hi):
    """Losslessly re-encode the same 64-level windowed pixels as the CT plates."""
    raw = base64.b64decode(_uri(view,lo,hi).split(',',1)[1])
    image = Image.open(BytesIO(raw)).convert('RGB')
    buf = BytesIO()
    image.save(buf,format='WEBP',lossless=True,method=4)
    data = buf.getvalue()
    if Image.open(BytesIO(data)).convert('RGB').tobytes()!=image.tobytes():
        raise ValueError('display pixel mismatch')
    return 'data:image/webp;base64,' + base64.b64encode(data).decode()


def panel(work,pred,patch):
    seed,origin,basis,cache,pins = _inputs(work,pred,patch)
    stack = _slices(origin,basis,cache,pins,OFFSETS)
    lo,hi = np.nanpercentile(stack,[1,99.5])
    if not hi>lo:
        raise ValueError('no CT contrast')
    # Do not extrapolate the approved sheet through a contact.
    chart = (seed-origin) @ basis.T
    lines = [(_section(chart,t)+[X0+.5,Y0+.5]).round(3).tolist() for t in OFFSETS]
    if not all(lines):
        raise ValueError('no seed intersection')
    # Only target pixels can be clicked. No need to serialize the others.
    y,x = np.indices(stack[2].shape)
    radius = np.hypot(x-X0,y-Y0)
    target = (x>=X0) & (radius>=INNER) & (radius<=OUTER)
    invalid = np.flatnonzero(target & ~np.isfinite(stack[2]))
    return dict(patch=patch,origin=origin.tolist(),basis=basis[:2].tolist(),lines=lines,
                frames=[compact(view,lo,hi) for view in stack],missing=invalid.tolist())


def build(work,pred,patches,target,session):
    if not patches or len(set(patches)) != len(patches):
        raise ValueError('need distinct patch IDs')
    order = sorted(patches,key=lambda name:sha256((str(session)+'/'+name).encode()).digest())
    state = dict(w=WIDTH,h=HEIGHT,x=X0,y=Y0,inner=INNER,outer=OUTER,
                 offsets=OFFSETS,cases=[panel(work,pred,p) for p in order])
    embedded = json.dumps(state,allow_nan=False,separators=(',',':')).replace('<','\\u003c')
    with Path(target).open('x',encoding='utf8') as f:
        f.write(PAGE.replace('__STATE__',embedded))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('work',type=Path)
    cli.add_argument('target',type=Path)
    cli.add_argument('patches',nargs='+')
    cli.add_argument('--pred',type=Path)
    cli.add_argument('--session',type=int,default=1)
    args=cli.parse_args()
    build(args.work,args.pred or args.work/'out',args.patches,args.target,args.session)


PAGE = r"""<!doctype html>
<html lang="en"><head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'none'">
<title>Follow the sheet · PHerc. 332</title>
<style>
*{box-sizing:border-box}
:root{color-scheme:dark;font:16px/1.52 system-ui,sans-serif;background:#0a1219;color:#eaf0f4}
body{max-width:1070px;margin:auto;padding:0 20px 28px}
header,.flex{display:flex;align-items:center;justify-content:space-between;gap:12px}
header{padding:16px 0;border-bottom:1px solid #304151;margin-bottom:18px}
.tag{font-size:.74rem;font-weight:650;letter-spacing:.13em;text-transform:uppercase;color:#8fabc0}
header b{font-size:1.12rem}
#progress{font-variant-numeric:tabular-nums;color:#98dfe1}
main{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(330px,1fr);gap:28px;align-items:start}
#scan{width:100%;background:#05090e;border:1px solid #243543;border-radius:12px;text-align:center;padding:9px 0}
canvas{display:block;width:min(100%,55vh);height:auto;margin:auto;cursor:crosshair;touch-action:manipulation}
.mini{font-size:.79rem;color:#9db4c5}
p{margin:.7em 0;color:#c3d0db}
h1{font-size:clamp(1.6rem,3vw,2.15rem);letter-spacing:-.03em;margin:.3em 0 0;line-height:1.1}
strong{color:#fff}
button{border-radius:8px;color:#edf6fb;background:#1a2a37;font:inherit;font-size:.9rem;font-weight:620;padding:.72em .9em;border:1px solid #385162;cursor:pointer;min-height:42px}
button:hover:enabled{background:#2b4052}
button:disabled{opacity:.47;cursor:default}
button[aria-pressed=true],button.primary{color:#091620;background:#86eddf;border-color:#86eddf}
button.primary:hover:enabled{background:#c9fff7}
:focus-visible{outline:2px solid #fdbc60;outline-offset:3px}
#planes{display:flex;gap:6px}
#planes button{flex:1;padding:.56em .25em;font-variant-numeric:tabular-nums}
#planes button:nth-child(3){flex:1.6}
#planeLabel{margin:1.35em 0 .5em}
#status{color:#edf7f7;min-height:3.2em;font-size:.91rem;margin:1em 0 .5em}
#act{display:flex;flex-wrap:wrap;gap:9px;margin:.45em 0 1.2em}
#act button{flex:1}
#save{width:100%}
#note{color:#a9bece;font-size:.84em}
#track{border-radius:2px;height:3px;background:#314252}
#bar{height:100%;background:#86eddf;transition:width .2s ease}
details{font-size:.86rem;color:#a6bdcf;border-top:1px solid #2a3c4a;padding:10px 0}
summary{cursor:pointer}
a{color:#8de9df}
[hidden]{display:none!important}
@media(max-width:760px){
body{padding:0 13px 20px}header{margin-bottom:10px;padding:10px 0}main{display:flex;flex-direction:column;gap:0;align-items:stretch}
aside{display:contents}#intro{order:-1;margin-bottom:.4em}#intro h1{font-size:1.33rem}#intro p{font-size:.92rem;margin:.38em 0}#intro .tag{display:none}
#scan{padding:5px 0}canvas{width:min(100%,48vh)}
#planeLabel{margin-top:.55em}#status{margin-top:.5em;min-height:auto}
#track{display:none}button{min-height:44px}header .tag{display:none}
}
</style>
</head>
<body>
<header><div><b>Papyrus Ridge</b> <span class="tag">&nbsp; / &nbsp; PHerc. 332</span></div><span id="progress"></span></header>
<main>
<div id="scan">
<canvas id="ct" width="1072" height="1364" tabindex="0" aria-label="CT section. Use arrow keys to position the cursor and Enter to mark."></canvas>
<span class="mini" id="caption">CT cross-section · 19.192 µm per source voxel</span>
</div>
<aside>
<div id="intro"><div id="track"><div id="bar"></div></div>
<h1>Follow the sheet</h1>
<p>Start at the <b style="color:#84ffee">turquoise line</b>. Follow that same sheet to the right. On the central slice, mark its middle between the <b style="color:#ffd487">gold arcs</b>, about 1.4 mm from the dot.</p>
<p class="mini">One click locks your answer. If the sheet turns away, disappears or could be either of two layers, choose <strong>Ambiguous</strong>.</p>
</div>
<div id="planeLabel" class="flex"><span class="tag">Parallel slices</span><span class="mini">Offset in µm</span></div>
<div id="planes" role="group" aria-label="Parallel slices"></div>
<div class="flex" style="margin-top:.6em">
<button id="overlay" type="button">Hide lines</button>
<label>Contrast <input id="contrast" type="range" min="70" max="200" value="100" style="width:100px;vertical-align:middle;accent-color:#86eddf"></label>
</div>
<div role="status" aria-live="polite" id="status">Loading CT sections…</div>
<div id="act"><button id="unsure" disabled>Ambiguous</button><button id="next" class="primary" disabled>Next</button></div>
<button id="save" disabled>Download CSV</button>
<p id="note">Keep this tab open. Responses live in memory until downloaded. The CSV records your point or abstention and elapsed wall time per case.</p>
<details><summary>Viewing controls</summary>
<p>Use adjacent slices to check continuity through contacts. The seed line is the actual intersection of the checked starting strip with each slice. Blue pixels have no cached data.</p>
<p>Focus the image, then use the arrow keys to move one display pixel. Hold Shift to move five. Press Enter to mark. Keys 1–5 switch slices, 3 returns to the center. Use Tab to reach all controls.</p>
<p>The gold band marks straight-line distance from the starting dot. Only central-slice pixels in that band are eligible.</p>
</details>
<details><summary>Data and privacy</summary>
<p>This offline reader sends nothing. Download before closing. Share your CSV only with the researcher you choose. A partial download is fine. Keep the latest copy, since each download includes all earlier responses.</p>
<p>Giorgio Angelotti et al., <i>Vesuvius Challenge – CT Scans of Herculaneum Papyri</i>. PHerc. 332, scan 20251211183505. Papyrus Ridge resampled, windowed and annotated the oblique sections. Data and views under CC BY-NC 4.0. Source https://scrollprize.org/data · Terms https://creativecommons.org/licenses/by-nc/4.0/</p>
</details>
</aside>
</main>
<script>
'use strict';
const D=__STATE__, get=id=>document.getElementById(id), canvas=get('ct'), ctx=canvas.getContext('2d');
const rows=[], buttons=[], center=2;
let index=0, plane=center, current, images, missing, active=false, locked=false, cursor=null, point=null, start=0, lines=true;
canvas.width=D.w*4; canvas.height=D.h*4;
const info=message=>get('status').textContent=message;
const isFree=()=>active && !locked;
function hint(){
  if(!isFree())return;
  info(plane===center?'Choose one point on the same sheet, or mark this case ambiguous.':'Viewing a neighboring slice. Return to Center to mark the sheet.');
}
function draw(){
  if(!active)return;
  ctx.setTransform(4,0,0,4,0,0);
  ctx.filter='contrast('+get('contrast').value+'%)';
  ctx.drawImage(images[plane],0,0,D.w,D.h);
  ctx.filter='none';
  if(lines){
    ctx.lineCap='round';ctx.lineJoin='round';
    ctx.beginPath();
    for(const [[ax,ay],[bx,by]] of current.lines[plane]){
      ctx.moveTo(ax,ay);ctx.lineTo(bx,by);
    }
    for(const [color,width] of [['#061719',2.15],['#66ffec',1.1]]){
      ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
    }
    if(plane===center){
      ctx.beginPath();ctx.arc(D.x+.5,D.y+.5,2.25,0,Math.PI*2);
      ctx.fillStyle='#66ffec';ctx.fill();ctx.strokeStyle='#061719';ctx.lineWidth=.7;ctx.stroke();
      ctx.setLineDash([3,2.5]);
      for(const r of [D.inner,D.outer]){
        ctx.beginPath();ctx.arc(D.x+.5,D.y+.5,r,-Math.PI/2,Math.PI/2);
        for(const [c,l] of [['#1c160c',1.3],['#ffd487',.8]]){
          ctx.lineWidth=l;ctx.strokeStyle=c;ctx.stroke();
        }
      }
      ctx.setLineDash([]);
    }
    ctx.fillStyle='rgba(4,17,24,.85)';ctx.fillRect(4,D.h-24,61,20);
    ctx.strokeStyle='#fff';ctx.fillStyle='#fff';ctx.lineWidth=1.2;
    ctx.beginPath();ctx.moveTo(8,D.h-9);ctx.lineTo(8+.5/.009596,D.h-9);ctx.stroke();
    ctx.font='6px system-ui';ctx.fillText('0.5 mm',8,D.h-13);
  }
  const pos=point || cursor;
  if(plane===center && pos){
    const [x,y]=pos;
    ctx.beginPath();ctx.arc(x+.5,y+.5,3,0,Math.PI*2);
    ctx.strokeStyle='#020709';ctx.lineWidth=2.1;ctx.stroke();
    ctx.strokeStyle=point?'#ff9677':'#fff';ctx.lineWidth=1.1;ctx.stroke();
  }
}
function show(i){
  if(!isFree())return;
  plane=i;
  buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===plane)));
  get('caption').textContent=(i===center?'Center':'Context only')+' · 19.192 µm per source voxel';
  draw();hint();
}
D.offsets.forEach((offset,i)=>{
  const b=document.createElement('button');
  b.disabled=true;b.textContent=i===center?'Center':(offset>0?'+':'')+Math.round(offset*9.596);
  b.onclick=()=>show(i);buttons.push(b);get('planes').appendChild(b);
});
async function load(){
  active=false;locked=false;point=cursor=null;lines=true;
  get('overlay').textContent='Hide lines';get('contrast').value=100;
  for(const b of [...buttons,get('next'),get('unsure')])b.disabled=true;
  get('next').textContent=index===D.cases.length-1?'Finish':'Next';
  get('progress').textContent='Case '+(index+1)+' of '+D.cases.length;
  get('bar').style.width=100*index/D.cases.length+'%';
  info('Loading CT sections…');
  current=D.cases[index];missing=new Set(current.missing);
  images=current.frames.map(src=>{const im=new Image();im.src=src;return im;});
  try{await Promise.all(images.map(im=>im.decode()));}catch(e){info('A CT section failed to load. Download any completed rows and stop.');return;}
  active=true;
  for(const b of [...buttons,get('unsure')])b.disabled=false;
  show(center);start=performance.now();
  if(index>0)canvas.focus();
}
function answer(xy=null){
  if(!isFree())return;
  const seconds=(performance.now()-start)/1000;
  let xyz=['','',''];
  if(xy){
    if(plane!==center){hint();return;}
    const [x,y]=xy, dx=x-D.x, dy=y-D.y, r=Math.hypot(dx,dy);
    if(dx<0 || r<D.inner || r>D.outer){info('Mark inside the band between the gold arcs.');return;}
    if(missing.has(y*D.w+x)){info('No CT data at that pixel. Choose another point or Ambiguous.');return;}
    xyz=current.origin.map((v,i)=>(v+dx*current.basis[0][i]+dy*current.basis[1][i]).toFixed(6));
  }
  if(plane!==center)show(center);
  point=xy;cursor=null;locked=true;
  rows.push([current.patch,xy?'marked':'ambiguous',...xyz,seconds.toFixed(3)]);
  for(const b of [...buttons,get('unsure')])b.disabled=true;
  get('save').disabled=false;get('next').disabled=false;
  get('bar').style.width=100*rows.length/D.cases.length+'%';
  get('save').textContent='Download CSV ('+rows.length+' of '+D.cases.length+')';
  info((xy?'Point recorded.':'Ambiguity recorded.')+' '+(rows.length===D.cases.length?'All cases complete. Download the CSV.':'Continue when ready.'));
  draw();get('next').focus();
}
canvas.addEventListener('click',e=>{
  if(!isFree()||!e.detail)return;
  const box=canvas.getBoundingClientRect();
  answer([Math.floor((e.clientX-box.left)*D.w/box.width),Math.floor((e.clientY-box.top)*D.h/box.height)]);
});
canvas.onkeydown=e=>{
  if(!isFree() || plane!==center)return;
  if(e.key==='Enter'){e.preventDefault();if(cursor)answer(cursor);return;}
  const v={ArrowLeft:[-1,0],ArrowRight:[1,0],ArrowUp:[0,-1],ArrowDown:[0,1]}[e.key];
  if(!v)return;
  e.preventDefault();cursor=cursor||[D.x,D.y];
  cursor=cursor.map((a,i)=>Math.min((i?D.h:D.w)-1,Math.max(0,a+v[i]*(e.shiftKey?5:1))));
  draw();
};
document.addEventListener('keydown',e=>{
  if(!e.ctrlKey&&!e.altKey&&!e.metaKey&&/^[1-5]$/.test(e.key))show(Number(e.key)-1);
});
get('overlay').onclick=()=>{lines=!lines;get('overlay').textContent=lines?'Hide lines':'Show lines';draw();};
get('contrast').oninput=draw;
get('unsure').onclick=()=>answer();
get('next').onclick=()=>{
  if(!locked)return;
  if(rows.length===D.cases.length){get('next').disabled=true;get('save').focus();return;}
  index++;load();
};
get('save').onclick=()=>{
  const csv=['patch,status,x,y,z,elapsed_seconds',...rows.map(r=>r.join(','))].join('\r\n')+'\r\n';
  const a=document.createElement('a');
  a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));
  a.download='pherc332-marks.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
load();
</script></body></html>
"""


if __name__=='__main__':
    main()
