"""Check that the actual trace command reproduces the simulated decisions."""
import csv
from pathlib import Path
import sys
import numpy as np
from bench import error
from confirm import hybrid,jobs

def replay(folder,cache,table):
    scores={r['site']:r for r in csv.DictReader(table.open())}
    total=0
    full=[]
    for k,p,d,s,a in jobs(folder):
        anchors=set(range(0,33,8))
        def split(i,j):
            ref=np.vstack((a[i],p[(d>s[i])&(d<s[j])],a[j]))
            try:
                curve=hybrid(a[[i,j]],cache)
            except ValueError:
                curve=None
            if curve is not None and error(ref,curve)[0]<=38:
                return
            if j-i<=1:
                raise ValueError('unresolved at '+k)
            h=(i+j)//2
            anchors.add(h)
            split(i,h)
            split(h,j)
        for i in range(0,32,8):
            split(i,i+8)
        if len(anchors)-5!=int(scores[k]['hybrid_extra']):
            raise ValueError('different count at '+k)
        total+=len(anchors)-5
        path=hybrid(a[sorted(anchors)],cache)
        ref=np.vstack((a[0],p[(d>s[0])&(d<s[-1])],a[-1]))
        full.append(error(ref,path)[0])
        if full[-1]>38:
            print('whole-chain miss',k,full[-1])
            def fine(q):
                from bench import arc,at
                from scipy.spatial import cKDTree
                s=arc(q)
                return at(q,s,np.linspace(0,s[-1],int(np.ceil(s[-1]*10))+1))
            from scipy.spatial import cKDTree
            x,y=fine(ref),fine(path)
            print('0.1-voxel diagnostic',max(cKDTree(x).query(y)[0].max(),cKDTree(y).query(x)[0].max())*2.399)
    print(len(full),'windows',total,'extra',int(np.sum(np.array(full)<=38)),'whole chains pass',
          'max distance',round(float(max(full)),4),'um')

if __name__=='__main__':
    replay(*map(Path,sys.argv[1:]))
