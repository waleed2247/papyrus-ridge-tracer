"""Choose whole Ridge paths or contiguous 50+ voxel windows using the v2.2 model."""

import argparse
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

from center_inputs import HASHES, INDEX, ROOT, verify, load_ct, parse_nml
from profile_rank import sections, describe
from recenter import candidates
from to_nml import packed_mask


MODEL = json.loads((ROOT/'review/profiles.json').read_text())['ct']
MIN_SPAN = 50
STRIDE = 16


@dataclass(frozen=True)
class Choice:
    seed: int
    label: int
    start: int
    stop: int
    whole: bool
    span: float
    score: float


def windows(p):
    """Return unique half-open ranges. Always include every eligible full path."""
    if len(p) < 3:
        return []
    full = (0, len(p))
    out = set()
    if np.linalg.norm(p[-1]-p[0]) >= MIN_SPAN:
        out.add(full)
    arc = np.r_[0., np.linalg.norm(np.diff(p,axis=0),axis=1).cumsum()]
    if arc[-1] < MIN_SPAN:
        return []
    starts = np.unique(np.searchsorted(arc, np.arange(0., arc[-1]-MIN_SPAN+1e-9, STRIDE)))
    for i in starts:
        eligible = np.flatnonzero(np.linalg.norm(p[i+2:]-p[i],axis=1) >= MIN_SPAN)
        if len(eligible):
            out.add((int(i),int(i+3+eligible[0])))
    tail = np.flatnonzero(np.linalg.norm(p[:-2]-p[-1],axis=1) >= MIN_SPAN)
    if len(tail):
        out.add((int(tail[-1]),len(p)))
    return sorted(out)


def load(name, gt_root, ct_root, nml_root):
    """Read only the mask, metadata, registered CT and exact full Ridge export."""
    cube = gt_root/'data'/('fibers_'+name)
    for f in ('meta.json','mask.npz'):
        verify(cube/f, INDEX[name]['inputs'][f])
    meta = json.loads((cube/'meta.json').read_text())
    nml = nml_root/(name+'.nml')
    verify(nml, HASHES[name])
    seeds = parse_nml(nml,origin_zyx=tuple(meta['origin_zyx']))
    mask = packed_mask(cube/'mask.npz',tuple(meta['shape'])).view(np.uint8)
    ct = load_ct(ct_root,name)
    return seeds,mask,ct


def scan(seeds,mask,ct):
    window = np.percentile(ct[::4,::4,::4],[5,95])
    if mask.shape != ct.shape or window[0] >= window[1]:
        raise ValueError('Invalid CT shape or contrast')
    mean,scale,w = [np.asarray(MODEL[k]) for k in ('mean','scale','weights')]
    choices = []
    for k, f in enumerate(seeds.fibers,1):
        if k != f.id:
            raise ValueError('Expected sequential full NML IDs')
        label = int(re.search(r' id=([1-9]\d*) seed=',f.name)[1])
        full = f.coords.astype(int)
        if (not np.array_equal(full,f.coords) or (full<0).any() or (full>=mask.shape).any()
                or not mask[tuple(full.T)].all()):
            raise ValueError('Expected all nodes inside mask')
        for start,stop in windows(full):
            p = full[start:stop]
            span = float(np.linalg.norm(p[-1]-p[0]))
            if span < MIN_SPAN:
                raise ValueError('Invalid window')
            grid,g = sections(p)
            x = np.r_[g,describe(mask,grid,[0.,1.]),describe(ct,grid,window)]
            score = float((x-mean)/scale @ w + MODEL['intercept'])
            if not np.isfinite(score):
                raise ValueError('Non-finite window score')
            choices.append(Choice(k,label,start,stop,len(p)==len(full),span,score))
    return choices


def rank(options, count):
    if count <= 0:
        raise ValueError('Expected a positive count')
    chosen, used = [], set()
    for q in sorted(options,key=lambda r:(-r.score,not r.whole,r.seed,r.start,r.stop)):
        if q.label in used:
            continue
        chosen.append(q)
        used.add(q.label)
        if len(chosen)==count:
            break
    return chosen


def propose(q,seeds,mask,ct):
    p = seeds.fibers[q.seed-1].coords[q.start:q.stop]
    z = candidates(p,mask,ct)['combined']
    reset = np.linalg.norm(z[-1]-z[0]) < MIN_SPAN
    if reset:
        z[[0,-1]] = p[[0,-1]]
    if (not np.array_equal(p,np.rint(z)) or np.linalg.norm(z[-1]-z[0])<MIN_SPAN
            or np.linalg.norm(p[-1]-p[0])<MIN_SPAN):
        raise ValueError('Invalid proposed path')
    return z,bool(reset)


def export(name,gt,ct_dir,nml_dir,out,count):
    seeds,mask,ct = load(name,gt,ct_dir,nml_dir)
    options = scan(seeds,mask,ct)
    selected = rank(options,count)
    if not selected or out.exists():
        raise ValueError('Require eligible windows and a fresh output directory')
    root = ET.parse(nml_dir/(name+'.nml')).getroot()
    trees = {int(t.attrib['id']):t for t in root.findall('thing')}
    for t in trees.values():
        root.remove(t)
    records = []
    for choice in selected:
        f = seeds.fibers[choice.seed-1]
        z, reset = propose(choice,seeds,mask,ct)
        tree = trees[choice.seed]
        ids = f.node_ids[choice.start:choice.stop].tolist()
        allowed = set(ids)
        for node in tree.findall('nodes/node'):
            if int(node.attrib['id']) not in allowed:
                tree.find('nodes').remove(node)
        for edge in tree.findall('edges/edge'):
            if not {int(edge.attrib[k]) for k in ('source','target')} <= allowed:
                tree.find('edges').remove(edge)
        root.append(tree)
        records.append(dict(**asdict(choice),node_ids=ids,proposed_zyx=z.tolist(),endpoints_reset=reset))
    doc = dict(status='UNREVIEWED',cube=name,frame='cube_local_zyx',origin_zyx=seeds.origin_zyx,
               source_nml_sha256=HASHES[name],paths=records)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage = Path(tmp)/'queue'
        stage.mkdir()
        ET.ElementTree(root).write(stage/'windows.nml',encoding='utf-8',xml_declaration=True)
        check = parse_nml(stage/'windows.nml',origin_zyx=seeds.origin_zyx)
        if len(check.fibers)!=len(records):
            raise ValueError('Window count changed')
        for actual,r in zip(check.fibers,records):
            if (actual.id!=r['seed'] or actual.node_ids.tolist()!=r['node_ids']
                    or not np.array_equal(actual.coords,np.rint(r['proposed_zyx']))
                    or not np.array_equal(actual.edges,
                                          np.column_stack((np.arange(len(actual.coords)-1),np.arange(1,len(actual.coords)))))):
                raise ValueError('NML round-trip validation failed')
        (stage/'windows.json').write_text(json.dumps(doc,indent=2,allow_nan=False)+'\n')
        if out.exists():
            raise FileExistsError(out)
        stage.rename(out)
    return selected


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gt',type=Path)
    parser.add_argument('ct',type=Path)
    parser.add_argument('nml',type=Path,help='directory of verified complete Ridge exports')
    parser.add_argument('cube',choices=sorted(INDEX))
    parser.add_argument('out',type=Path)
    parser.add_argument('--count',type=int,default=10)
    a=parser.parse_args()
    picks=export(a.cube,a.gt,a.ct,a.nml,a.out,a.count)
    print('UNREVIEWED windows',len(picks))


if __name__=='__main__':
    main()
