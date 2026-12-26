"""Post-score diagnostic. Keep the solve fixed, rotate the sampling offset, then use all points."""
import argparse
from pathlib import Path

import numpy as np
import tifffile
from scipy.spatial import cKDTree
from screen332 import index, track_overlay, Evidence, digest, save

HERE = Path(__file__).resolve().parent


def read_patches(groups):
    fit, xyz = [], []
    for name, pred in groups:
        screen = index(HERE / (name+'.csv'))
        ids = index(pred/'predictions.csv')
        if screen.keys()!=ids.keys():
            raise ValueError('Unexpected patch inventory')
        for key,r in screen.items():
            grid = np.stack([tifffile.imread(pred/'patches'/key/(a+'.tif')) for a in 'xyz'],-1)
            if digest(grid.astype('<f4').tobytes())!=ids[key]['sampled_sha256']:
                raise ValueError('Different vertices')
            if grid.shape!=(10,20,3) or not (grid>0).all():
                raise ValueError('Expected complete rectangle')
            fit.append((name,key,r))
            xyz.append(grid[...,::-1].reshape(-1,3))
    return fit,np.stack(xyz)


def sweep(link,band,groups):
    fit,points = read_patches(groups)
    windings = band/'windings'
    (coords,) = windings.glob('band_*.npz')
    with np.load(coords) as b, np.load(windings/'wind.npz') as w:
        zyx = b['zyx']
        wind,sense = w['wind'].astype(np.int32),int(w['sense'])
    numbered = np.flatnonzero(wind>link.NONE)
    axis = link.Axis(band/'axis.json')
    for offset in (0,1,2,'all'):
        pick = numbered if offset=='all' else numbered[offset::3]
        tracks = zyx[pick].astype('f4')
        low,high = int(tracks[:,0].min()),int(tracks[:,0].max())+1
        inside = (points[:,:,0]>=low)&(points[:,:,0]<high)
        owner = np.nonzero(inside)[0]
        p = points[inside]
        angle,_ = axis.polar(p)
        tree = cKDTree(tracks)
        win,share,seen,_ = link.number_patches(p,owner,angle,len(fit),tree,wind[pick],sense)
        new_owner = np.nonzero(inside)[0]
        is_new = np.nonzero(inside)[1] % 20 >= 10
        distances,_ = tree.query(p[is_new],distance_upper_bound=4.0,workers=-1)
        hits = np.bincount(new_owner[is_new][np.isfinite(distances)],minlength=len(fit))
        del tree,tracks
        for j,(group,key,r) in enumerate(fit):
            def region(tag):
                return ((int(r[tag+'_kept']),int(r[tag+'_quads']))
                        if r[tag+'_kept'] else None)
            n = int(seen[j])
            top = round(float(share[j])*n)
            flags = Evidence(200,region('full'),region('growth'),(top,n),bool(int(r['refused']))).evaluate()
            row = dict(group=group,patch=key,offset=offset,outside=int((~inside[j]).sum()),
                       top=top,seen=n,growth_seen=int(hits[j]),**{k:int(flags[k]) for k in ('winding','sparse','original','review')})
            if offset==0 and (any(str(row[k])!=r[k] for k in ('top','seen','growth_seen','winding','sparse','original','review'))
                              or row['outside']!=r['states'].count('X') or int(win[j])!=int(r['leader'])):
                raise ValueError('Phase zero did not reproduce the locked screen')
            yield row
        print(band.name,offset,flush=True)


if __name__=='__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ('source','b45','b55','middle','p45','p55','graph','more','ref45','ref55','out'):
        cli.add_argument(key,type=Path)
    a = cli.parse_args()
    link = track_overlay.upstream(a.source)
    rows = list(sweep(link,a.b45,[('screen45',a.p45),('reference45',a.ref45)]))
    rows.extend(sweep(link,a.b55,[('screen55',a.p55),('reference55',a.ref55),('screen_graph',a.graph),('screen_next',a.more)]))
    rows.extend(sweep(link,a.middle,[('moved45',a.p45),('moved55',a.p55)]))
    save(a.out,rows)
