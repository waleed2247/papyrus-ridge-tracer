"""Synthetic placement controls. No reference or saved benchmark fits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import json

import numpy as np
import tifffile

from score_native import register, pair, summarize


def write(folder,points,step,offset=(0,0)):
    folder.mkdir(exist_ok=True)
    for j,axis in enumerate('xyz'):
        tifffile.imwrite(folder/(axis+'.tif'),points[:,:,j].astype('<f4'),metadata=None)
    (folder/'meta.json').write_text(json.dumps(dict(format='tifxyz',scale=[1/step]*2,grid_offset=offset)))


class Registration(unittest.TestCase):
    def setUp(self):
        from surfnet.infer import grow
        import torch
        torch.set_num_threads(1)
        self.tmp=TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        row,col=np.indices((144,144))
        known=(row>=52)&(row<92)&(col>=12)&(col<52)
        p=np.stack([col*5+500,row*5+400,np.full_like(row,13)],-1)
        write(self.root/'sheet',np.where(known[...,None],p,-1),5)
        self.expected=p[52:92,12:92].astype(float)
        self.raw=np.full((39,41,3),-1.)
        self.raw[1:37,2:38]=p[::4,::4]
        write(self.root/'growpatch',self.raw,20,(1,2))
        write(self.root/'seed',np.where(known[::4,::4,None],p[::4,::4],-1),20)

    def check(self,new,changed,offset=(1,2)):
        write(self.root/'candidate',new,20,offset)
        (self.root/'audit.json').write_text(json.dumps(dict(changed=changed)))
        return register(self.root,self.root,self.expected,1.)

    def test_refusal_and_edit(self):
        edit,log=self.check(self.raw,0)
        np.testing.assert_array_equal(edit,self.expected)
        self.assertEqual(log['raw_bridged'],0)
        q=self.raw.copy()
        q[18,19,2]+=1
        edit,log=self.check(q,1)
        np.testing.assert_array_equal(edit[:,:40],self.expected[:,:40])
        self.assertEqual(log['local_covered'],1600)
        self.assertEqual(log['registered_changed'],49)

    def test_reject(self):
        with self.assertRaises(ValueError):
            self.check(self.raw,0,(1,3))
        with self.assertRaises(ValueError):
            self.check(self.raw,1)
        q=self.raw.copy()
        q[18,10,2]+=1
        with self.assertRaises(ValueError):
            self.check(q,1)
        q=self.raw.copy()
        q[18,19,:]=-1
        with self.assertRaises(ValueError):
            self.check(q,1)


class Aggregation(unittest.TestCase):
    def test_transitions(self):
        rows=[]
        for i in range(5):
            header=dict(case=str(i),native_changed=1,registered_changed=12,bridged=0)
            control=dict(score=82.5,bad=161,uncovered=10,distant=151,failed=1,connected_mm2=2.)
            edited=dict(score=83.,bad=159,uncovered=10,distant=149,failed=0,connected_mm2=2.5)
            a=np.zeros(1600,dtype=int)
            a[:159]=1
            b=np.zeros_like(a)
            b[1:162]=1
            rows.append(pair(header,'growpatch',control,edited,b,a))
        s=summarize('atlas4500','growpatch',rows)
        self.assertEqual(s['fixed'],15)
        self.assertEqual(s['damaged'],5)
        self.assertEqual(s['rescued'],5)
        self.assertEqual(s['area_wins'],5)


if __name__=='__main__':
    unittest.main()
