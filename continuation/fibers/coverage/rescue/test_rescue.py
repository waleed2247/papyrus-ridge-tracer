"""Boundary conditions and synthetic controls for the post hoc screening audit."""
from dataclasses import replace
import unittest

from rescue import Inputs, decisions, scores


class ReferralTests(unittest.TestCase):
    def setUp(self):
        self.x = Inputs(40, True, 'flag', 'pass', .98, 270, 90)

    def test_one_third_is_inclusive(self):
        self.assertFalse(decisions(self.x)['drop_supported'])
        for changes in (dict(seed=89), dict(local=0, seed=0)):
            self.assertTrue(decisions(replace(self.x, **changes))['drop_supported'])

    def test_locks(self):
        for changes in (dict(cutter='refused'), dict(complete=False),
                        dict(winding='flag'), dict(cutter='pass', winding='flag', agree=0.)):
            d = decisions(replace(self.x, **changes))
            for k in ('drop_all_eligible', 'drop_short_eligible', 'drop_supported',
                      'drop_supported_cutter_only'):
                self.assertTrue(d[k], (k, changes))

    def test_winding_only_disagreement(self):
        x = replace(self.x, cutter='pass', winding='flag', agree=.8)
        d = decisions(x)
        self.assertFalse(d['drop_supported'])
        self.assertTrue(d['drop_supported_cutter_only'])
        self.assertFalse(d['winding_downgrade'])
        self.assertTrue(d['winding_or_weak'])
        self.assertTrue(decisions(replace(x, agree=0.))['winding_downgrade'])

    def test_length_and_fibers_are_different_rules(self):
        d = decisions(replace(self.x, size=80))
        self.assertTrue(d['drop_short_eligible'])
        self.assertFalse(d['drop_supported'])
        d = decisions(replace(self.x, seed=1))
        self.assertFalse(d['drop_short_eligible'])
        self.assertTrue(d['drop_supported'])

    def test_two_passes(self):
        d = decisions(replace(self.x, cutter='pass', seed=0))
        self.assertFalse(d['drop_supported'])
        self.assertTrue(d['winding_or_weak'])

    def test_bad_inputs(self):
        for changes in (dict(seed=271), dict(cutter='unknown'), dict(agree=float('nan'))):
            with self.assertRaises(ValueError):
                replace(self.x, **changes)
        with self.assertRaises(ValueError):
            scores([True], [])

    def test_counts(self):
        got = scores([True, False, False, True], [True, True, False, False])
        self.assertEqual(got, dict(n=4, failures=2, referred=2, retained_failures=1,
                                   false_alarms=1, missed_failures=1))


if __name__ == '__main__':
    unittest.main()
