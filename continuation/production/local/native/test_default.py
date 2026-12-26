import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import tifffile
import json
import simple
from test_ordinary import flat
import grow_io


class Default(unittest.TestCase):
    def test_no_ct(self):
        with TemporaryDirectory() as d:
            base=Path(d)
            source=base/'source'
            source.mkdir()
            q,k=flat()
            for i,c in enumerate('xyz'):
                tifffile.imwrite(source/(c+'.tif'),q[...,i])
            tifffile.imwrite(source/'generations.tif',np.where(k,1,2).astype('u2'))
            (source/'meta.json').write_text(json.dumps(dict(format='tifxyz',scale=[.05,.05])))
            def correction(rect,m,*args):
                fit=rect.copy()
                fit[:,m:,2]+=1
                return fit,0.,{}
            with patch('ordinary.correct',side_effect=correction),patch('forecast.stage',side_effect=AssertionError):
                report=simple.run(source,base/'out','332','left',None,base/'cache')
                self.assertTrue(report['changed']>0)
                self.assertEqual(report['ct'],{})
                self.assertEqual(report['smooth_sha256'],report['candidate_sha256'])
                out=grow_io.read(base/'out/candidate')
                self.assertTrue(np.array_equal(out.xyz[k],q[k]))
                self.assertTrue(np.array_equal(grow_io.read(source).xyz,q))
