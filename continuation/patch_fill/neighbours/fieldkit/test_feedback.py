import csv
from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from .build import field, masked, read_page, save
from .feedback import load, validate, convert, nearest


class TestFeedback(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        ct=dict(sha256='0'*64,kind='xy',f=[900,700,500],u=[1,0,0],v=[0,1,0],
                paths=dict(original=[[0,0,0,4]],ridge=[[2,-3,2,5]],bend=[[-1,2,-1,2]]),
                image='placeholder',valid=1.0)
        self.data=field(dict(site=1,turn=71,center_rc=[32,90],frames=[ct],start=0))
        self.answer=dict(site=1,decision='ridge',issue='join',minutes=1.25,note='private text',
                         seen=['0/ct','0/original','0/ridge'],
                         pins=[dict(frame=0,pixel=[200,198],xyz=[902,700,500])])
        self.review=dict(schema=2,kit=self.data['kit'],scan='20260102150214',
                         assistance='ai',answers=[self.answer])

    def test_conversion_roundtrip(self):
        save(self.base/'demo.html',self.data)
        actual=read_page(self.base/'demo.html')
        self.assertEqual(self.data,actual)
        out=self.base/'result'
        convert(self.review,actual,out)
        rec=json.loads((out/'review-points.json').read_text())
        self.assertEqual(rec['collections']['1']['points']['1']['p'],[902,700,500])
        with (out/'marks.csv').open() as f:
            a=next(csv.DictReader(f))
        self.assertEqual((a['original_um'],a['ridge_um'],a['sampled_um']),('4.798','0.0',''))
        self.assertFalse(any('private text' in p.read_text() for p in out.iterdir()))
        self.assertRaises(FileExistsError,convert,self.review,actual,out)
        self.assertAlmostEqual(nearest([[1,2,1,2]],4,6),11.995)
        self.assertIsNone(nearest([],1,1))

    def test_ct_only(self):
        hidden=masked(self.data)
        self.assertNotIn('paths',hidden['cases'][0]['frames'][0])
        self.assertNotIn('turn',hidden['cases'][0])
        self.assertNotIn('center_rc',hidden['cases'][0])
        self.assertNotEqual(hidden['kit'],self.data['kit'])
        self.review['kit']=hidden['kit']
        self.assertRaises(ValueError,validate,self.review,hidden)
        self.answer.update(seen=['0/ct'],decision='marked')
        validate(self.review,hidden)
        self.assertRaises(ValueError,validate,self.review,self.data)
        convert(self.review,self.data,self.base/'traced',trace=True)
        self.answer['pins']=[]
        self.assertRaises(ValueError,validate,self.review,hidden)

    def test_invalid_pin(self):
        for field,bad in [('frame',False),('frame',1),('pixel',[0,-1]),('pixel',[200,397]),
                          ('pixel',[200.0,198]),('xyz',[902,700,501]),('xyz',[902,700,float('nan')])]:
            r=deepcopy(self.review)
            r['answers'][0]['pins'][0][field]=bad
            self.assertRaises(ValueError,validate,r,self.data)
        self.answer['pins']*=2
        self.assertRaises(ValueError,validate,self.review,self.data)

    def test_coverage_and_consistency(self):
        for key,val in [('decision','bend'),('decision','auto'),('note','x'*1201),('minutes',True),
                        ('minutes',-1),('seen',[]),('site',2),('seen',['0/ridge','8/bend'])]:
            raw=deepcopy(self.review)
            raw['answers'][0][key]=val
            self.assertRaises(ValueError,validate,raw,self.data)
        for key,val in [('schema',1),('kit','wrong'),('scan','other'),('answers',[]),
                        ('answers',[self.answer]*2),('override',True),('assistance',None)]:
            self.assertRaises(ValueError,validate,{**self.review,key:val},self.data)

    def test_unanswered(self):
        self.answer.update(pins=[],decision='',seen=[],minutes=None)
        out=self.base/'draft'
        convert(self.review,self.data,out)
        self.assertEqual(load(out/'summary.json')['answered'],0)
        self.assertFalse((out/'review-points.json').exists())

    def test_data_integrity(self):
        file=self.base/'test.html'
        save(file,self.data)
        file.write_text(file.read_text().replace('placeholder','other'))
        self.assertRaises(ValueError,read_page,file)
        raw=self.base/'bad.json'
        raw.write_text('{"answers":[],"answers":[]}')
        self.assertRaises(ValueError,load,raw)
