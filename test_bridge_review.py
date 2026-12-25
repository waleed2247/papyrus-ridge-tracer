"""No downloads, GPU, CT volumes or external annotations needed."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

import bridge_review as review


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.p = Path(self.temp.name)
        self.labels = np.zeros((35, 35, 35), dtype=np.int32)
        a, b, c = np.array([[17, 17, 10], [17, 17, 24], [17, 28, 17]])
        for i, point in enumerate([a, b, c], 1):
            self.labels[tuple(point)] = i
        self.ct = np.indices(self.labels.shape)[2].astype('u1')
        self.options = {j: np.rint(np.linspace(v, w, 30)).astype(int)
                        for j, (v, w) in enumerate([(a, b), (b, c), (a, c)], 5)}
        np.savez(self.p / "source.npz", packed=np.packbits(self.labels > 0), shape=self.labels.shape)
        self.frame = dict(origin=[1100, 1000, 100], spacing=7.91, name="A</script>B")
        self.record = review.signature(self.p / "source.npz", self.labels, self.options, self.frame, 3)
        self.response = dict(batch=review.key(self.record), decisions=[
            dict(id=i, choice=c) for i, c in zip(self.options, ["accept", "unsure", "skip"])])

    def test_no_accepted_links(self):
        out, added = review.apply_links(self.labels, self.options, set())
        np.testing.assert_array_equal(out, self.labels)
        self.assertFalse(added.any())
        self.assertFalse(np.shares_memory(out, self.labels))

    def test_isolated_choice(self):
        chosen = review.decode(self.record, self.response)
        self.assertEqual(chosen, {5})
        out, added = review.apply_links(self.labels, self.options, chosen)
        self.assertTrue(added[17, 17, 17])
        self.assertFalse(added[17, 17, 10])
        self.assertFalse(added[17, 25, 17])
        self.assertEqual(out[17, 17, 10], out[17, 17, 24])
        self.assertNotEqual(out[17, 17, 10], out[17, 28, 17])
        np.testing.assert_array_equal(out > 0, (self.labels > 0) | added)

    def test_fail_closed(self):
        for bad in (dict(batch="x"), dict(decisions=self.response["decisions"][:-1]),
                    dict(decisions=self.response["decisions"][::-1])):
            with self.assertRaises(ValueError):
                review.decode(self.record, dict(self.response, **bad))
        self.response["decisions"][0]["choice"] = "yes"
        with self.assertRaises(ValueError):
            review.decode(self.record, self.response)
        with self.assertRaises(ValueError):
            review.apply_links(self.labels, self.options, {60})

    def test_transitive_rejection(self):
        for row, choice in zip(self.response["decisions"], ("accept", "accept", "reject")):
            row["choice"] = choice
        (self.p / "review.json").write_text(json.dumps(self.record))
        dest = self.p / "response.json"
        dest.write_text(json.dumps(self.response))
        with patch.object(review, "propose", return_value=(self.labels, self.options)):
            with self.assertRaisesRegex(ValueError, "indirectly"):
                review.rebuild(self.p, dest, self.p)
        self.assertFalse((self.p / "labels.npy").exists())

    def test_render(self):
        with patch.object(review, "propose", return_value=(self.labels, self.options)):
            review.render(self.p, self.ct, self.frame, 2)
        html = (self.p / "index.html").read_text()
        self.assertNotIn(self.frame["name"], html)
        data = json.loads(html.split("const data=")[1].splitlines()[0])
        self.assertEqual(len(data["views"]), 2)
        self.assertEqual(data["record"]["frame"]["name"], self.frame["name"])
        gray, state = [np.frombuffer(review.base64.b64decode(data["views"][0][key]), 'u1')
                       .reshape(2, 13, 37, 65) for key in ["gray", "state"]]
        self.assertLess(gray[0, 6, 18, 25], gray[0, 6, 18, 39])
        for view in state:
            self.assertEqual(view[6, 18, [25, 32, 39]].tolist(), [1, 4, 2])
            self.assertEqual(view[6, 18, 0], 5)

    def test_frame(self):
        for ct in [self.ct[:-1], self.ct.T, self.ct * float("nan")]:
            with self.assertRaises(ValueError):
                review.render(self.p, ct, self.frame, 3)


if __name__ == "__main__":
    unittest.main()
