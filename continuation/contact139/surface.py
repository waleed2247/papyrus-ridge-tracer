"""One-point CT surface fitting in scan voxels. Units are 9.362 micrometres throughout."""
import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import eye, diags, kron, vstack
from scipy.sparse.linalg import factorized

STEP = 5.
R = 60
PITCH = 9.362
AXIS = np.arange(-R,R+1)*STEP
U,V = np.meshgrid(AXIS,AXIS)
RAD = np.hypot(U,V)


def seed_frame(volume, center):
    # Center is a continuous ZYX index in the supplied L1 crop.
    q = np.rint(center).astype(int)
    region = tuple(slice(i-20,i+21) for i in q)
    local = volume[region].astype('f4')
    d = np.stack([ndi.gaussian_filter(local,.85,order=e) for e in np.eye(3,dtype=int)[::-1]],-1)
    d = d.reshape(-1,3).astype(float)
    pos = (np.indices(local.shape).reshape(3,-1).T-20)+q-center
    w = np.exp(-np.sum(pos**2,axis=1)/(2*6.**2))
    cov = d.T@(d*w[:,None])/w.sum()
    eig,B = np.linalg.eigh(cov)
    if eig[-1]<1e-6 or eig[-1]<=eig[-2]*1.02:
        raise ValueError('No seed normal')
    n = B[:,2]
    n *= np.sign(n[np.argmax(abs(n))])
    z = np.eye(3)[2 if abs(n[2])<.9 else 1]
    u = np.cross(z,n)
    u /= np.linalg.norm(u)
    return np.stack([u,np.cross(n,u),n]),float(1-eig[1]/eig[2])


def stack(volume,center,frame,factor,axis,depth,height):
    # Build a chart one slice at a time. Never allocate derivatives of the full L0 cube.
    u,v,n = frame[:,::-1]/factor
    result = np.empty((len(depth),len(axis),len(axis)),'f4')
    grid = (np.asarray(center)[:,None,None]+u[:,None,None]*axis[None,None,:]+
            v[:,None,None]*axis[None,:,None]+n[:,None,None]*height)
    for j,h in enumerate(depth):
        ndi.map_coordinates(volume,grid+n[:,None,None]*h,order=1,output=result[j],mode='nearest')
    return result


def slopes(img,step,dy,dx,normal_sd,lateral_sd):
    # The chart is F(u,v,d) = I(u,v,h(u,v)+d). Undo its shear before pooling.
    gz,gy,gx = (ndi.gaussian_filter(img,1.6/step,order=e)/step for e in np.eye(3,dtype=int))
    gx -= gz*dx
    gy -= gz*dy
    sigma = (normal_sd/step,lateral_sd/step,lateral_sd/step)
    def pool(a):
        ndi.gaussian_filter(a,sigma,output=a)
        return a
    zz = pool(gz*gz)
    xx_yy = pool(gx*gx+gy*gy)
    zx,zy = pool(gz*gx),pool(gz*gy)
    # Ridge regression in the local normal direction. Suppress evidence with
    # weak anisotropy or high residual gradient energy after the projection.
    denom = zz+.15
    a,b = -zx/denom,-zy/denom
    mag = np.hypot(a,b)
    residual = np.maximum(0,xx_yy-(zx*zx+zy*zy)/denom)
    evidence = np.clip(zz/(zz+residual+.25),0,1)
    limit = np.maximum(1,mag/1.25)
    return a/limit,b/limit,evidence


def sample(field,u,v,h,step):
    shape = np.array(field[0].shape,dtype=float)
    coords = np.stack([h,v,u])/step + ((shape-1)/2).reshape((-1,)+(1,)*h.ndim)
    inside = np.logical_and.reduce([(c>=2)&(c<n-3) for c,n in zip(coords,shape)])
    a,b,w = (ndi.map_coordinates(f,coords,order=1,mode='nearest') for f in field)
    return a,b,w*inside


def march(field,step):
    # Angular smoothing spans approximately the same physical width at all radii.
    n = 384
    theta = np.arange(n)*(2*np.pi/n)
    c,s = np.cos(theta),np.sin(theta)
    path = [np.zeros(n)]
    angle = np.zeros(n)
    for i in range(1,126):
        r = step*(i-.5)
        h = path[-1]+.5*step*np.tan(angle)
        a,b,w = sample(field,r*c,r*s,h,step)
        w *= (np.hypot(h,r)<310)
        target = np.arctan(a*c+b*s)
        angle += .64*w*np.clip(target-angle,-.30,.30)
        width = min(35.,max(.55,4.0*n/(2*np.pi*r)))
        angle = ndi.gaussian_filter1d(angle,width,mode='wrap')
        new = path[-1]+step*np.tan(angle)
        path.append(ndi.gaussian_filter1d(new,.64*width,mode='wrap'))
    path = np.pad(np.stack(path),((0,0),(0,1)),mode='wrap')
    phi = (np.arctan2(V,U)/(2*np.pi)%1)*n
    return ndi.map_coordinates(path,[RAD/step,phi],order=1,mode='nearest')


def smoother():
    # Edge differences of height are measured in voxels, not in grid indices.
    m = len(AXIS)
    d = diags((-np.ones(m-1),np.ones(m-1)),(0,1),shape=(m-1,m))
    D = vstack([kron(eye(m),d),kron(d,eye(m))]).tocsr()
    lap = D.T@D
    anchor = np.full(m*m,.0025)
    anchor[(m*m)//2] += 1000.
    A = lap + 1.35*(lap@lap) + diags(anchor)
    # Deterministic factor for the common chart geometry.
    solve = factorized(A.tocsc())

    def relax(h,h0,dx,dy,w):
        def edges(x,y):
            return np.r_[x.ravel(),y.ravel()]
        g = D@h.ravel()
        prop = .5*STEP*edges(dx[:,:-1]+dx[:,1:],dy[:-1]+dy[1:])
        conf = .5*edges(w[:,:-1]+w[:,1:],w[:-1]+w[1:])
        desired = g+.89*conf*np.clip(prop-g,-1.7,1.7)
        target = D.T@desired+.0025*h0.ravel()
        out = solve(target).reshape(h.shape)
        return out-out[R,R]
    return relax


def model(seed,coarse,fine):
    ct,lo,factor = coarse
    center = (seed[::-1]-.5)/2-lo
    if factor!=2 or fine[2]!=1:
        raise ValueError('Expected L1 and L0')
    frame,contrast = seed_frame(ct,center)
    step = 2.5
    axis = np.arange(-126,127)*step
    depth = np.arange(-76,77)*step
    chart = stack(ct,center,frame,2,axis,depth,0.)
    field = slopes(chart,step,0.,0.,3.1,6.)
    del chart
    h0 = march(field,step)
    relax = smoother()
    h = h0.copy()
    for _ in range(6):
        dx,dy,w = sample(field,U,V,h,step)
        w *= np.hypot(RAD,h)<309
        h = relax(h,h0,dx,dy,w)
    del field
    # Fine evidence in vertical stacks following the evolving chart.
    ct,lo,_ = fine
    center = seed[::-1]-lo
    coords = np.arange(-248,249)
    axis = coords*1.25
    xy = np.stack(np.meshgrid(axis,axis,indexing='ij'))/STEP+R
    depth = np.arange(-14,15)*1.25
    for _ in range(2):
        ref = h.copy()
        dense = ndi.map_coordinates(ref,xy,order=3,mode='nearest')
        hy,hx = np.gradient(dense,1.25)
        chart = stack(ct,center,frame,1,axis,depth,dense)
        field = slopes(chart,1.25,hy,hx,2.6,5.)
        del chart
        for _ in range(4):
            dx,dy,w = sample(field,U,V,h-ref,1.25)
            w *= np.hypot(RAD,h)<307
            h = relax(h,h0,dx,dy,w)
        del field
    height_change = np.abs(h-h0)
    region = (RAD*PITCH>=1000)&(RAD*PITCH<=2500)
    # Include even sites later missing at the outer mask. No choice of direction.
    review = float(np.quantile(height_change[region],.90))
    xyz = seed+np.stack((U,V,h),axis=2)@frame
    disk = np.hypot(RAD,h)<=300.
    # Retain only valid quads connected to the central component.
    good = disk[1:,1:]&disk[1:,:-1]&disk[:-1,1:]&disk[:-1,:-1]
    groups,_ = ndi.label(good)
    if not groups[R,R]:
        raise ValueError('No central sheet')
    q = groups==groups[R,R]
    valid = np.zeros_like(disk)
    for i in (0,1):
        for j in (0,1):
            valid[i:i+2*R,j:j+2*R] |= q
    if not np.isfinite(xyz).all() or not np.array_equal(xyz[R,R],seed):
        raise ValueError('Invalid geometry')
    return np.where(valid[...,None],xyz,-1).astype('<f4'),dict(
        change90_vox=review,seed_contrast=contrast,vertices=int(valid.sum()),
        quads=int(q.sum()),annulus_missing=int((region&~valid).sum()))
