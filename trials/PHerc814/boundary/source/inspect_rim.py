"""Papyrus Ridge add-on. Read-only preflight on an 11×11 window of PHerc. 814."""
from pathlib import Path
import argparse,sys,json
import numpy as np
import grow_io
from sections import planes,encoded,attach
from presentation import case as triage_case, render2
from boundary import classify,inspector_case,masked,SCAN,PITCH,RIM
from sampler import positions,gather,sample,download,digest
from intensity import u8_range
D=Path(__file__).resolve().parent

def render(path,cases):
    template=(D/'inspector.html').read_text(encoding='utf-8')
    assert template.count('__INSPECTOR_JSON__')==1
    payload=json.dumps(dict(cases=cases),ensure_ascii=True,allow_nan=False,separators=(',',':'))
    path.write_text(template.replace('__INSPECTOR_JSON__',payload.replace('<','\\u003c')),encoding='utf-8')

def read_tile(mesh,center,scan):
    if scan!=SCAN[0]:raise ValueError('Use the PHerc. 814 native 9.362 µm mesh')
    if {f.name for f in mesh.iterdir()}!={'meta.json','x.tif','y.tif','z.tif'}:
        raise ValueError('Expected plain TIFXYZ with no sidecars. Keep original data intact.')
    s=grow_io.read(mesh,volume=scan,level=0,pitch_um=PITCH[0])
    r,c=center
    if r<5 or c<5 or r+5>=s.xyz.shape[0] or c+5>=s.xyz.shape[1]:
        raise ValueError('Window exceeds original grid')
    return masked(s.xyz[r-5:r+6,c-5:c+6]),s.files

def check(mesh,center,scan,out,replay=None):
    if out.exists() or out.resolve().is_relative_to(mesh.resolve()):
        raise ValueError('Choose a new output directory outside the source')
    tile,identity=read_tile(mesh,center,scan)
    xyz=positions(tile,0)
    if not replay:views=planes(tile)
    code=gather(xyz if replay else np.vstack((xyz.reshape(-1,3),views.reshape(-1,3))),0)
    info=dict(id='Local',segment=mesh.name,row=center[0],col=center[1])
    if replay:
        root=D/'followup' if replay.startswith('U') else D
        for line in (root/'NATIVE.sha256').read_text().splitlines():
            h,f=line.split('  ',1)
            if digest((root/f).read_bytes())!=h:raise ValueError('Archive checksum failure')
        sites=json.loads((root/'draw/sites.json').read_text())
        info=next((s for s in sites if s['id']==replay),None)
        if info is None:raise ValueError('No such archived tile')
        if center!=(info['row'],info['col']) or digest(tile.astype('<f8').tobytes())!=info['xyz_sha256']:
            raise ValueError('Rim does not match the archived tile')
        with np.load(root/'native'/(replay+'.npz')) as f:
            if not np.array_equal(code,np.cumsum(f['d'])):raise ValueError('Changed CT addresses')
            vals=f['v']
        blocks=json.loads((root/'native'/(replay+'.json')).read_text())
    else:vals,blocks=download(0,code)
    raw=u8_range(sample(xyz,code,vals))
    report=triage_case(info,tile,raw)
    if not replay:attach(report,encoded(u8_range(sample(views,code,vals))))
    elif (root/'sections'/(replay+'.npz')).is_file():
        with np.load(root/'sections'/(replay+'.npz')) as f:
            if not np.array_equal(encoded(raw[:,18,0]),f['ct'][:,18,24]):raise ValueError('Invalid CT section')
            attach(report,f['ct'])
    if read_tile(mesh,center,scan)[1]!=identity:raise ValueError('Source changed, rerun')
    out.mkdir(parents=True)
    result=dict(report=report,source_files=identity,blocks=blocks,mode='read_only')
    (out/'boundary.json').write_text(json.dumps(result,indent=1,allow_nan=False)+'\n')
    render2(out/'inspect.html',[report])
    return report

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('mesh',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--center',nargs=2,metavar=('ROW','COL'),type=int,required=True)
    ap.add_argument('--scan',choices=[SCAN[0]],required=True)
    how=ap.add_mutually_exclusive_group(required=True)
    how.add_argument('--online',action='store_true',help='Fetch public CT blocks for this mesh region')
    how.add_argument('--archive',help='Require exact match to an offline study rim, e.g. U01')
    a=ap.parse_args()
    try:report=check(a.mesh,tuple(a.center),a.scan,a.out,a.archive)
    except Exception as e:
        print('STOP. No usable result.',str(e),file=sys.stderr);return 2
    print(report['decision'],*report['reasons'],sep='\n')
    print(a.out/'inspect.html')
    return 3 if report['decision']=='HOLD' else 0
if __name__=='__main__':sys.exit(main())
