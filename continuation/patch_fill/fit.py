"""Save the two small maps and float32 predictions. No scoring in this step."""
from pathlib import Path
import sys,time
import numpy as np
import surface as s


def fit(d):
    start=time.perf_counter()
    train=np.load(d/'train.npy',allow_pickle=False)
    for guide in (0,1):
        learned=s.train(train,guide)
        np.save(d/f'map-{guide}.npy',learned)
        for split in ('paris','interior'):
            samples=np.load(d/(split+'.npy'),allow_pickle=False)
            samples[:,~s.known(guide)]=-1.
            methods={'bend':s.solution(guide),'harmonic':s.solution(guide,'harmonic'),'ridge':learned}
            for method,weights in methods.items():
                t=time.perf_counter()
                q=s.complete(samples,weights,guide)[:,2:-2,2:-2].copy()
                print(split,guide,method,len(q),round(time.perf_counter()-t,4))
                np.save(d/f'{split}-{method}-{guide}.npy',q)
    print('fit, prediction and I/O seconds',time.perf_counter()-start)


if __name__=='__main__':
    fit(Path(sys.argv[1]))
