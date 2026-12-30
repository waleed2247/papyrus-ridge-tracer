from acquire import extra
from surface import rows,field,cf,argparse,Path
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('cache',type=Path)
    ap.add_argument('work',type=Path)
    a=ap.parse_args()
    turns=sorted(set(r['turn_id'] for r in extra(a.cache))-set(r['turn_id'] for r in rows(a.cache)))
    with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda t:field(a.cache,a.work,t),turns))
