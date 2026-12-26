"""Test native I/O on generated rasters. No external patches needed."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import numpy as np
import tifffile

from grow_io import read, write, orient, restore


class NativeIO(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root=Path(tmp.name)
        self.src=root/'grow'
        self.dst=root/'new.tifxyz'
        self.src.mkdir()
        self.meta=dict(format='tifxyz',type='seg',scale=[.05,.04],volume='example',
                       level=1,voxelsize=8.2,grid_offset=[2,4],uuid='source-id',area=5)
        self.save_meta()
        i,j=np.indices((13,17))
        self.xyz=np.stack((100+20*j,200+25*i,10+i+j),axis=-1).astype('<f4')
        self.xyz[0,:,:]=-1
        self.xyz[5:7,4:8]=-1
        for k,key in enumerate('xyz'):
            self.put(key,self.xyz[...,k])
        self.put('generations',j.astype('u2'))
        self.put('mask',((self.xyz[...,0]>=0)*255).astype('u1'))

    def put(self,key,x,**kwargs):
        tifffile.imwrite(self.src/(key+'.tif'),x,metadata=None,**kwargs)

    def save_meta(self):
        (self.src/'meta.json').write_text(json.dumps(self.meta))

    def test_sparse_copy_and_region(self):
        m=read(self.src,volume='example',level=1,pitch_um=8.2)
        self.assertEqual(m.step_vox,(20.,25.))
        self.assertEqual(m.valid.sum(),13*17-17-8)
        self.assertFalse(m.xyz.flags.writeable)
        proposed=m.xyz.copy()
        proposed[4,9,2]+=1
        allowed=np.zeros_like(m.valid)
        with self.assertRaises(ValueError):
            write(m,proposed,self.dst,allowed=allowed)
        allowed[4,9]=True
        result=write(m,proposed,self.dst,allowed=allowed)
        self.assertTrue(np.array_equal(result.xyz,proposed))
        self.assertTrue(np.array_equal(result.valid,m.valid))
        self.assertEqual(m.files,read(self.src).files)
        self.assertEqual(result.meta['bbox'][0],proposed[m.valid].min(0).tolist())
        self.assertEqual(result.meta['grid_offset'],[2,4])
        self.assertNotIn('area',result.meta)
        self.assertNotIn('uuid',result.meta)
        self.assertEqual(set(result.channels),{'mask.tif','generations.tif'})
        for k in m.channels:
            self.assertEqual(m.files[k],result.files[k])

    def test_rotations_keep_xyz_and_holes(self):
        x=self.xyz
        for side,left in [('left',x[:,0]),('top',x[0,::-1]),
                          ('right',x[::-1,-1]),('bottom',x[-1,:])]:
            y=orient(x,side)
            self.assertTrue(np.array_equal(y[:,0],left))
            self.assertTrue(np.array_equal(restore(y,side),x))
            self.assertTrue(np.array_equal(y[...,1],orient(x[...,1],side)))
        with self.assertRaises(ValueError):
            orient(x,'guess')

    def test_wrong_frame(self):
        for kw in (dict(volume='different'), dict(pitch_um=.05), dict(level=0)):
            with self.assertRaises(ValueError):
                read(self.src,**kw)
        original=self.meta.copy()
        for kw in (dict(units='mm'),dict(scale=[1,0]),dict(scale=[1,np.nan]),
                   dict(voxelsize=[8,8,12]),dict(grid_offset=[1,.5]),dict(format='obj')):
            self.meta={**original,**kw}
            self.save_meta()
            with self.assertRaises(ValueError):
                read(self.src)

    def test_bad_inputs(self):
        for value in (np.nan,np.inf,-1.,-4.):
            x=self.xyz[...,0].copy()
            x[2,3]=value
            self.put('x',x)
            with self.assertRaises(ValueError):
                read(self.src)
        self.put('x',self.xyz[...,0].astype(float))
        with self.assertRaises(ValueError):
            read(self.src)
        self.put('x',self.xyz[...,0],extratags=[(274,'H',1,3,False)])
        with self.assertRaises(ValueError):
            read(self.src)

    def test_reject_damage(self):
        m=read(self.src)
        q=m.xyz.copy()
        for index,value in [((4,3),-1),((5,4),2)]:
            x=q.copy()
            x[index]=value
            with self.assertRaises(ValueError):
                write(m,x,self.dst)
        with self.assertRaises(FileExistsError):
            write(m,q,self.src)
        with self.assertRaises(ValueError):
            write(m,q,self.src/'nested')
        self.put('mask',np.zeros_like(m.valid,dtype='u1'))
        with self.assertRaises(ValueError):
            write(m,q,self.dst)
        self.assertFalse(self.dst.exists())

    def test_stale_channel_guard(self):
        self.put('normal_x',self.xyz[...,1])
        m=read(self.src)
        q=m.xyz.copy()
        q[1,1,0]+=1
        with self.assertRaises(ValueError):
            write(m,q,self.dst)
        self.put('mask',np.zeros((4,6),dtype='u1'))
        with self.assertRaises(ValueError):
            read(self.src)

    def test_io_failure(self):
        m=read(self.src)
        with patch('tifffile.imwrite',side_effect=OSError('simulated full disk')):
            with self.assertRaises(OSError):
                write(m,m.xyz,self.dst)
        self.assertFalse(self.dst.exists())
        self.assertEqual(read(self.src).files,m.files)


if __name__=='__main__':
    unittest.main()
