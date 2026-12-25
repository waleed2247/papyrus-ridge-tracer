import unittest
from pathlib import Path
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fiber_warning import warning


class TestFiberWarning(unittest.TestCase):
    def test_boundary_and_orientation(self):
        ct = np.full((33, 11), 100, dtype='u1')
        ref = ct.copy()
        ref[25:, 3:6] -= 6
        ref[25:, 7:11] += 6
        expected = dict(start_row=25, end_row=32, column=3)
        self.assertEqual(warning(ct, ref, 'z'), expected)
        self.assertEqual(warning(ct.T, ref.T, 'x'), expected)
        self.assertIsNone(warning(ct[:-1], ref[:-1], 'z'))

    def test_same_columns_required(self):
        ct = np.zeros((32, 4))
        ref = ct.copy()
        ref[24:28, :3] = 6.
        ref[28:, 1:] = -6.
        self.assertIsNone(warning(ct, ref, 'z'))
        ref[24:28, 3] = 5.999
        self.assertIsNone(warning(ct, ref, 'z'))
        ref[24:28, 3] = 6.
        self.assertEqual(warning(ct, ref, 'z')['column'], 1)

    def test_malformed(self):
        ct = np.zeros((32, 4))
        for ref, axis in [(ct, 'y'), (ct[:-1], 'z'), (ct+1, 'z'), (ct+np.nan, 'z')]:
            with self.assertRaises(ValueError):
                warning(ct, ref, axis)


if __name__ == '__main__':
    unittest.main()
