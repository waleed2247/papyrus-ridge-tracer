"""Small synthetic XY crops, without real CT or external data."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import hashlib
import json
import unittest

import numpy as np

from .local_ct import local_site, write_crops, _visible


class TestLocalCT(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name).resolve()
        pixels = np.indices((397,397))[0].astype('u1')
        self.path = write_crops(self.base/'cuts',[515,500],'Synthetic test',{515:pixels})
        self.m = json.loads(self.path.read_text())
        i,j = np.indices((31,31),dtype='f4')
        a = np.stack([500+j,500+i*0,500+i],axis=-1)
        h = hashlib.sha256(a.astype('<f4').tobytes()).hexdigest()
        metrics={k:dict(native_sha256=h) for k in ['bend','ridge']}
        r = dict(turn=71,scan='20260102150214',pitch_um=2.399,stride=3,automatic_write=False,
                 triangulation='top_right_to_bottom_left',mode='review_only',window_sha256=h,
                 center_rc=[100,100],decision='HOLD',reasons=[],metrics=metrics)
        self.view=SimpleNamespace(report=r,original=a,previews=dict(ridge=a.copy(),bend=a.copy()))

    def test_cuts(self):
        site=local_site(self.view,self.path)
        self.assertEqual(site['start'],0)
        f=site['frames'][0]
        self.assertEqual(f['f'],[515,500,515])
        self.assertEqual(set(f['paths']),{'original','ridge','bend'})
        self.assertEqual(len(f['paths']['original']),30)
        self.view.report['reasons']=['tear_or_intentional_cut']
        self.assertRaises(ValueError,local_site,self.view,self.path)
        self.view.previews.clear()
        self.assertEqual(set(local_site(self.view,self.path)['frames'][0]['paths']),{'original'})

    def test_metadata(self):
        for change in [dict(level=False),dict(level=1),dict(axes='XYZ'),dict(voxel_um=2.4),
                       dict(scan='other'),dict(source=' '),dict(center_xy=[815,500]),
                       dict(planes=[]),dict(planes=self.m['planes']*2),dict(native_unannotated=False)]:
            self.path.write_text(json.dumps({**self.m,**change}))
            self.assertRaises(ValueError,local_site,self.view,self.path)
        for change in [dict(file='../515.png'),dict(sha256='0'*64),dict(z=514,file='514.png')]:
            self.path.write_text(json.dumps({**self.m,'planes':[{**self.m['planes'][0],**change}]}))
            self.assertRaises(ValueError,local_site,self.view,self.path)

    def test_bad_files(self):
        p=self.path.parent/'515.png'
        p.unlink()
        self.assertRaises(ValueError,local_site,self.view,self.path)
        for data in (b'bad',b'x'*524289):
            p.write_bytes(data)
            self.assertRaises(ValueError,local_site,self.view,self.path)
        self.path.write_bytes(b'x'*16385)
        self.assertRaises(ValueError,local_site,self.view,self.path)
        for a in (np.ones((397,397),'u1'),np.ones((398,397),'u1'),np.ones((397,397),'u2')):
            self.assertRaises(ValueError,write_crops,self.base/'bad',[515,500],'Test',{515:a})

    def test_changed_geometry(self):
        self.view.previews['ridge'][0,0,0]+=1
        self.assertRaises(ValueError,local_site,self.view,self.path)
        self.view.previews['ridge']=self.view.original.copy()
        self.view.report['triangulation']='other'
        self.assertRaises(ValueError,local_site,self.view,self.path)

    def test_clip(self):
        self.assertTrue(_visible([[-300,0,300,0]]))
        self.assertFalse(_visible([[-300,199,300,199],[100,300,300,100]]))
