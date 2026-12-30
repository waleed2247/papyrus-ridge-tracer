"""Two-sided geometric check and reversible local previews. No source writes."""
from dataclasses import dataclass, field
from hashlib import sha256
from pathlib import Path
import io
import numpy as np

from ..surface import complete, solution
from .distance import distances

# Native scan -> (µm/voxel, stride to the learned 11x11 grid, step in voxels).
# No generic override or cross-scan mapping in this experiment.
PROFILES = {"20260102150214": (2.399, 3, 20), "20250728140407": (9.362, 1, 16),
            "20251217075048": (2.399, 1, 64)}
MAP = "2e58c2684f1df76a7135484dd078269bc6c8fafb807a55e3512a0751bcc1a6b8"


@dataclass(frozen=True)
class Grid:
    """XYZ in native voxels. Masks are separate, explicit and boolean."""
    xyz: np.ndarray
    valid: np.ndarray
    trusted: np.ndarray
    protected: np.ndarray
    scan: str
    turn: int
    hashes: dict = field(default_factory=dict)

    def __post_init__(self):
        if self.scan not in PROFILES or type(self.turn) is not int or self.turn < 1:
            raise ValueError("Unsupported frame or winding")
        if (not isinstance(self.xyz, np.ndarray) or self.xyz.ndim != 3
                or self.xyz.shape[2] != 3 or self.xyz.dtype != np.float32
                or min(self.xyz.shape[:2]) < 2 or not np.isfinite(self.xyz).all()):
            raise ValueError("Expected finite native float32 XYZ")
        for a in (self.valid, self.trusted, self.protected):
            if (not isinstance(a, np.ndarray) or a.shape != self.xyz.shape[:2]
                    or a.dtype.kind != 'b'):
                raise ValueError("Expected shape-matched boolean masks")
        if (np.any(self.trusted & ~self.valid)
                or np.any(self.valid & (self.xyz.min(axis=-1) < 0))):
            raise ValueError("Bad support mask or missing coordinates marked valid")


def digest(x):
    return sha256(np.asarray(x, dtype='<f4').tobytes()).hexdigest()


def _weights():
    buf = Path(__file__).resolve().parents[1].joinpath('map-0.npy').read_bytes()
    if sha256(buf).hexdigest() != MAP:
        raise ValueError("Frozen map mismatch")
    return np.load(io.BytesIO(buf), allow_pickle=False)


def native_window(grid, center):
    if (len(center) != 2 or any(type(i) is not int for i in center)):
        raise ValueError("Use a zero-based pair of Python integers")
    r, c = center
    k = 5 * PROFILES[grid.scan][1]
    if r < k or c < k or r+k >= grid.xyz.shape[0] or c+k >= grid.xyz.shape[1]:
        raise ValueError("Incomplete native window")
    return np.s_[r-k:r+k+1, c-k:c+k+1]


def _expand(original, proposal, stride):
    """Interpolate absolute predictions, retaining all native perimeter samples.

    On stride three the residual at each unsampled point of the fixed inner
    boundary tapers to zero at the first predicted row or column. This keeps
    coarse predictions exact without warping the patch around a bad interior.
    """
    if stride == 1:
        return proposal.copy()
    n = len(original)
    nodes = np.arange(11) * stride
    t = np.arange(n)
    w = np.maximum(0., 1 - np.abs(t[:, None] - nodes) / stride)
    a = np.einsum('ri,ijc,sj->rsc', w, proposal.astype(float), w, optimize=True)
    delta = original - a
    out = a.copy()
    for i in (stride, n-1-stride):
        coeff = np.maximum(0., 1 - np.abs(t-i) / stride)
        out += coeff[:, None, None] * delta[i][None]
        out += coeff[None, :, None] * delta[:, i][:, None, :]
    locked = _rim(n, stride)
    out[locked] = original[locked]
    return out.astype(np.float32)


def _rim(n, stride):
    i, j = np.indices((n, n))
    return np.minimum.reduce([i, j, n-1-i, n-1-j]) <= stride


def _shape(x, pitch, step):
    x = x.astype(float)
    edges = np.concatenate([np.linalg.norm(np.diff(x, axis=k), axis=-1).ravel()
                            for k in (0, 1)]) * pitch
    flags = []
    if edges.min() < .45*step or edges.max() > 1.65*step:
        flags.append('edge_length')
    a, b, c, d = x[:-1, :-1], x[:-1, 1:], x[1:, 1:], x[1:, :-1]
    normals = np.stack([np.cross(b-a, c-a), np.cross(c-a, d-a)], axis=2)
    norm = np.linalg.norm(normals, axis=-1)
    if np.any(norm * pitch**2 < .25 * step**2):
        flags.append('collapsed_triangle')
    if any(np.any((u*v).sum(-1) <= 0) for u, v in [
            (normals[:, :, 0], normals[:, :, 1]),
            (normals[:-1, :, 1], normals[1:, :, 0]),
            (normals[:, :-1, 0], normals[:, 1:, 1])]):
        flags.append('local_fold')
    return flags


def _jump(gaps, supported, origin):
    """Find the strongest adjacent-column redistribution per edge in a five-row band."""
    k = len(gaps)//2
    g = gaps[k-2:k+3]
    with np.errstate(invalid="ignore"):
        diff = np.diff(g, axis=1)
    report = []
    for j in range(g.shape[1]-1):
        a, b = diff[:, j].T
        finite = np.isfinite(a) & np.isfinite(b)
        # Report geometry even on warned triangles, with trust counts.
        with np.errstate(invalid="ignore"):
            contrast = b-a
        agree = finite & (np.sign(a) != np.sign(b)) & (np.minimum(abs(a), abs(b)) >= 5)
        for sign in (1, -1):
            hit = agree & (sign*contrast >= 20)
            if hit.sum() >= 3:
                trusted = supported[k-2:k+3, j:j+2].all(axis=1)
                report.append(dict(left_column=int(origin+j), rows=int(hit.sum()),
                                   trusted_rows=int((trusted & hit).sum()),
                                   median_contrast_um=round(float(np.median(contrast[hit])), 2)))
    return report


def _measure(stack, inner, outer, pitch, host_diagonal=False):
    gaps, feet, support = [], [], []
    for grid in (inner, outer):
        # Reversing only the column index changes the cell diagonal but
        # keeps scanner coordinates, validity and trust co-registered.
        sl = np.s_[:, ::-1] if host_diagonal else np.s_[:, :]
        d, p, ok = distances(stack, grid.xyz[sl], grid.valid[sl],
                             grid.trusted[sl] & ~grid.protected[sl], radius=500/pitch)
        gaps.append(d*pitch)
        feet.append(p-stack)
        support.append(ok)
    g = np.stack(gaps, axis=-1)
    # Opposing vectors are a local warning test, not proof of sheet identity.
    oppose = (feet[0]*feet[1]).sum(-1) < 0
    return g, support[0] & support[1], oppose


def _metrics(grid, gaps, ok, oppose, anchors, pitch, step, origin, reference,
             host_diagonal=False):
    flags = _shape(grid[:, ::-1] if host_diagonal else grid, pitch, step)
    exists = np.isfinite(gaps).all(-1)
    if not exists.all():
        flags.append('missing_neighbour')
    if not ok.all():
        flags.append('untrusted_neighbour')
    if not oppose.all():
        flags.append('not_bracketed')
    if gaps.min() < 30:
        flags.append('near_contact')
    # Use common input rim medians on both candidates and the original.
    if np.isfinite(reference).all():
        error = np.max(abs(gaps - reference), axis=-1)
        worst = float(error[~anchors].max())
    else:
        worst = np.inf
    def value(v):
        return round(float(v), 3) if np.isfinite(v) else None
    events = _jump(gaps, ok & oppose, origin)
    return dict(flags=flags, untrusted_points=int((~ok).sum()),
                nonbracketed_points=int((~oppose).sum()),
                minimum_gap_um=value(gaps.min()), worst_gap_change_um=value(worst),
                events=events, centre_row_supported=(ok & oppose)[len(grid)//2].tolist(),
                centre_row_um=[[value(i), value(o)] for i, o in gaps[len(grid)//2]])


@dataclass
class Review:
    """A disposable in-memory comparison. Neither mesh files nor source arrays are edited."""
    report: dict
    original: np.ndarray
    previews: dict

    def deltas(self, method):
        """Diagnostic XYZ pairs, including rejected alternatives. Never authorise an edit."""
        q = self.previews[method]
        r0, c0 = self.report['origin_rc']
        return [dict(row=int(r0+i), column=int(c0+j), before=self.original[i,j].tolist(),
                     after=q[i,j].tolist()) for i,j in np.argwhere((q != self.original).any(-1))]

    def selected_copy(self):
        """Return a local XYZ copy only for a proposed redraw, otherwise unchanged."""
        name = self.report['selection']
        return (self.previews[name] if name else self.original).copy()


def review(target, inner, outer, center, *, tear=False, host_diagonal=False):
    """Compare the original with two native-grid redraws. Never accept a surface."""
    if type(host_diagonal) is not bool:
        raise ValueError("host_diagonal must be boolean")
    if type(tear) is not bool:
        raise ValueError("tear must be boolean")
    if not all(isinstance(x, Grid) for x in (inner, target, outer)):
        raise ValueError("Three typed grids required")
    if (inner.scan != target.scan or outer.scan != target.scan or
            (inner.turn, outer.turn) != (target.turn-1, target.turn+1)):
        raise ValueError("Expected adjacent ordered turns of one scan")
    pitch, stride, voxel_step = PROFILES[target.scan]
    sl = native_window(target, center)
    original = target.xyz[sl].copy()
    n = len(original)
    anchor = _rim(n, stride)
    origin = [part.start for part in sl]
    reason = []
    result = dict(schema=1, mode='review_only', decision='HOLD', confidence='insufficient',
                  selection=None, reasons=reason, scan=target.scan, pitch_um=pitch,
                  turn=target.turn, center_rc=list(center), origin_rc=origin, stride=stride,
                  input_files=[g.hashes for g in (inner, target, outer)],
                  window_sha256=digest(original), map_sha256=MAP,
                  fixed_points=int(anchor.sum()), automatic_write=False)
    if host_diagonal:
        if target.scan != '20260102150214':
            raise ValueError('The host profile is specific to the v1.3 start pack')
        result['triangulation'] = 'top_right_to_bottom_left'
    proposals = {}
    view = Review(result, original, proposals)
    if tear:
        reason.append('tear_or_intentional_cut')
        return view
    if not target.valid[sl].all():
        reason.append('incomplete_target')
        return view
    if (target.protected[sl] & ~anchor).any():
        reason.append('locked_interior')
        return view
    if np.any(target.protected[sl] & anchor):
        reason.append('locked_rim')
    rim_bad = anchor & ~target.trusted[sl]
    result['unchecked_rim'] = int(rim_bad.sum())
    result['unchecked_rim_rc'] = (np.argwhere(rim_bad) + origin).tolist()
    if rim_bad.any():
        reason.append('untrusted_rim')
    tile = original[::stride, ::stride]
    result['sampled_sha256'] = digest(tile)
    result['unchecked_anchors'] = int(rim_bad[::stride, ::stride].sum())
    step = pitch*voxel_step
    # Catch wrong units or a mislabelled level, while allowing isolated defects.
    for axis in (0, 1):
        typical = np.median(np.linalg.norm(np.diff(original, axis=axis), axis=-1))
        if not .7*voxel_step <= typical <= 1.3*voxel_step:
            raise ValueError('Native grid spacing is inconsistent with the scan')
    for name, w in [('bend', solution(False)), ('ridge', _weights())]:
        sample = complete(tile[None], w)[0]
        q = _expand(original, sample, stride)
        if (not np.array_equal(q[anchor], original[anchor]) or
                not np.array_equal(q[::stride, ::stride], sample)):
            raise ValueError('Native extension changed a fixed or sampled point')
        if not np.isfinite(q).all() or (q < 0).any():
            reason.append('invalid_prediction')
            proposals.clear()
            return view
        proposals[name] = q
    # Native one-point opposing-midpoint update. Opposite estimates must agree.
    # The alternative is only available at an isolated, abrupt deviation.
    k = n//2
    midpoints = np.array([(original[k+i,k+j].astype(float)+original[k-i,k-j])/2
                          for i,j in ((0,1),(1,0),(1,1),(1,-1))])
    estimate = midpoints.mean(0)
    if (np.linalg.norm(estimate - original[k,k]) * pitch >= 30 and
            np.linalg.norm(midpoints - estimate, axis=-1).max() * pitch <= 10):
        spike = original.copy()
        spike[k,k] = estimate
        proposals['point'] = spike
    shapes = dict(original=original, **proposals)
    stack = np.stack(list(shapes.values()))
    gaps, ok, oppose = _measure(stack, inner, outer, pitch, host_diagonal)
    reference = np.median(gaps[0][anchor], axis=0)
    result['metrics'] = {}
    for idx,(name,grid) in enumerate(shapes.items()):
        metrics = _metrics(grid, gaps[idx], ok[idx], oppose[idx], anchor,
                           pitch, step, origin[1], reference, host_diagonal)
        metrics.update(native_sha256=digest(grid), sampled_sha256=digest(grid[::stride,::stride]),
                       move_um=round(float(np.linalg.norm(grid.astype(float)-original,axis=-1).max()*pitch),3))
        result['metrics'][name] = metrics
    original_summary = result['metrics']['original']
    if not (ok[0] & oppose[0])[anchor].all():
        reason.append('unsupported_boundary')
    if np.any(gaps[0][anchor] < 30):
        reason.append('boundary_contact')
    if original_summary['events']:
        reason.append('possible_sheet_switch')
    if not oppose[0].all():
        reason.append('original_not_bracketed')
    if np.any(gaps[0] < 30):
        reason.append('original_near_contact')
    if not ok[0].all():
        reason.append('uncertain_original_neighbours')
    if reason:
        return view
    worst = original_summary['worst_gap_change_um']
    if (not original_summary['flags'] and worst <= 25 and target.trusted[sl].all()):
        result.update(decision='KEEP', confidence='geometry_only')
        reason.append('stable_input')
        return view
    eligible = []
    for name in proposals:
        m = result['metrics'][name]
        err = m['worst_gap_change_um']
        if (not m['flags'] and not m['events'] and err is not None and worst is not None
                and err <= 25 and worst - err >= 20 and m['move_um'] <= 150):
            eligible.append((0 if name == "point" else 1, err, name))
    if not eligible:
        reason.append('no_clear_improvement')
        return view
    # A conservative cross-check. No extrapolating a correction through a switch.
    disagreement = np.linalg.norm(proposals['bend']-proposals['ridge'], axis=-1).max()*pitch
    if disagreement > 25 or (min(eligible)[2] == 'point' and any(
            np.linalg.norm(proposals['point'][k,k]-proposals[m][k,k])*pitch > 25
            for m in ('ridge','bend'))):
        reason.append('solvers_disagree')
        return view
    result.update(decision='REDRAW', confidence='geometry_only', selection=min(eligible)[2])
    reason.append('bounded_preview_needs_ct')
    return view
