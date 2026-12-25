"""Run with python -m unittest test_guarded inside portable/."""

import unittest

import numpy as np

from guarded import decision, guarded
from repair import repair


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.ids = np.zeros((40, 3, 3), np.int32)
        self.ids[1, 1, 1] = 4
        self.ids[25:27, 1, 1] = 9
        self.line = np.array([[i, 1, 1] for i in range(1, 26)])

    def test_boundary(self):
        self.assertEqual(decision(self.ids, self.line), 'accept')
        longer = np.vstack([self.line, [26, 1, 1]])
        self.assertEqual(decision(self.ids, longer), 'too_long')
        self.assertEqual(decision(self.ids, longer[::-1]), 'too_long')

    def test_id_checks(self):
        self.ids[14, 1, 1] = 6
        self.assertEqual(decision(self.ids, self.line), 'third_id')
        self.ids[25, 1, 1] = 4
        self.assertEqual(decision(self.ids, self.line), 'same_id')
        self.ids[25, 1, 1] = 0
        with self.assertRaises(ValueError):
            decision(self.ids, self.line)

    def test_short_break(self):
        mask = np.zeros((80, 36, 30), bool)
        mask[:30, 8:13, 8:13] = True
        mask[44:, 8:13, 8:13] = True
        labels, added, reasons = guarded(mask)
        self.assertEqual(reasons, ['accept'])
        self.assertTrue(added[30:44, 10, 10].all())
        self.assertEqual(labels.dtype, np.int32)
        self.assertEqual(added.dtype, bool)
        self.assertFalse((mask & added).any())
        np.testing.assert_array_equal(labels > 0, mask | added)
        expected_labels, expected_added = repair(mask)
        np.testing.assert_array_equal(labels, expected_labels)
        np.testing.assert_array_equal(added, expected_added)

    def test_decline_long_break(self):
        mask = np.zeros((90, 36, 30), bool)
        mask[:30, 8:13, 8:13] = True
        mask[60:, 8:13, 8:13] = True
        labels, added, reasons = guarded(mask)
        self.assertEqual(reasons, ['too_long'])
        self.assertFalse(added.any())
        self.assertNotEqual(labels[20, 10, 10], labels[70, 10, 10])
        self.assertTrue(repair(mask)[1].any())

    def test_no_points(self):
        mask = np.zeros((64, 32, 32), bool)
        labels, added, reasons = guarded(mask)
        self.assertFalse(added.any())
        self.assertFalse(labels.any())
        self.assertEqual(reasons, [])
        for invalid in (mask[0], mask.astype(np.uint8), np.zeros((513, 2, 2), bool)):
            with self.assertRaises(ValueError):
                guarded(invalid)


if __name__ == '__main__':
    unittest.main()
