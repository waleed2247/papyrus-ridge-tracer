"""Verify local input blobs or download missing ones from the pinned public release."""
from surface import checked,rows,MANIFEST,Path,cf,csv,argparse
import tempfile,subprocess
def extra(cache):
    with checked(cache,'by_lot_search.csv').open() as f:
        return [dict(row=i,turn_id=int(r['turn'][1:]),**r) for i,r in enumerate(csv.DictReader(f),1)]
def fetch(root,rel):
    if (root/rel).exists():return checked(root,rel)
    url='https://raw.githubusercontent.com/'+MANIFEST['source']+'/'+MANIFEST['pin']+'/'+rel
    with tempfile.TemporaryDirectory(dir=root) as d:
        p=Path(d)/rel;p.parent.mkdir(parents=True,exist_ok=True)
        subprocess.run(['curl','-q','-fsSL','--proto','=https','--retry','3','--max-time','80',
                        '--max-filesize',str(MANIFEST['blobs'][rel]['size']),url,'-o',str(p)],check=True)
        checked(Path(d),rel)
        final=root/rel;final.parent.mkdir(parents=True,exist_ok=True)
        final.hardlink_to(p)
def main():
    ap=argparse.ArgumentParser();ap.add_argument('cache',type=Path);root=ap.parse_args().cache
    root.mkdir(exist_ok=True,parents=True)
    for f in ['by_lot.csv','by_lot_search.csv']:fetch(root,f)
    turns=sorted({r['turn_id']+i for r in rows(root)+extra(root) for i in [-1,0,1]})
    names=[f'turns/PHerc0139_t{t:03}/'+f for t in turns for f in ['x.tif','y.tif','z.tif','meta.json','mark.tif']]
    with cf.ThreadPoolExecutor(6) as pool:list(pool.map(lambda s:fetch(root,s),names))
    print(len(names)+2,'files verified',flush=True)
if __name__=='__main__':main()
