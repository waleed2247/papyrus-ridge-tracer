"""CT-only local contact recovery for the PHerc. 139 single-point fitter."""
import numpy as np
from scipy import ndimage as ndi
from surface import U, V, RAD, seed_frame

N = 192
STEP = 2.5
Z = 198
# normal window, derivative scale, angular pooling width, slope gain,
# eigenvector weight, and brightness attraction (all distances in voxels)
BANK = ((3., 1.6, 4., 1.27, .82, 0.),
        (3., 1.6, 4., 1.27, .82, .09),
        (4., 1.8, 4., 1.36, .62, 0.),
        (4., 1.8, 4., 1.36, .62, .065),
        (3., 1., 5., 1.13, .75, 0.))


def scan(volume, center, frame):
    theta = np.arange(N)*(2*np.pi/N)
    d = np.cos(theta)[:, None]*frame[0]+np.sin(theta)[:, None]*frame[1]
    x = np.arange(121)*STEP
    out = np.empty((N, len(x), 2*Z+1), np.uint8)
    for i in range(0, N, 16):
        coords = center+(d[i:i+16, None, None]*x[None, :, None, None]
                         +frame[2]*np.arange(-Z, Z+1)[:, None])[..., ::-1]
        ndi.map_coordinates(volume, np.moveaxis(coords, -1, 0), order=1,
                            mode='nearest', output=out[i:i+16])
    return out


def sweep(p, sig, ax, angular, gain, edge, follow):
    """Follow sheet slope, combining regression with a structure tensor angle."""
    path = [np.zeros(N)]
    slope = np.zeros(N)
    lim = int(max(9, sig*2.8))
    d = np.arange(-lim, lim+1)
    dr = np.arange(-3, 3)
    for r in range(1, 121):
        last = path[-1]
        width = angular/(STEP*r*2*np.pi/N)
        mid = last+.5*STEP*slope
        ix = np.clip(np.rint(mid).astype(int), -Z+lim, Z-lim)
        window = p[np.arange(N)[:, None, None], np.clip(r+dr, 0, 120)[None, :, None],
                   Z+ix[:, None, None]+d].astype(float)
        filtered = ndi.gaussian_filter(window, (0, ax/STEP, ax))
        gz = np.gradient(filtered, axis=2)
        gr = np.gradient(filtered, STEP, axis=1)
        disp = ix[:, None, None]+d-mid[:, None, None]
        w = np.exp(-.5*((disp/sig)**2+((dr[:, None]+.5)*STEP/(sig*1.3))**2))

        def pool(x):
            return ndi.gaussian_filter1d((x*w).sum((1, 2)), max(width, .12), mode='wrap')

        zz, rr, zr = pool(gz*gz), pool(gr*gr), pool(gz*gr)
        a = np.arctan(-zr/(zz+.1))
        a += edge*(.5*np.arctan2(-2*zr, zz-rr)-a)
        target = np.tan(np.clip(a, -1.05, 1.05))*gain
        slope += .9*np.clip(target-slope, -.6, .6)
        step = last+slope*STEP
        if follow:
            step += follow*np.clip(pool(gz)/pool(1)/4, -1, 1)
        path.append(np.clip(ndi.gaussian_filter1d(step, max(.14, .55*width), mode='wrap'),
                            -Z+10, Z-10))
    return np.stack(path, axis=1)


def height(path):
    angle = np.arctan2(V, U)%(2*np.pi)*(N/(2*np.pi))
    raw = ndi.map_coordinates(path, [angle, np.minimum(RAD, 300)/STEP], order=1, mode='grid-wrap')
    m = ndi.median_filter(raw, 3)
    for _ in range(2):
        ref = ndi.gaussian_filter(m, 1.05)
        m = ref+np.clip(raw-ref, -3, 3)
    h = ndi.gaussian_filter(m, 1.05)
    return h-h[60, 60]*np.exp(-RAD**2/200)


def edit(seed, base, frame, polar):
    valid = (base > 0).all(axis=-1)
    b = np.where(valid, (base-seed)@frame[2], 0.)
    m = np.median([height(sweep(polar, *spec)) for spec in BANK], axis=0)
    m = ndi.gaussian_filter(m, .8)
    # Avoid moving nearly flat areas, the immediate seed and the outer rim.
    tilt = np.abs(m)/np.maximum(RAD, 1.)
    w = np.clip((tilt-.10)/.10, 0, 1)*np.clip((RAD-20)/22, 0, 1)
    w *= np.clip((300-np.hypot(RAD, b))/65, 0, 1)
    rim = ndi.distance_transform_edt(valid)
    w *= np.clip((rim-1)/7, 0, 1)
    delta = np.where(valid, w*np.clip(m-b, -38, 38), 0.)
    # Limit steep seams in the displacement field by diffusing only large jumps.
    for _ in range(12):
        change = np.zeros_like(delta)
        for axis in (0, 1):
            x = np.diff(delta, axis=axis)
            excess = x-np.clip(x, -4, 4)
            change += np.diff(excess, axis=axis, prepend=0., append=0.)
        delta = np.where(valid & (RAD>20), delta+.20*change, 0.)
    delta = ndi.gaussian_filter(delta, 1.15)
    delta *= np.clip((RAD-16)/10, 0, 1)*np.clip((rim-1)/2, 0, 1)
    # Keep original support and projected grid exactly. Stay in the original sphere.
    limit = np.sqrt(np.maximum(0., 300.**2-RAD**2))
    delta = np.where(valid, np.clip(b+delta, -limit, limit)-b, 0.)
    result = np.asarray(base + delta[..., None]*frame[2], dtype='<f4')
    if not np.isfinite(result).all() or not np.array_equal(result[60, 60], seed):
        raise ValueError('Invalid result')
    return result


def recover(seed, base, coarse, fine):
    ct, lo, factor = coarse
    if factor != 2 or fine[2] != 1:
        raise ValueError('Expected scan levels 1 and 0')
    frame, _ = seed_frame(ct, (seed[::-1]-.5)/2-lo)
    return edit(seed, base, frame, scan(fine[0], seed[::-1]-fine[1], frame))
