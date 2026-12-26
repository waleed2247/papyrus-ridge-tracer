"""Build the review without access to any annotations."""
from pathlib import Path
import argparse
import json
from hashlib import sha256

import bench
import cards
import compare
import select_regions

def run(work,cache,count):
    work.mkdir(parents=True)
    file=Path(__file__).with_name('regions.csv')
    if not file.exists():
        select_regions.main(cache,file)
    if sha256(file.read_bytes()).hexdigest()!='d634fc2f636cd555da62fe8615125235571c8de12ed61824859393d1e85d1837':
        raise ValueError('unexpected candidate list')
    pairs={r['site']:[[float(r[a+'_'+k]) for k in 'xyz'] for a in ['left','right']] for r in list(compare.sites())[:count]}
    jobs=work/'pairs.json'
    jobs.write_text(json.dumps(pairs,sort_keys=True))
    bench.generate(jobs,cache,work/'strips','R',10)
    if count==166:
        compare.compare(cache,work/'strips',work/'delta.csv')
    cards.generate(cache,cache,work/'strips',work/'review','pherc332',count)
    print('Open',work/'review'/'review.html')

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('work',type=Path)
    cli.add_argument('cache',type=Path)
    cli.add_argument('--count',type=int,choices=[3,166],default=3)
    run(**vars(cli.parse_args()))
