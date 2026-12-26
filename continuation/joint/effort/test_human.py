"""Check reader import, refusal accounting, and missing-answer behavior."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from human import COLUMNS, parse, report, export
from compare import inventory


class Responses(unittest.TestCase):
    def test_parse(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'sample.csv'
            header=','.join(COLUMNS)+'\n'
            def run(txt):
                p.write_text(header+txt)
                return parse([p],{'a','b'})
            self.assertEqual(run('a,marked,1,2,3,2.4\nb,ambiguous,,,,0.0'),
                             {'a':(2.4,(1,2,3)),'b':(0,None)})
            for txt in ('','a,marked,1,2,3,-1','a,ambiguous,1,,,2','c,ambiguous,,,,2',
                        'a,marked,1,,3,2','a,marked,nan,1,2,3','a,ambiguous,,,,inf',
                        'a,ambiguous,,,,2,','a,ambiguous,,,','a,maybe,,,,1'):
                with self.assertRaises(ValueError):
                    run(txt)
            run('a,ambiguous,,,,0.3')
            with self.assertRaises(ValueError):
                parse([p,p],{'a'})

    def test_all_ambiguous(self):
        results={r['patch']:dict(elapsed_seconds=2.,status='ambiguous',
                 nearest='wide',margin='wide') for r in inventory(43)}
        rows=report(results)
        self.assertEqual(len(rows),264)
        for r in rows:
            self.assertEqual(r['abstain'],r['requests'])
            self.assertEqual(r['seconds'],2*r['requests'])
            self.assertEqual((r['area'],r['failed'],r['switches']),(115.898902963,15,0))
        del results['fresh_001']
        with self.assertRaises(ValueError):
            report(results)
        with self.assertRaises(ValueError):
            export(None,None,[{'patch':'fresh_001'}],None,results,21)


if __name__=='__main__':
    unittest.main()
