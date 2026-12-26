"""Commit this receipt before opening the label file."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

FILES=['pins.json','ct.json','observed.csv','queue.csv']

def receipt(folder):
    return {k:sha256((folder/k).read_bytes()).hexdigest() for k in FILES}

def verify(folder):
    if receipt(folder)!=json.loads(Path(__file__).with_name('lock.json').read_text()):
        raise ValueError('replay differs from published predictions')

if __name__=='__main__':
    a=argparse.ArgumentParser()
    a.add_argument('folder',type=Path)
    opt=a.parse_args()
    print(json.dumps(receipt(opt.folder),indent=2))
