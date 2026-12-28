"""Presentation only. No new flags or adjusted coordinates."""
from pathlib import Path
import numpy as np,json
from boundary import inspector_case
from triage import flag,available

def case(info,tile,raw):
    v=flag(raw)
    item=inspector_case(info,tile,raw)
    item['decision']=v['decision'];item['reasons']=v['reasons']
    tr,_=available(raw,0)
    for i,pt in enumerate(item['vertices']):
        pt.update(state=v['states'][i],support=v['support'][i],partial=v['partial'][i],
            drop=v['drop'][i],alert=v['alert'][i])
        pt['profile']=[float(x) if np.isfinite(x) else None for x in tr[i]]
        if pt['alert'] and pt['state']!='DARK':pt['state']='DIP'
    return item

def render2(path,cases):
    template=Path(__file__).with_name('inspector2.html').read_text(encoding='utf-8')
    assert template.count('__INSPECTOR_JSON__')==1
    payload=json.dumps(dict(cases=cases),ensure_ascii=True,allow_nan=False,separators=(',',':'))
    Path(path).write_text(template.replace('__INSPECTOR_JSON__',payload.replace('<','\\u003c')),encoding='utf-8')
