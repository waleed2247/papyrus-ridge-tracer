"""Post hoc diagnostic for connected patches of errors. No CT inputs."""
import csv
import sys
from collections import deque
import numpy as np

from audit import ORDER, maps


def largest(mask):
    remaining=set(map(tuple,np.argwhere(mask)))
    sizes=[]
    while remaining:
        todo=deque([remaining.pop()])
        size=0
        while todo:
            i,j=todo.popleft()
            size+=1
            for node in ((i-1,j),(i+1,j),(i,j-1),(i,j+1)):
                if node in remaining:
                    todo.append(node)
                    remaining.remove(node)
        sizes.append(size)
    if sum(sizes)!=mask.sum():
        raise ValueError('component accounting error')
    return len(sizes),max(sizes,default=0)


if __name__=='__main__':
    w=csv.writer(sys.stdout,lineterminator='\n')
    w.writerow(('case','method','bad','components','largest_bad_component'))
    for name,planes in zip(ORDER,maps('direct.svg'),strict=True):
        for method,grid in zip(('growpatch','snap','smooth'),planes[:3],strict=True):
            mask=grid!=0
            w.writerow((name,method,int(mask.sum()),*largest(mask)))
