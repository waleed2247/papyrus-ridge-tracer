"""Independent one-point diagnostic for isolated defects only."""
import numpy as np
from .core import PROFILES, Grid, Review, _shape, digest
from .distance import distances


def isolated(target, inner, outer, center, *, isolated_site):
    """Declare an isolated error, never a tear, fold or suspected jump."""
    if isolated_site is not True:
        raise ValueError('An independently identified isolated site is required')
    if (not all(isinstance(g, Grid) for g in (target, inner, outer))
            or inner.scan != target.scan or target.scan != outer.scan
            or (inner.turn,outer.turn) != (target.turn-1,target.turn+1)):
        raise ValueError('Expected three ordered turns in one frame')
    r,c = center
    if (type(r) is not int or type(c) is not int or min(r,c)<1
            or r+1 >= target.xyz.shape[0] or c+1 >= target.xyz.shape[1]):
        raise ValueError('Expected centre with one full ring')
    sl = np.s_[r-1:r+2,c-1:c+2]
    a = target.xyz[sl].copy()
    pitch, _, step = PROFILES[target.scan]
    reasons = []
    result = dict(schema=1, mode='isolated_only', decision='HOLD', selection=None,
                  confidence='insufficient', reasons=reasons, automatic_write=False,
                  origin_rc=[r-1,c-1], center_rc=[r,c], turn=target.turn, pitch_um=pitch,
                  scan=target.scan, window_sha256=digest(a), fixed_points=8,
                  input_files=[g.hashes for g in (inner,target,outer)])
    v = Review(result,a,{})
    if not target.trusted[sl].all() or target.protected[sl].any():
        reasons.append('unchecked_or_locked_local_support')
        return v
    mid = np.array([(a[i,j].astype(float)+a[2-i,2-j])/2
                    for i,j in ((0,0),(0,1),(0,2),(1,0))])
    q = a.copy()
    q[1,1] = mid.mean(0)
    motion = float(np.linalg.norm(q[1,1]-a[1,1])*pitch)
    result['motion_um'] = motion
    if np.linalg.norm(mid-mid.mean(0),axis=-1).max()*pitch>10 or motion>75:
        reasons.append('not_isolated')
        return v
    if _shape(q,pitch,step*pitch):
        reasons.append('unsafe_join')
        return v
    # A single local plane, estimated without the suspect point.
    n = np.cross(a[1,2]-a[1,0],a[2,1]-a[0,1]).astype(float)
    if np.linalg.norm(n)==0:
        reasons.append('degenerate_normal')
        return v
    n /= np.linalg.norm(n)
    pts = np.concatenate([a.reshape(-1,3), q[1,1][None,:]])
    gaps = []
    sides = []
    for g in (inner,outer):
        d,p,ok = distances(pts,g.xyz,g.valid,g.trusted & ~g.protected,radius=500/pitch)
        if not ok.all() or d.min()*pitch<30:
            reasons.append('unsupported_or_close_neighbour')
            return v
        delta = p-pts
        sides.append(delta)
        gaps.append(d*pitch)
        sign = delta @ n
        if not ((sign>0).all() or (sign<0).all()):
            reasons.append('side_change')
            return v
    if (np.any((sides[0]@n)*(sides[1]@n)>=0) or
            np.any(np.sum(sides[0]*sides[1],axis=-1)>=0)):
        reasons.append('not_bracketed')
        return v
    d = np.array(gaps).T
    baseline = np.median(d[[0,1,2,3,5,6,7,8]],axis=0)
    old,new = np.abs(d[[4,9]]-baseline).max(axis=1)
    result.update(before_gap_error_um=float(old), after_gap_error_um=float(new))
    if motion < 30 and old<=25 and not _shape(a,pitch,step*pitch):
        result.update(decision='KEEP', confidence='geometry_only')
        reasons.append('stable_centre')
    elif motion>=30 and new<=25 and old-new>=15:
        result.update(decision='REDRAW', confidence='geometry_only', selection='point')
        v.previews['point']=q
        reasons.append('single_point_needs_ct')
    else:
        reasons.append('no_clear_improvement')
    return v
