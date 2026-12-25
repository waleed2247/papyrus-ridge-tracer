"""Sensitivity analysis only. Compare frozen queue outcomes with decimated references."""
import argparse
import csv
from dataclasses import replace
from pathlib import Path
import resource
import numpy as np

from audit_paths import (INDEX, HASHES, PRIORITY, PROFILES, verify, load_fiber_target,
                         load_ct, parse_nml, sample, candidates, classify, group)
from audit_inputs import clipped_edges
from evaluate import reference


def reduce_edges(fiber, phase):
    n = len(fiber.coords)
    graph = [[] for _ in range(n)]
    for a,b in fiber.edges:
        graph[a].append(b)
        graph[b].append(a)
    if any(len(g)==0 for g in graph):
        raise ValueError('isolated annotation node')
    used, chords = 0, []
    for start, parents in enumerate(graph):
        if len(parents)==2:
            continue
        for first in parents:
            walk = [start, first]
            while len(graph[walk[-1]]) == 2:
                a,b = graph[walk[-1]]
                walk.append(b if a == walk[-2] else a)
                if len(walk)>n:
                    raise ValueError('Unexpected cyclic reference')
            if walk[0] >= walk[-1]:
                continue
            used += len(walk)-1
            keep = [walk[0]] + walk[1+phase:-1:2] + [walk[-1]]
            chords.extend(zip(keep[:-1],keep[1:]))
    if used != len(fiber.edges):
        raise ValueError('annotation edge coverage')
    indices, inv = np.unique(np.asarray(chords).ravel(),return_inverse=True)
    return replace(fiber,coords=fiber.coords[indices],edges=inv.reshape(-1,2))


def assess(name, gt_root, ct_root, nml_root):
    cube = gt_root / 'data' / ('fibers_'+name)
    for f, sha in INDEX[name]['inputs'].items():
        verify(cube/f, sha)
    path = nml_root / (name+'.nml')
    verify(path,HASHES[name])
    gt,mask,meta = load_fiber_target(cube)
    ct = load_ct(ct_root,name)
    seeds = parse_nml(path,origin_zyx=tuple(meta['origin_zyx']))
    ranked = PROFILES[name]['methods']['ct']['order']
    samples = []
    for k in ranked:
        seed = seeds.fibers[k-1]
        if seed.id != k:
            raise ValueError('seed ordering')
        refined = candidates(seed.coords,mask.view('u1'),ct)['combined']
        samples.append(sample(refined,seed.edges))
    row = dict(cube=name,cohort=group(name),n=len(samples))
    for tag,phase in [('base',None),('odd',0),('even',1)]:
        ref = gt if phase is None else replace(gt,fibers=[reduce_edges(f,phase) for f in gt.fibers])
        edges = np.concatenate([f.coords[f.edges] for f in ref.fibers])
        a,b=edges[:,0],edges[:,1]
        lengths = np.linalg.norm(b-a,axis=1)
        inside,_,_ = clipped_edges(a,b,0,mask.shape[0]-1)
        row[tag+'_median_edge'] = round(np.median(lengths[inside>0]),5)
        tree = reference(ref,mask.shape)
        decisions = [classify(tree,s) for s in samples]
        for n,field in ((10,'ten'),(50,'fifty')):
            for r in (2,4):
                hit = sum(q[f'why{r}']=='pass' for q in decisions[:n])
                row[f'{tag}_{n}_r{r}'] = hit
                if phase is None and hit!=PRIORITY[name][field][f'both90_at{r}']['count']:
                    raise ValueError('baseline replay')
        del tree
    return row


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gt',type=Path)
    parser.add_argument('ct',type=Path)
    parser.add_argument('nml',type=Path)
    parser.add_argument('out',type=Path)
    args=parser.parse_args()
    with args.out.open('x',newline='') as stream:
        for i,name in enumerate(sorted(INDEX)):
            row=assess(name,args.gt,args.ct,args.nml)
            if i==0:
                writer = csv.DictWriter(stream,fieldnames=list(row),lineterminator='\n')
                writer.writeheader()
            writer.writerow(row)
            stream.flush()
            print(name,resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,flush=True)


if __name__=='__main__':
    main()
