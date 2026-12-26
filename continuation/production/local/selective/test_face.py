import unittest
import numpy as np
from face_review import split,confirmed


class Face(unittest.TestCase):
    def test_sheet_and_face_can_disagree(self):
        labels=np.ones((16,320),dtype='u1')
        labels[:,10:20]=2
        labels[:,20:30]=3
        sheet,face=split(labels)
        a=np.ones((15,319))
        self.assertEqual(confirmed(sheet,a),15*319)
        self.assertEqual(confirmed(face,a),15*9)
        labels[:,5]=4
        sheet,face=split(labels)
        self.assertEqual(confirmed(sheet,a),15*4)
        self.assertEqual(confirmed(face,a),15*4)

    def test_unknown_or_invalid(self):
        for x in (0,2,3,4):
            sheet,face=split(np.full((16,320),x,dtype='u1'))
            self.assertFalse(face.any())
            self.assertEqual(sheet.all(),x in (2,3))
        for x in (np.full((16,320),5),np.zeros((16,320)),np.ones((320,16),dtype='u1')):
            with self.assertRaises(ValueError):
                split(x)
