from boundary import *
from scoring import targets,compare,total
def tests():
    depth=DEPTH[0]
    a=np.zeros((72,37,5))+np.where(abs(depth)<56,170,30)[None,:,None]
    assert classify(a)['decision']=='REVIEW'
    i=np.flatnonzero(MARKS)[0]
    a[i]=np.where((abs(depth)>=48)&(abs(depth)<=112),180,28)[:,None]
    r=classify(a)
    assert r['states'][i]=='DARK' and r['decision']=='HOLD'
    a[i,4,0]=np.nan
    assert classify(a)['states'][i]=='UNKNOWN' and classify(a)['decision']=='HOLD'
    assert classify(np.full_like(a,45))['decision']=='HOLD'
    flags=np.zeros((11,11),bool);flags[1,1:3]=True;flags[2,1]=True
    assert longest(flags[RIM])==3
    flat=np.stack([C*20+100,R*20+100,np.ones_like(R)*111],-1).astype(float)
    ref=coordinates(flat)
    flat[~RIM]=np.nan
    assert np.array_equal(ref,coordinates(flat))
    assert np.allclose(ref[:,18,0,:],flat[RIM])
    flat[1,4]=-1
    try:coordinates(flat)
    except ValueError:pass
    else:raise AssertionError
    m=np.ones((72,101,5))*30
    m[:,(abs(DEPTH[1])>=45)&(abs(DEPTH[1])<=100)]=100
    assert all(targets(m))
    m[i,0,3]=np.nan
    assert targets(m)[i] is None
    assert total({})['improvement_pass']==False
    print('Synthetic checks passed')
if __name__=='__main__':tests()
