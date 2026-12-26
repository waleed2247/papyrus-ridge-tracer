"""Cache and path handling checks. No network or benchmark checkout needed."""
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import try_run


class Cache(unittest.TestCase):
    def test_fail_on_conflicting_input(self):
        with TemporaryDirectory() as f:
            d=Path(f)
            for out,cache in [(d/'output',d/'output'/'store'),(d/'output',d/'run'/'cache'),
                              (d/'cache'/'bad',d/'cache'),(d/'run'/'out',d/'cache')]:
                with self.assertRaises(ValueError):
                    try_run.execute(d/'run',out,cache,True)

    def test_cache_and_missing(self):
        with TemporaryDirectory() as f:
            root=Path(f)
            here=root/'production/local'
            here.mkdir(parents=True)
            cache=root/'cache'
            cache.mkdir()
            (cache/'2_.zarray').write_bytes(b'header')
            (cache/'2_0_0_0').write_bytes(b'test')
            sha=lambda b:hashlib.sha256(b).hexdigest()
            (root/'chunks.json').write_text('{"2_.zarray":"'+sha(b'header')+'"}')
            (here/'new-ct.json').write_text('{}')
            with patch.object(try_run,'HERE',here), patch.object(try_run.edge,'bounds',return_value=(0,0)), \
                    patch.object(try_run.edge,'cover',return_value=[(0,0,0)]), \
                    patch.object(try_run,'read_chunk',return_value=b'too short'),patch.object(try_run.time,'sleep'):
                pins,other=try_run.stage(cache,None,False)
                self.assertEqual(other,['2_0_0_0'])
                self.assertEqual(pins[other[0]],sha(b'test'))
                (cache/'2_0_0_0').unlink()
                with self.assertRaises(FileNotFoundError):
                    try_run.stage(cache,None,False)
                with self.assertRaises(OSError):
                    try_run.stage(cache,None,True)
                self.assertFalse((cache/'2_0_0_0').exists())
