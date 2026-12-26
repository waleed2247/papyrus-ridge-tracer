"""Synthetic coordinates only. Exercise the importer's frame and distance checks."""
from pathlib import Path
import tempfile
import unittest
import numpy as np
import tifffile
from field import check_surface

class Adapter(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)
        y,x=np.mgrid[-4:5,-4:5]
        for name,a in zip('zyx',(0*x+120,y+110,x+100)):
            tifffile.imwrite(self.folder/(name+'.tif'),a.astype('f'))
        self.pts=(np.array([[120,110,100],[120,110,104],[142,110,104]])-.5)/2
        self.record={'goes_with':'AndreasHad04','um_from_the_sheet':'AndreasHad04 1; Abd Elilah 53'}

    def test_input(self):
        check_surface(self.folder,self.pts,self.record)
        for change in [dict(goes_with='none'),dict(goes_with='Abd Elilah'),
                       dict(um_from_the_sheet='AndreasHad04 1; Abd Elilah 46')]:
            with self.assertRaises(ValueError):
                check_surface(self.folder,self.pts,self.record|change)

    def test_frame(self):
        for pts in [self.pts[:,::-1],self.pts*2,self.pts+10]:
            with self.assertRaises(ValueError):
                check_surface(self.folder,pts,self.record)

if __name__=='__main__':
    unittest.main()
