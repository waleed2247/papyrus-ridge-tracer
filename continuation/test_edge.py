"""Check the information boundary, CT cache and returned-surface interface."""
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
import unittest
from unittest.mock import patch

import numpy as np

import edge
from exchange import validate
from fetch_edges import BASE, ZERO, EMPTY, read_chunk


class ExtensionChecks(unittest.TestCase):
    def setUp(self):
        self.k=np.zeros((40,80),bool)
        self.k[:,:40]=True
        self.s=~self.k
        y,x=np.indices(self.k.shape)
        self.p=np.stack((10+5*x,10+5*y,x*0+35),axis=-1).astype('f4')

    def test_hidden_coordinates(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)
            def load():
                np.savez(p/'arrays.npz',P=self.p,K=self.k,S=self.s)
                return edge.approved(p)[0]
            band=load()
            self.p[self.s]=np.nan
            np.testing.assert_array_equal(band,load())
            self.p[1,1]=np.nan
            with self.assertRaises(ValueError):
                load()

    def test_returned_surface(self):
        q=self.p.copy()
        q[self.s]=-1
        validate(q,self.k,self.p,self.k,self.s)
        q[1,2,2]+=1
        with self.assertRaises(ValueError):
            validate(q,self.k,self.p,self.k,self.s)
        with self.assertRaises(ValueError):
            validate(self.p,np.ones_like(self.k),self.p,self.k,np.zeros_like(self.s))

    def test_fill(self):
        name='1_11_2_3'
        url=BASE+name.replace('_','/')
        def absence(key):
            xml=f'<Error><Code>NoSuchKey</Code><Key>{key}</Key></Error>'
            return HTTPError(url,404,'Missing',{},BytesIO(xml.encode()))
        key=url.split('/',3)[3]
        with patch('fetch_edges.urlopen',side_effect=absence(key)):
            self.assertEqual(read_chunk(name,ZERO),EMPTY)
        with patch('fetch_edges.urlopen',side_effect=absence(key)):
            with self.assertRaises(HTTPError):
                read_chunk(name,'a'*64)
        with patch('fetch_edges.urlopen',side_effect=absence('other')):
            with self.assertRaises(ValueError):
                read_chunk(name,ZERO)


if __name__=='__main__':
    unittest.main()
