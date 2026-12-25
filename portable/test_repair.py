"""Run from the portable directory with python -m unittest test_repair."""
import unittest

import numpy as np

from repair import repair


class RepairTests(unittest.TestCase):
    def setUp(self):
        self.mask = np.zeros((72, 36, 30), bool)

    def checked(self):
        labels, added = repair(self.mask)
        self.assertEqual(labels.dtype, np.int32)
        self.assertEqual(added.dtype, bool)
        self.assertFalse((added & self.mask).any())
        np.testing.assert_array_equal(labels > 0, added | self.mask)
        return labels, added

    def test_no_evidence(self):
        labels, added = self.checked()
        self.assertFalse(added.any())
        self.assertFalse(labels.any())

    def test_break(self):
        self.mask[:30, 8:13, 8:13] = True
        self.mask[44:, 8:13, 8:13] = True
        labels, added = self.checked()
        self.assertTrue(added[30:44, 10, 10].all())
        self.assertTrue((labels[:, 10, 10] == labels[0, 10, 10]).all())

    def test_misaligned(self):
        self.mask[:30, 8:13, 8:13] = True
        self.mask[44:, 21:26, 19:24] = True
        labels, added = self.checked()
        self.assertFalse(added.any())
        self.assertNotEqual(labels[12, 10, 10], labels[60, 23, 21])

    def test_long_gap(self):
        self.mask[:12, 8:13, 8:13] = True
        self.mask[60:, 8:13, 8:13] = True
        labels, added = self.checked()
        self.assertFalse(added.any())
        self.assertNotEqual(labels[5, 10, 10], labels[65, 10, 10])

    def test_thin_contact(self):
        self.mask[:30, 8:13, 8:13] = True
        self.mask[:30, 20:25, 8:13] = True
        self.mask[15, 13:20, 9] = True
        labels, added = self.checked()
        self.assertFalse(added.any())
        self.assertNotEqual(labels[15, 10, 10], labels[15, 22, 10])

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            repair(self.mask.astype(np.int32))
        with self.assertRaises(ValueError):
            repair(self.mask[0])
        with self.assertRaises(ValueError):
            repair(np.zeros((513, 5, 5), bool))


if __name__ == '__main__':
    unittest.main()
