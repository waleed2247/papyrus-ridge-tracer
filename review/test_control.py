"""Length matching checks on artificial NML trees."""
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from control import control, pairs


class MatchingTests(unittest.TestCase):
    def make(self, entries):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        out = Path(tmp.name)/"review.nml"
        root = ET.Element("things")
        for i, (label, span) in enumerate(entries, 1):
            t = ET.SubElement(root, "thing", id=str(i), name=f"seed id={label} seed={i}")
            nodes = ET.SubElement(t, "nodes")
            for x in (0, span):
                ET.SubElement(nodes, "node", x=str(x), y="0", z="0")
        ET.ElementTree(root).write(out)
        return out

    def test_joint_assignment(self):
        # The nearest match for 100 is 105, but that would leave 115 unmatched.
        path = self.make([(1, 100), (2, 115), (3, 105), (4, 91), (1, 115)])
        rank = [{"seed": 1}, {"seed": 2}]
        self.assertEqual([(i, j) for i, j, _, _ in pairs(path, rank)], [(1, 4), (2, 3)])
        keys = ("both90_at2", "every_at2", "both90_at4", "every_at4")
        scores = {str(i): dict.fromkeys(keys, int(i == 1)) for i in range(1, 6)}
        result = control(path, scores, rank)
        self.assertEqual(result["matched"], 2)
        self.assertEqual(result["both90_at4"]["selected_only"], 1)
        self.assertAlmostEqual(result["max_relative_error"], 0.09)

    def test_distinct_control_ids_and_caliper(self):
        path = self.make([(1, 100), (2, 102), (3, 100), (3, 103), (4, 114)])
        rank = [{"seed": 1}, {"seed": 2}]
        result = pairs(path, rank)
        self.assertEqual(result, [(1, 3, 100., 100.)])
        with self.assertRaises(ValueError):
            pairs(path, rank+rank)

    def test_minimum_span_and_no_control(self):
        path = self.make([(1, 50), (2, 49), (1, 53), (3, 56)])
        self.assertEqual(pairs(path, [{"seed": 1}]), [])


if __name__ == "__main__":
    unittest.main()
