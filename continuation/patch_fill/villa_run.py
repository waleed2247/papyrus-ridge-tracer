from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import sys,time
from villa_inpaint import fill

def run(folder,jobs):
    for split in ('paris','interior'):
        data=np.load(folder/(split+'.npy'),allow_pickle=False)
        for guide in (0,1):
            t=time.perf_counter()
            out=np.empty((len(data),7,7,3),np.float32)
            with ThreadPoolExecutor(max_workers=jobs) as pool:
                for j,q in enumerate(pool.map(lambda tile:fill(tile,guide),data)):
                    out[j]=q[2:-2,2:-2]
                    if j%500==0: print(split,guide,j,time.perf_counter()-t,flush=True)
            np.save(folder/f'{split}-villa-{guide}.npy',out)
            print(split,guide,len(data),time.perf_counter()-t,flush=True)
if __name__=='__main__':
    run(Path(sys.argv[1]),int(sys.argv[2]))
