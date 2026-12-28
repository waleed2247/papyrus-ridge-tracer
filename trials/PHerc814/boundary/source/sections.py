"""Post-scoring illustration only. No value feeds into the detector or comparator."""
from pathlib import Path
import base64,json
import numpy as np
from boundary import RIM,frame
from sampler import gather,download,sample,digest,fetch
from intensity import u8_range
D=Path(__file__).resolve().parent
def planes(t):
    a,b,n=frame(t,0)
    x=np.arange(-24,25);y=np.arange(-18,19)
    return t[RIM][:,None,None,:]+b[:,None,None,:]*x[None,None,:,None]+n[:,None,None,:]*y[None,:,None,None]
def encoded(scores):
    # Zero exclusively indicates unavailable pixels, shown with diagonal hatching.
    valid=np.isfinite(scores)
    data=np.where(valid,np.clip(np.rint(scores),1,255),0).astype('u1')
    return data
def attach(case,ct):
    if ct.shape!=(72,37,49):raise ValueError('Expected 72 raw plane views')
    for j,v in enumerate(case['vertices']):
        v['section']=base64.b64encode(ct[j].tobytes()).decode('ascii')
def observed(t):
    p=planes(t);codes=gather(p,0)
    vals,blocks=download(0,codes)
    return encoded(u8_range(sample(p,codes,vals))),blocks

def render_dataset(folder):
    root=Path(folder);out=root/'sections';out.mkdir(exist_ok=True)
    cases=json.loads((root/'draw/sites.json').read_text())
    # Temporary shared cache for repeated source blocks, no reuse of held-out scan.
    import sampler
    cache=D.parent/'sectioncache'
    cache.mkdir(exist_ok=True)
    seen={r.split()[0] for r in (D/'exposure/prior.tsv').read_text().splitlines()}
    for f in (D/'native').glob('*.json'):seen.update('0/'+k for k in json.loads(f.read_text()))
    def use(n,key):
        if n!=0 or '0/'+key in seen:raise ValueError('unexpected source')
        f=cache/key.replace('/','_')
        if f.exists():return f.read_bytes()
        blob=fetch(n,key)
        if blob is not None:f.write_bytes(blob)
        return blob
    sampler.fetch=use
    manifest={}
    for entry in cases:
        key=entry['id']
        t=np.load(root/'draw'/(key+'.npy'))
        ct,blocks=observed(t)
        for name,h in blocks.items():
            if manifest.setdefault(name,h)!=h:raise ValueError('changed source')
        original=json.loads((root/'native'/(key+'.json')).read_text())
        if not all(blocks[k]==v for k,v in original.items() if k in blocks):raise ValueError('scan changed')
        with np.load(root/'arrays'/(key+'.npz')) as f:
            assert np.array_equal(encoded(f['native'][:,18,0]),ct[:,18,24])
        np.savez_compressed(out/(key+'.npz'),ct=ct)
        print(key,len(blocks),round((ct>0).mean(),4),flush=True)
    (out/'blocks.json').write_text(json.dumps(manifest,indent=1))
if __name__=='__main__':render_dataset(D/'followup')
