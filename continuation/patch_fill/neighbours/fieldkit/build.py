"""Produce a portable, offline CT comparison or a separate CT-only exercise."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCAN = "20260102150214"


def canon(data):
    return json.dumps(data, sort_keys=True, ensure_ascii=True, allow_nan=False, separators=(',',':'))


def pack(cases, study, source, initial=0, trace=False):
    data = dict(cases=cases, study=study, source=source, scan=SCAN, initial=initial, trace=trace)
    return dict(data,kit=sha256(canon(data).encode()).hexdigest())


def page(data):
    payload = canon(data).replace('<',r'\u003c').replace('>',r'\u003e').replace('&',r'\u0026')
    return ((HERE/'desk.html').read_text(encoding='utf8')
            .replace('@@SCRIPT@@',(HERE/'desk.js').read_text(encoding='utf8'))
            .replace('@@PAYLOAD@@',payload))


def examples(archive, diagnostics):
    from .sections import build
    sites=build(archive,diagnostics)
    for s in sites:
        s.update(turn=70 if s['site']==1 else 71,start=5 if s['site']==4 else 0)
        s['notice']=('Historical comparison · Tear reported here. Live review blocks redraws on declared cuts.'
                     if s['site']==3 else
                     'Known example · Inspect the CT first. Reveal the contours to compare. All overlays are for review only.')
    return pack(sites,'Six previously reviewed sites. These examples are for compatibility testing. '
                'They cannot establish independent accuracy. Sampled peak means the largest move in the earlier 11 × 11 Ridge proposal.',
                '50 archived CT sections from the published PHerc. 139 scan. Vertical planes are resampled. Some border pixels have no data.',3)


def field(site):
    site['notice']='Review only · Check both joins in the full scan. No mesh will be changed.'
    if not any('ridge' in f['paths'] for f in site['frames']):
        site['notice']='Original only · No redraw is available. Keep the original surface unchanged.'
    return pack([site],'User-nominated native CT. Confirm the scan, orientation and crop before drawing.',
                'User-supplied native, unannotated XY crops. Provenance is declared by the provider.')


def masked(data):
    """Copy only the CT pixels and the coordinates needed to map a manual mark."""
    if data['trace']:
        raise ValueError('Already CT only')
    cases=[]
    for i,s in enumerate(data['cases'],1):
        frames=[dict({k:deepcopy(f[k]) for k in ['f','u','v','image','kind','sha256','valid']},
                     point='Section', caption=f'View {j}') for j,f in enumerate(s['frames'],1)]
        cases.append(dict(site=i,frames=frames,start=0,
                          notice='Place marks along the sheet you would follow. Use “Unclear” if the intended sheet cannot be identified.'))
    return pack(cases,'CT-only task. All contours are withheld. Use the agreed target and inspect neighbouring slices. '
                'The exporter records the marked pixels and their XYZ. A mark is a reference for review, never an edit.',
                'No model contours or decisions are included. Complete the trace before viewing any comparison. Pair '+data['kit'],trace=True)


def save(path, data):
    with Path(path).open('x',encoding='utf-8',newline='\n') as out:
        out.write(page(data))


def read_page(path):
    text=Path(path).read_text(encoding='utf8')
    data=json.loads(text.split('<script id="bundle" type="application/json">',1)[1].split('</script>',1)[0])
    expected=data.pop('kit')
    if sha256(canon(data).encode()).hexdigest()!=expected or data['scan']!=SCAN:
        raise ValueError('Wrong frame or altered study')
    return dict(data,kit=expected)
