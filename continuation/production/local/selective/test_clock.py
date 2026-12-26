"""Synthetic scheduler and accounting tests only. No operator results."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import review_clock as clock


class Clock(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        trial, self.study, self.blind = root/'trial', root/'study', root/'blind'
        for s in clock.SURFACES:
            for arm in clock.ARMS:
                src = trial/s/arm
                src.mkdir(parents=True)
                (src/'meta.json').write_text('{}')
                for name in ('x.tif','y.tif','z.tif'):
                    (src/name).write_bytes(b'II*\0'+(s+arm+name).encode())
        clock.write(trial/'areas.csv','surface total_mm2',
                    [dict(surface=s,total_mm2=10) for s in clock.SURFACES])
        clock.prepare(trial, self.study)

    def complete(self):
        with patch('builtins.input', side_effect=['','done','','uncertain','','done']*3), \
             patch('builtins.print'), patch('review_clock.time.perf_counter_ns',
                                            side_effect=range(0,18000000000,1000000000)):
            for reader in clock.READERS:
                clock.run(self.study/reader)
        clock.handoff(self.study,self.blind)
        self.file = self.blind/'areas.csv'
        self.file.write_text(self.file.read_text().replace(',,\n',',verified,2\n'))

    def test_balanced_and_charged(self):
        self.complete()
        rows = clock.collect(self.study)
        for arm in clock.ARMS:
            tasks = [t for t in rows if t['arm']==arm]
            self.assertEqual({r['period'] for r in tasks},set('123'))
            self.assertEqual({r['reader'] for r in tasks},set(clock.READERS))
            self.assertEqual({r['surface'] for r in tasks},set(clock.SURFACES))
        for r in clock.report(self.study,self.blind):
            self.assertEqual((r['uncertain'],r['seconds'],r['connected_mm2'],r['mm2_per_hour']),
                             (1,3,4,4800))
        self.file.write_text(self.file.read_text().replace('verified,2','unresolved,0'))
        self.assertTrue(all(t['mm2_per_hour']==0 for t in clock.report(self.study,self.blind)))

    def test_incomplete_and_invalid(self):
        with self.assertRaises(FileNotFoundError):
            clock.handoff(self.study,self.blind)
        self.complete()
        text = self.file.read_text()
        for val in ('verified,nan','unresolved,1','verified,-1','verified,11','no,2',','):
            self.file.write_text(text.replace('verified,2',val,1))
            with self.assertRaises(ValueError):
                clock.report(self.study,self.blind)
        self.file.write_text(text)
        with self.assertRaises(FileExistsError):
            clock.run(self.study/'R1')
        path = next((self.study/'R1'/'final').glob('*.csv'))
        row = path.read_text()
        path.write_text(row.replace(',1000000000,',',0,'))
        with self.assertRaises(ValueError):
            clock.report(self.study,self.blind)
        path.write_text(row)
        with next(self.blind.glob('*/x.tif')).open('ab') as f:
            f.write(b'changed')
        with self.assertRaises(ValueError):
            clock.report(self.study,self.blind)

    def test_wrong_arms(self):
        p = self.study/'key.csv'
        p.write_text(p.read_text().replace('growpatch','blend'))
        with self.assertRaises(ValueError):
            clock.collect(self.study)
