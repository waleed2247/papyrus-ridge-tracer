"""CPU growth by parallel transport in a 3D CT structure tensor field.

Designed on shorter public extensions. A valid output means growth stayed
within the supported crop. Sheet identity still requires independent review.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.fft import dctn, idctn
from scipy.linalg import solve_banded


def _dot(u, v):
    return np.einsum('...i,...i->...', u, v)


def _norm(a):
    return np.sqrt(_dot(a, a))


def _unit(a):
    return a / np.maximum(_norm(a)[..., None], 1e-10)


def _blur(a, sigma):
    return ndi.gaussian_filter1d(a, sigma, axis=0, mode='nearest')


def _gradient(slab, axis):
    # Approximate rotational invariance on sinusoidal layers. Choose
    # coefficients so the derivative/smoothing response approximates i*k
    # through 2.65 rad/sample, attenuating the frequencies near Nyquist.
    a, b, c = .09768, .24609, .03
    deriv = [-a, 2*a-.5, 0., .5-2*a, a]
    smooth = [c, b, 1-2*(b+c), b, c]
    g = ndi.correlate1d(slab, deriv, axis, output=np.float32)
    for i in range(3):
        if i != axis:
            ndi.correlate1d(g, smooth, i, output=g)
    return g


def _tensor(ct, sigma):
    # Halve the grid in each direction after taking the outer product.
    # Slabs include two CT samples of halo on each side of an internal seam.
    m, n, o = (i//2 for i in ct.shape)
    out = np.empty((6, m, n, o), np.float32)
    depth = max(1, 2_500_000//(8*n*o))
    for a in range(0, m, depth):
        b = min(m, a+depth)
        low, high = max(0, 2*a-2), min(2*m, 2*b+2)
        slab = ct[low:high, :2*n, :2*o]
        t = slice(2*a-low, 2*b-low)
        x, y, z = (_gradient(slab, axis)[t] for axis in (2, 1, 0))
        for i, (u, v) in enumerate(((x,x), (x,y), (x,z), (y,y), (y,z), (z,z))):
            tile = (u*v).reshape(b-a, 2, n, 2, o, 2)
            out[i, a:b] = tile.mean((1, 3, 5))
        del x, y, z, u, v, tile
    for field in out:
        ndi.gaussian_filter(field, sigma, output=field, mode='nearest')
    return out


def _normal(fields, loc, prior):
    # Resolve the principal eigenvector's sign and damp unstable directions.
    xx, xy, xz, yy, yz, zz = [
        ndi.map_coordinates(f, loc.T, order=1, mode='nearest') for f in fields]
    mat = np.stack([xx,xy,xz,xy,yy,yz,xz,yz,zz], 1).reshape(-1, 3, 3)
    power = xx + yy + zz
    mat += prior[:, :, None]*prior[:, None, :]*(.03*power+.1)[:, None, None]
    n = np.linalg.eigh(mat)[1][:, :, -1].astype(float)
    return n*np.where(_dot(n, prior) < 0, -1., 1.)[:, None], power > 1e-5


def _adjust(gap, live):
    # Minimise ||h||² + 4 sum ||h[i+1] - h[i] - gap[i]||² over live links.
    w = 4.*(live[1:] & live[:-1])
    matrix = np.zeros((3, len(live)))
    matrix[0, 1:] = matrix[2, :-1] = -w
    matrix[1] = 1. + np.r_[0., w] + np.r_[w, 0.]
    rhs = -np.diff(w[:, None]*gap, axis=0, prepend=0., append=0.)
    return solve_banded((1, 1), matrix, rhs, check_finite=False)


def _relax(p, fields, coordinates, inside):
    # Integrate both families of local edge slopes over the complete mesh.
    # p includes the last approved column. Odd reflection fixes that edge at
    # zero displacement. The other three boundaries are free.
    h, w = len(p), 2*p.shape[1]-1
    lam = (.0004 + 4. - 2*np.cos(np.pi*np.arange(h)/h)[:, None]
           - 2*np.cos(np.pi*np.arange(w)/w)[None, :])
    for _ in range(2):
        geom = _unit(np.cross(np.gradient(p, axis=1), np.gradient(p, axis=0)))
        loc = coordinates(p.reshape(-1, 3))
        if not inside(loc).all():
            break
        n, ok = _normal(fields, loc, geom.reshape(-1, 3))
        if not ok.all():
            break
        n = n.reshape(p.shape)
        dr = _dot(np.diff(p, axis=0), _unit(n[:-1]+n[1:]))
        dc = _dot(np.diff(p, axis=1), _unit(n[:, :-1]+n[:, 1:]))
        rhs = np.diff(dr.clip(-1, 1), axis=0, prepend=0., append=0.)[:, 1:]
        rhs += np.diff(dc.clip(-1, 1), axis=1, append=0.)
        full = np.c_[-rhs[:, ::-1], np.zeros(h), rhs]
        shifts = idctn(dctn(full)/lam)[:, w//2+1:]
        trial = p[:, 1:] + .75*n[:, 1:]*shifts.clip(-3, 3)[..., None]
        if not inside(coordinates(trial.reshape(-1, 3))).all():
            break
        p[:, 1:] = trial
    return p[:, 1:]


def solve(band, ct, floor, factor, cell=47.46/9.362):
    """Return (N×N×3 float32 extension in XYZ, N×N bool valid mask).

    Supply only the approved N×K×3 strip in native scan XYZ and a uint8
    ZYX crop. floor is the crop origin in downsampled ZYX, factor is the CT
    downsampling relative to native XYZ. Unsupported rows terminate at -1.
    """
    band = np.asarray(band, float)
    floor = np.asarray(floor, float)
    if (band.ndim != 3 or band.shape[2] != 3 or band.shape[1] < 7
            or len(band) < 3 or not np.isfinite(band).all() or (band < 0).any()):
        raise ValueError('expected a finite approved XYZ strip')
    if (ct.ndim != 3 or ct.dtype != np.uint8 or min(ct.shape) < 12
            or floor.shape != (3,) or not np.isfinite(floor).all()
            or factor not in (2, 4) or not np.isfinite(cell) or cell <= 0):
        raise ValueError('invalid CT crop, origin, factor or step')
    count = len(band)
    p = band[:, -1].copy()
    row = _unit(_blur(np.gradient(p, axis=0), 2.))
    advance = _blur((p-band[:, -7])/6., 1.4)
    forward = _unit(advance-_dot(advance, row)[:, None]*row)
    normal = _unit(np.cross(forward, row))
    width = _blur(_norm(np.diff(p, axis=0)), 1.)
    if (_norm(normal) < .99).any() or (width <= 0).any():
        raise ValueError('degenerate approved edge')
    fields = _tensor(ct, 5./factor)
    limit = np.asarray(fields.shape[1:])-1

    def coordinates(points):
        # Native voxels to centered half-rate tensor voxels in the crop.
        return ((points[:, ::-1]-(factor-1)/2)/factor-floor-.5)/2

    def inside(loc):
        return ((loc >= .75) & (loc < limit-.75)).all(axis=1)

    turn = np.zeros_like(normal)
    live = inside(coordinates(p))
    valid = np.zeros((count, count), bool)
    ext = np.full((count, count, 3), -1, dtype='<f4')
    for j in range(count):
        for _ in range(2):
            pred = _unit(normal+.2*turn)
            loc = coordinates(p+forward*(cell/4))
            measured, supported = _normal(fields, loc, pred)
            live &= inside(loc) & supported
            if not live.any():
                return ext, valid
            diff = measured-pred
            diff *= np.minimum(.7, .24/np.maximum(_norm(diff), 1e-9))[:, None]
            updated = _unit(_blur((pred+diff)*live[:, None], .65))
            turn = .35*turn + .65*(updated-normal)
            normal = updated
            # Parallel transport the forward direction into the new plane.
            forward = _unit(forward-normal*_dot(normal, forward)[:, None])
            row = _unit(np.cross(normal, forward))
            trial = p+forward*(cell/2)
            gap = width[:, None]*_unit(row[:-1]+row[1:])-np.diff(trial, axis=0)
            p = trial + _adjust(gap, live)
            live &= inside(coordinates(p))
        ext[live, j] = p[live]
        valid[:, j] = live
    if valid.all():
        full = np.concatenate((band[:, -1:], ext), axis=1)
        ext[:] = _relax(full, fields, coordinates, inside)
    return ext, valid
