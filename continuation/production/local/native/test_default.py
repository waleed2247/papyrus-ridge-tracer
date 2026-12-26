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

    def test_protected_aliases_with_box(self):
        with TemporaryDirectory() as d:
            base=Path(d)
            source=base/'source'
            source.mkdir()
            q,k=flat()
            for i,c in enumerate('xyz'):
                tifffile.imwrite(source/(c+'.tif'),q[...,i])
            (source/'meta.json').write_text(json.dumps(dict(format='tifxyz',scale=[.05,.05])))
            gen=np.where(k,1,2).astype('u2')
            gen[6,16]=1
            mask=np.ones_like(gen)
            mask[6,17]=0
            tifffile.imwrite(source/'Generation.TIFF',gen)
            tifffile.imwrite(source/'Mask.tiff',mask)
            def correction(rect,m,*args):
                fit=rect.copy()
                fit[:,m:,2]+=1
                return fit,0.,{}
            with patch('ordinary.correct',side_effect=correction):
                simple.run(source,base/'out','332','left',[3,4,10,10],base/'cache')
            out=grow_io.read(base/'out/candidate')
            self.assertTrue(np.array_equal(out.xyz[6,16:18],q[6,16:18]))
            self.assertGreater(out.xyz[6,18,2],q[6,18,2])
            for name in ('Generation.TIFF','Mask.tiff'):
                self.assertEqual((source/name).read_bytes(),(base/'out/candidate'/name).read_bytes())

    def test_seed_alias_and_duplicate_roles(self):
        from ordinary import selection
        q,k=flat()
        gen=np.where(k,1,2)
        s=SimpleNamespace(valid=np.ones_like(k),channels={'Generations.TIF':gen})
        self.assertTrue(np.array_equal(selection(s,None),k))
        s.channels['generation.tiff']=gen
        with self.assertRaisesRegex(ValueError,'ambiguous'):
            selection(s,[3,4,10,10])

    def test_duplicate_mask(self):
        with TemporaryDirectory() as d:
            source=Path(d)/'source'
            source.mkdir()
            q,k=flat()
            for i,c in enumerate('xyz'):
                tifffile.imwrite(source/(c+'.tif'),q[...,i])
            (source/'meta.json').write_text(json.dumps(dict(format='tifxyz',scale=[.05,.05])))
            for name in ('mask.tif','Mask.tiff'):
                tifffile.imwrite(source/name,k.astype('u1'))
            with self.assertRaisesRegex(ValueError,'ambiguous'):
                simple.run(source,Path(d)/'out','332','left',[3,4,10,10],Path(d)/'cache')

    def test_confirmation_required(self):
        import check_native, runpy
        from shutil import copyfile, copytree
        with TemporaryDirectory() as d:
            root=Path(d)
            script=root/'check_native.py'
            copyfile(check_native.__file__,script)
            for name in ('default53','experimental53'):
                copytree(check_native.ROOT/name,root/name)
            copyfile(check_native.ROOT/'geometry53.csv',root/'geometry53.csv')
            with patch('builtins.print'), self.assertRaisesRegex(FileNotFoundError,'confirmation88'):
                runpy.run_path(str(script),run_name='__main__')
