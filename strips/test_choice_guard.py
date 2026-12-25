"""Small deterministic checks for the pilot and the agreement rule."""
import unittest

import numpy as np

from choose import band_error
from choice_guard import BASE, MODES, choose_guarded, pilot_residuals


class GuardTest(unittest.TestCase):
    def test_decision(self):
        # Candidate 1 ties the baseline on just one block. Candidate 2
        # improves each block but is not the pilot winner. Return to base.
        e = {m:np.full(224,2.,dtype="f4") for m in MODES[::-1]}
        self.assertEqual(choose_guarded(e)[:2],(BASE,BASE))
        e[MODES[1]][:168] = 1.
        e[MODES[2]][:] = 1.5
        winner, choice, gain = choose_guarded(e)
        self.assertEqual((winner,choice),(MODES[1],BASE))
        np.testing.assert_array_equal(gain,[1.,1.,1.,0.])
        e[MODES[1]][168:] = 1.
        self.assertEqual(choose_guarded(e)[:2],(MODES[1],MODES[1]))
        e[MODES[1]][0] = np.nan
        with self.assertRaises(ValueError):
            choose_guarded(e)
        del e[MODES[1]]
        with self.assertRaises(ValueError):
            choose_guarded(e)

    def test_pilot(self):
        rng = np.random.default_rng(12)
        f = rng.uniform(-1,1,(23,224,512)).astype("f4")
        band = rng.uniform(60,80,(24,224)).astype("f4")
        r = pilot_residuals(f,band)
        self.assertEqual(float(r.mean(dtype=float)),band_error(f,band))
        band[1:-1] = 100
        np.testing.assert_array_equal(r,pilot_residuals(f,band))


if __name__ == "__main__":
    unittest.main()
