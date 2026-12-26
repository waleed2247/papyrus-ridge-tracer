"""Synthetic checks of audit logic, without scan data."""
from audit import *


def main():
    dy,dx=(np.indices((121,121))-C)*5.
    seed=np.array([1526.,2354.,13000.])
    P=np.stack((dx,dy,dx*dx/2000.),axis=-1)
    v=length(P)<300
    validq=v[1:,1:]&v[1:,:-1]&v[:-1,1:]&v[:-1,:-1]
    v=ndi.binary_dilation(np.pad(validq,((0,1),(0,1))),structure=np.ones((2,2)),origin=(-1,-1))
    P=np.where(v[...,None],P+seed,-1.)
    q=geometry(P,v,seed)
    assert abs(q['min_projected_jac']-1)<1e-9 and q['missing_at_2mm']==0 and q['min_seed_to_boundary_mm']>2.7
    cases=[]
    A=P.copy();A[65,65]=A[65,64]
    cases.append((A,v))
    A=P.copy();A[65,65,0]-=9
    cases.append((A,v))
    w=v.copy();w[75,75]=False
    cases.append((P,w))
    w=v.copy();w[0,0]=True
    cases.append((P,w))
    for a,b in cases:
        try: geometry(a,b,seed)
        except ValueError as e: print('caught',e)
        else: raise ValueError('synthetic invalid mesh accepted')
    print('Synthetic audit checks passed')


if __name__=='__main__': main()
