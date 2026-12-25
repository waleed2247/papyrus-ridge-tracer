"""Build a standalone HTML gallery of PHerc. 139 target support. Add benchmark labels only with --labels."""
import argparse
import base64
import io
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image


from cards import category, load
from review_tiles import SIDE, counts, minimum_windows


def encoded(image, bits=2):
    buf = io.BytesIO()
    image.save(buf, 'PNG', bits=bits, optimize=True)
    return base64.b64encode(buf.getvalue()).decode('ascii')


def record(path):
    v, raw, l, s, _, _ = load(path)
    if len(v) % SIDE:
        raise ValueError('Expected multiples of eight')
    near, seeded = l <= 36, s <= 36
    image = Image.fromarray(category(v,l,s))
    image.putpalette([36,47,62, 227,231,234, 108,197,190, 12,95,102])
    full = counts(v) == SIDE**2
    options = full & (full.sum(axis=1,keepdims=True) >= 2)

    def picks(signal):
        return [np.flatnonzero(row).tolist() for row in minimum_windows(options, signal)]

    return dict(name=path.stem, n=len(v), total=v.size, local=int(near.sum()),
                seed=int(seeded.sum()), missing=int((~v).sum()),
                traces=picks(near), raw=picks(raw), png=encoded(image))


def add_labels(cases, folder):
    # Selections are fixed by record() before labels are read.
    with Path(__file__).with_name('wrong_cells.csv').open() as f:
        pins = {r['case']:r['mask_sha256'] for r in csv.DictReader(f)}
    for c in cases:
        data = np.load(folder/(c['name']+'.npy'), allow_pickle=False)
        if (data.dtype != bool or data.shape != (c['n'],c['n']) or
                hashlib.sha256(data.tobytes()).hexdigest() != pins[c['name']]):
            raise ValueError('Unexpected benchmark labels')
        image = Image.fromarray(data.astype('u1'))
        image.putpalette([227,231,234, 202,69,32])
        c.update(flags=encoded(image,1), flagged=int(data.sum()))


HTML = r"""<!doctype html>
<html lang="en"><head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Fiber support · PHerc. 139 · Papyrus Ridge</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#20333d;background:#f3f5f3;font:15px/1.45 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main{max-width:1130px;margin:auto;padding:24px}h1,h2,p{margin:0}h1{font-size:clamp(27px,4vw,39px);letter-spacing:-.035em;line-height:1.2}
.top{display:flex;justify-content:space-between;color:#0c5f66;text-transform:uppercase;font-size:12px;letter-spacing:.1em;font-weight:750;margin-bottom:9px}
.intro{color:#465761;margin:8px 0 18px}.layout{display:grid;grid-template-columns:1fr 338px;gap:18px}
section,aside{min-width:0;background:white;border:1px solid #d6dfdb;border-radius:15px;padding:20px}
.flex{display:flex;align-items:center;justify-content:space-between;gap:7px}.nav{display:flex;gap:6px}h2{font-size:21px;line-height:1.25}
button,a{font:inherit;border:1px solid #b9c9c9;color:#17444b;background:white;padding:8px 12px;border-radius:8px;cursor:pointer;text-decoration:none}
button:hover,a:hover{background-color:#edf8f6}button:focus-visible:focus-visible,a:focus-visible{outline:3px solid #ca7522}
.nav button{min-width:43px;min-height:43px;padding:5px;font-size:20px}
small,.muted{font-size:13px;color:#51656e}#name{font:12px/1.4 ui-monospace,monospace;color:#4d6570;margin:6px 0 14px;overflow-wrap:anywhere}
.stats{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.metric{padding:11px;background:#f2f6f6;border-radius:9px}.metric b{display:block;font-size:clamp(22px,3vw,28px);line-height:1.35;color:#0c5f66}.metric:last-child b{color:#242f3e}
.metric span{font-weight:600;font-size:14px}.metric small{display:block}
figure{margin:12px auto 10px;max-width:min(100%,460px)}figcaption{margin:0 0 5px;font-size:12px;color:#51656e}
img{display:block;image-rendering:pixelated}#map{width:100%;aspect-ratio:1;outline:1px solid #b8c8ca}
#save{padding:4px 9px;font-size:12px}
#grid{position:relative}#boxes{position:absolute;inset:0;pointer-events:none}
#boxes i{position:absolute;border:1.6px solid #131f2b;box-shadow:inset 0 0 0 1px #fff}
#boxes i.tie{border:1.4px dashed #37475c;box-shadow:none}
.choices{display:flex;gap:3px}
.choices button{padding:7px 9px;font:600 13px system-ui}
.choices [aria-pressed=true]{background:#0c5f66;border-color:#0c5f66;color:white}
#sort button{flex:1}.tools{margin:10px auto 5px;max-width:460px;flex-wrap:wrap;font-size:13px}
#note,#labelnote{display:block;margin-top:7px;line-height:1.35}#labelnote:empty{display:none}
.key[hidden]{display:none}
.key{display:grid;grid-template-columns:1fr 1fr;gap:6px 16px;font-size:13px;margin:12px auto;max-width:460px}
.key div{display:flex;align-items:center;gap:7px}.key i{height:14px;width:14px;border-radius:3px;flex-shrink:0}
.desc{border-top:1px solid #d6dfdb;padding-top:11px;font-size:13px;color:#465761}
aside{display:flex;flex-direction:column;padding:16px;gap:10px}
#gallery{flex:1 1 0;min-height:360px;overflow:auto;display:flex;flex-direction:column;gap:5px;padding:4px}
.item{text-align:left;display:grid;grid-template-columns:52px 1fr auto;gap:10px;align-items:center;padding:8px;border:1px solid transparent;flex:none}
.item img{width:52px;height:52px;border-radius:4px}.item b{font-size:14px;display:block;line-height:1.25}.item small{font-size:12px}
.item.current{background:#eaf7f5;border-color:#0c5f66}.value{text-align:right;font-size:14px;font-weight:700}
footer{margin:14px 0;color:#52626c;font-size:13px}footer p+p{margin-top:6px}
@media(max-width:870px){.layout{grid-template-columns:1fr}#gallery{max-height:345px;min-height:280px}main{max-width:700px;padding:16px}.intro{font-size:14px}section{padding:15px}}
@media(max-width:490px){main{padding:12px}section,aside{padding:11px}h2{font-size:17px}.metric{padding:6px}.stats{gap:5px}.metric span,.metric small{font-size:11px}.key{gap:5px;font-size:12px}.metric b{font-size:21px}.top{font-size:10px}.key i{width:12px;height:12px}#name{font-size:10px}figure{margin-top:8px}}
</style></head>
<body><main>
<header><div class="top"><span>Papyrus Ridge</span><span>PHerc. 139 · Offline</span></div>
<h1>Fiber support across extensions</h1>
<p class="intro">Explore where fiber traces reach a proposed surface. A supported patch can still drift to another sheet.</p></header>
<noscript>Enable JavaScript to browse these embedded maps. No network connection is needed.</noscript>
<div class="layout">
<section id="focus" aria-label="Selected extension">
<div class="flex"><div><h2 id="title" aria-live="polite"></h2><small id="meta"></small></div>
<div class="nav"><button id="prev" aria-label="Previous patch">←</button><button id="next" aria-label="Next patch">→</button></div></div>
<div id="name"></div>
<div class="stats">
<div class="metric"><span>Local support</span><b id="local"></b><small id="localN"></small></div>
<div class="metric"><span>Reaches seed</span><b id="seed"></b><small id="seedN"></small></div>
<div class="metric"><span>Missing</span><b id="missing"></b><small id="missingN"></small></div>
</div>
<div class="flex tools"><div id="rule" class="choices" role="group" aria-label="Choose review boxes">
<button data-choice="traces" aria-pressed="true">Traces</button><button data-choice="raw">Raw field</button><button data-choice="off">No boxes</button></div>
<label id="toggle" hidden><input id="flags" type="checkbox"> Mesh flags</label></div>
<figure><figcaption class="flex"><span>Growth from left to right →</span><a id="save">Save base map</a></figcaption>
<div id="grid"><img id="map" alt="Selected target grid"><div id="boxes" aria-hidden="true"></div></div>
<small id="labelnote"></small><small id="note" aria-live="polite"></small></figure>
<div class="key">
<div><i style="background:#0c5f66"></i>Reaches seed</div><div><i style="background:#6cc5be"></i>Local only</div>
<div><i style="background:#e3e7ea"></i>No local support</div><div><i style="background:#242f3e"></i>Missing prediction</div>
</div>
<p class="desc">Each pixel represents one requested grid site. Local support includes both teal colors. Dark teal marks a nearby chain that also reaches at least 12 voxels into the approved starting strip. The strip is outside the map. All percentages include missing sites in the denominator.</p>
</section>
<aside>
<div class="flex"><h2>Patches</h2><small id="count"></small></div>
<small>Order by lowest support or by name</small>
<div id="sort" class="choices" role="group" aria-label="Patch order">
<button data-choice="local" aria-pressed="true">Local</button><button data-choice="seed">Seed</button><button data-choice="name">Name</button></div>
<div id="gallery" aria-label="Choose a patch"></div></aside></div>
<footer><p><strong>Interpret with care.</strong> These fractions describe nominal grid area. A local sample must lie within six scan voxels in both the surface grid and 3D. Missing coverage, patch length and the fiber model all affect the fractions. Compare similar lengths. Support alone cannot verify sheet identity or predict reliability.</p>
<p>Papyrus Ridge · Vesuvius Challenge · G. Angelotti et al. · Lasagna-Fiber · PHerc. 139 benchmark by M. Nestorović · Derived maps under CC BY-NC 4.0</p></footer>
</main>
<script>
'use strict';
const cases=__DATA__;
const el=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
const percent=(c,k)=>(100*c[k]/c.total).toFixed(2)+'%';
const image=c=>'data:image/png;base64,'+c.png;
el('toggle').hidden=!cases[0].flags;
function overlay(c){
 const rule=chosen('rule'), flags=el('flags').checked&&c.flags, box=el('boxes');
 box.replaceChildren();
 el('map').src=flags?'data:image/png;base64,'+c.flags:image(c);
 el('map').alt=c.name+(flags?' red mesh disagreements':' with '+percent(c,'local')+' local support and '+percent(c,'seed')+' reaching the seed');
 document.querySelector('.key').hidden=!!flags;
 el('labelnote').textContent=flags?'Red marks '+fmt(c.flagged)+' wrong or uncovered sites in the mesh test at matching grid indices. Sheet identity is unverified.':'';
 el('note').textContent='';
 if(rule==='off')return;
 let bands=0,tied=0;
 const side=800/c.n;
 for(const [col,rows] of c[rule].entries()){
  if(rows.length)bands++;
  if(rows.length>1)tied++;
  for(const row of rows){
   const item=document.createElement('i');
   if(rows.length>1)item.className='tie';
   Object.assign(item.style,{left:(col*side)+'%',top:(row*side)+'%',width:side+'%',height:side+'%'});
   box.append(item);
  }
 }
 el('note').textContent=(rule==='traces'?'Fewest sites near a trace. ':'Fewest sites above the raw field threshold. ')+'Pick one 8 × 8 square in each of '+bands+' eligible bands. Solid boxes are unique choices. Dashed boxes show all alternatives in '+tied+' tied bands. Incomplete squares are excluded.';
}
function chosen(id){return el(id).querySelector('[aria-pressed=true]').dataset.choice}
function bind(id,fn){
 const buttons=Array.from(el(id).children);
 buttons.forEach(b=>b.onclick=()=>{
  buttons.forEach(t=>t.setAttribute('aria-pressed',String(t===b)));
  fn();
 });
}
el('flags').onchange=()=>overlay(cases[current]);
bind('rule',()=>overlay(cases[current]));
const mm=c=>(c.n*.04746).toFixed(1)+' mm';
function caption(c){
  const m=c.name.match(/_w(\d+)__(\d+).*__L(\d+)$/);
  return m ? 'w'+m[1]+' · L'+m[3]+' · '+m[2] : c.name;
}
let current=0;
function show(i,jump=false){
 current=(i+cases.length)%cases.length;
 const c=cases[current];
 el('title').textContent=caption(c)+' · '+mm(c);
 el('name').textContent=c.name + (c.name==='0139_w058__07_extend_side_k40_s320__L0' ? ' · Some fiber data are absent here. Treat low support with caution.' : '');
 el('meta').textContent=c.n+' × '+c.n+' grid · '+fmt(c.total)+' sites';
 el('count').textContent=(current+1)+' of '+cases.length;
 for(const k of ['local','seed','missing']){
   el(k).textContent=percent(c,k);
   el(k+'N').textContent=fmt(c[k])+' sites';
 }
 overlay(c);
 el('save').href=image(c);el('save').download=c.name+'.png';
 const gallery=el('gallery');
 for(const [j,b] of Array.from(gallery.children).entries()){
   b.classList.toggle('current',j===current);b.setAttribute('aria-pressed',String(j===current));
 }
 const b=gallery.children[current],y=b.offsetTop-gallery.offsetTop;
 if(y<gallery.scrollTop)gallery.scrollTop=y;
 else if(y+b.offsetHeight>gallery.scrollTop+gallery.clientHeight)gallery.scrollTop=y+b.offsetHeight-gallery.clientHeight;
 if(jump&&innerWidth<=870)el('focus').scrollIntoView({block:'start'});
}
function draw(){
 const key=chosen('sort');
 cases.sort((a,b)=>(key==='name'?0:a[key]/a.total-b[key]/b.total)||a.name.localeCompare(b.name));
 const gallery=el('gallery');gallery.replaceChildren();
 cases.forEach((c,i)=>{
   const b=document.createElement('button');
   b.className='item';b.title=c.name;
   b.innerHTML='<img alt=""><span><b></b><small></small></span><span class="value"></span>';
   b.querySelector('img').src=image(c);b.querySelector('b').textContent=caption(c);
   b.querySelector('small').textContent=mm(c)+' · '+c.n+'²';
   b.querySelector('.value').textContent=percent(c,key==='seed'?'seed':'local');
   b.onclick=()=>show(i,true);gallery.append(b);
 });
 gallery.scrollTop=0;show(0);
}
bind('sort',draw);
el('next').onclick=()=>show(current+1);
el('prev').onclick=()=>show(current-1);
draw();
const example=cases.findIndex(c=>c.name==='0139_w059__04_extend_side_k40_s40__L0');
if(example>=0)show(example);
</script></body></html>
"""


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('maps', type=Path)
    p.add_argument('out', type=Path)
    p.add_argument('--labels', type=Path, help='Optional directory of verified mesh evaluation arrays')
    args = p.parse_args()
    cases = [record(path) for path in sorted(args.maps.glob('*.npz'))]
    if not cases:
        p.error('No maps to display')
    if args.labels:
        add_labels(cases, args.labels)
    data = json.dumps(cases, separators=(',', ':')).replace('<', r'\u003c')
    with args.out.open('x', encoding='utf-8') as f:
        f.write(HTML.replace('__DATA__', data))


if __name__ == '__main__':
    main()
