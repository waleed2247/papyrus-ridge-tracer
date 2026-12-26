import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from strip import candidate,save,xyz,review
from sections import frame
from branch import NAMES

class Strip(unittest.TestCase):
    def setUp(self):
        self.pts=np.array([[500,500,500],[500,710,500],[500,710,522]])
        self.ct=np.zeros((25,301,161),'f')+50
        x=np.arange(24,297,2)
        self.fit=dict(strong=True,vote=NAMES[0],trace=np.c_[x,80+(x-24)*(-11/210)].tolist())

    def test_grid(self):
        grid,status=candidate(self.ct,self.pts,self.fit,NAMES[0])
        self.assertEqual(status,'candidate')
        self.assertEqual(grid.shape[0],9)
        np.testing.assert_allclose(grid[4,0],xyz(self.pts)[0],atol=.001)
        self.assertLess(np.linalg.norm(grid[4,-1]-xyz(self.pts)[1]),3)
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'result.tifxyz'
            save(path,grid)
            self.assertEqual(json.loads((path/'meta.json').read_text())['scale'],[.25,.25])
            with self.assertRaises(FileExistsError):
                save(path,grid)

    def test_refuse(self):
        for choice in (None,NAMES[1]):
            self.assertIsNone(candidate(self.ct,self.pts,self.fit,choice)[0])
        self.assertIsNone(candidate(self.ct,self.pts,dict(self.fit,strong=False),NAMES[0])[0])
        self.ct[:,80:90,:]=0
        self.assertIsNone(candidate(self.ct,self.pts,self.fit,NAMES[0])[0])

    def test_site(self):
        line='001,20260102150214,A,'
        header='place,volume,review,seed_x,seed_y,seed_z,voluta_x,voluta_y,voluta_z,spiral_x,spiral_y,spiral_z,x,y,z'
        row=line+','.join(map(str,xyz(self.pts)[[0,1,2,1]].ravel()))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'review.csv'
            p.write_text(header+'\n'+row+'\n')
            self.assertEqual(review(p,{'001':self.pts})['001'],NAMES[0])
            for bad in [row+'\n'+row,row.replace(',A,',',B,'),row.replace(',A,',',Uncertain,')]:
                p.write_text(header+'\n'+bad+'\n')
                with self.assertRaises(ValueError):
                    review(p,{'001':self.pts})
if __name__=='__main__':
    unittest.main()
