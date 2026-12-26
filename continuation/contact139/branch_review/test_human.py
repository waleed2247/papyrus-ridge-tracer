"""Only generated responses. These tests cannot measure productivity."""
from copy import deepcopy
import unittest
from human import assignment,evaluate,NAMES

def mock(block,reader):
    tag,tasks=assignment(block,reader)
    return (tag,dict(id=tag,version=1,started=10,ended=20010,
        rows=[dict(id=t['id'],arm=t['arm'],choice='AB'[int(t['swap'])],
                   ms=1000,hidden_ms=0,slices=0,toggles=0) for t in tasks]))

class Human(unittest.TestCase):
    def setUp(self):
        self.pairs={i:[mock(i,r) for r in (1,2)] for i in range(1,6)}
        self.truth={f'{i:03}':NAMES[0] for i in range(1,101)}

    def test_counterbalance(self):
        seen=set()
        for i in self.pairs:
            a,b=[assignment(i,r)[1] for r in (1,2)]
            self.assertEqual(sum(t['arm']=='cue' for t in a),10)
            for t,s in zip(a,b):
                self.assertNotIn(t['key'],seen)
                seen.add(t['key'])
                self.assertEqual(t['key'],s['key'])
                self.assertEqual(t['flip'],s['flip'])
                self.assertEqual(t['swap'],s['swap'])
                self.assertNotEqual(t['arm'],s['arm'])
        self.assertEqual(seen,set(self.truth))
        out=evaluate(self.pairs,self.truth)
        self.assertEqual(out['pooled']['plain']['correct'],100)
        self.assertEqual(out['pooled']['cue']['correct'],100)
        self.assertFalse(out['full_goal'])

    def test_abstain(self):
        p={1:self.pairs[1]}
        r=p[1][0][1]['rows'][0]
        r['choice']='?'
        out=evaluate(p,self.truth)
        self.assertIsNone(out['full_goal'])
        self.assertEqual(out['pooled'][r['arm']]['unsure'],1)
        self.assertEqual(out['pooled'][r['arm']]['seconds'],20)

    def test_incomplete(self):
        with self.assertRaises(ValueError):
            evaluate({1:self.pairs[1][:1]},self.truth)
        for k,x in [('ms',0),('ms',1001),('arm','both'),('choice','C'),('id','bad'),('hidden_ms',1200)]:
            p=deepcopy(self.pairs)
            p[1][0][1]['rows'][0][k]=x
            with self.assertRaises(ValueError):
                evaluate(p,self.truth)
        self.pairs[1][1]=('PR139-B1R1-v1',self.pairs[1][1][1])
        with self.assertRaises(ValueError):
            evaluate(self.pairs,self.truth)

if __name__=='__main__':
    unittest.main()
