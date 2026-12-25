"""CPU tracer for binary 3D papyrus masks. No labels or target coordinates are used."""
import argparse
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def _directions(field, points, axis):
    """Best four-sample chord through each point among 121 candidate slopes."""
    basis = np.eye(3, dtype=int)
    uv = np.mgrid[-5:6, -5:6].reshape(2, -1).T
    vectors = uv @ np.delete(basis, axis, axis=0) + 5 * basis[axis]
    strides = np.array(field.strides) // field.itemsize
    estimates = np.empty((len(points), 3))
    support = np.empty(len(points))
    for start in range(0, len(points), 4096):
        sl = slice(start, start + 4096)
        p = points[sl]
        score = np.zeros((len(p), len(vectors)), np.float32)
        for shift in (-2, -1, 1, 2):
            offsets = shift * vectors
            ix = (p @ strides)[:, None] + offsets @ strides
            valid = np.ones(ix.shape, bool)
            for j, size in enumerate(field.shape):
                x = p[:, None, j] + offsets[None, :, j]
                valid &= (x >= 0) & (x < size)
            sampled = field.ravel().take(ix, mode='clip')
            # A cube face censors evidence. Discount the center response there.
            score += np.where(valid, sampled, field[tuple(p.T)][:, None] * .7)
        winner = np.argmax(score, axis=1)
        support[sl] = score[np.arange(len(p)), winner]
        estimates[sl] = vectors[winner] / 5
    return support, estimates


def detect(mask):
    """Find cross-section density maxima, then choose the better supported family."""
    density = ndi.gaussian_filter(mask.astype(np.float32), 1.75)
    peaks = []
    for axis in range(3):
        size = [3, 3, 3]
        size[axis] = 1
        high = density == ndi.maximum_filter(density, size)
        peaks.append(np.argwhere(high & mask & (density > .14)))
    # Assumes approximately vertical fibers and one principal transverse direction.
    axes = [0, 2 if len(peaks[2]) > len(peaks[1]) else 1]
    for index, axis in enumerate(axes):
        p = peaks[axis]
        family, tangent = _directions(density, p, axis)
        competitor, _ = _directions(density, p, axes[1-index])
        keep = family > competitor
        yield axis, p[keep], tangent[keep]


def _chains(n, i, j, cost):
    """Greedily choose one successor and one predecessor. Return groups and edges."""
    outgoing = np.zeros(n, bool)
    incoming = np.zeros(n, bool)
    chosen = []
    for k in np.argsort(cost, kind='stable'):
        if outgoing[i[k]] or incoming[j[k]]:
            continue
        outgoing[i[k]] = incoming[j[k]] = True
        chosen.append(k)
    a, b = i[chosen], j[chosen]
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n))
    _, labels = connected_components(graph, directed=False)
    return labels, a, b


def tracks(mask):
    """Build short oriented chains across consecutive and nearby slices."""
    points, ids = [], []
    offset = 1
    for axis, p, directions in detect(mask):
        order = np.argsort(p[:, axis], kind='stable')
        p, v = p[order], directions[order]
        weighted = p.copy()
        weighted[:, axis] *= 4
        i, j = cKDTree(weighted).query_pairs(12, output_type='ndarray').T
        step = p[j, axis] - p[i, axis]
        residual = (p[j] - p[i]) - step[:, None] * (v[i]+v[j]) * .5
        cost = np.linalg.norm(residual, axis=1)
        cost += .5 * np.linalg.norm(v[i]-v[j], axis=1) + .7 * (step-1)
        valid = (step > 0) & (cost < 2.4)
        labels, _, _ = _chains(len(p), i[valid], j[valid], cost[valid])
        keep = np.bincount(labels)[labels] >= 7
        points.append(p[keep])
        ids.append(labels[keep] + offset)
        offset += labels.max(initial=-1) + 1
    return np.vstack(points), np.concatenate(ids)


def link(p, labels):
    """Join compatible ends and insert guide samples across the candidate gap."""
    _, idx = np.unique(labels, return_inverse=True)
    ordered = p[np.argsort(idx, kind='stable')].astype(float)
    chains = np.split(ordered, np.cumsum(np.bincount(idx))[:-1])

    def ends(sign):
        parts = [chain[::sign][:12] for chain in chains]
        tip = np.array([part[0] for part in parts])
        ray = tip - np.array([part[-1] for part in parts])
        return tip, ray / np.linalg.norm(ray, axis=1, keepdims=True)

    start, u = ends(1)
    end, v = ends(-1)
    neighbors = cKDTree(end).sparse_distance_matrix(
        cKDTree(start), 26, output_type='coo_matrix')
    i, j = neighbors.row, neighbors.col
    delta = start[j] - end[i]
    along = (delta * v[i]).sum(1)
    back = (-delta * u[j]).sum(1)
    cosine = -(u[j] * v[i]).sum(1)
    err1 = np.linalg.norm(delta - along[:, None]*v[i], axis=1)
    err2 = np.linalg.norm(delta + back[:, None]*u[j], axis=1)
    cost = .5*(err1+err2) + 2*(1-cosine) + .05*neighbors.data
    valid = (cosine > .55) & (along > -2) & (back > -2) & (cost < 7)
    joined, a, b = _chains(len(chains), i[valid], j[valid], cost[valid])
    guide = [p]
    ids = [joined[idx]]
    for src, dst in zip(a, b):
        count = int(np.linalg.norm(end[src]-start[dst]))
        guide.append(np.linspace(end[src], start[dst], count+2)[1:-1])
        ids.append(np.full(count, joined[src], int))
    return np.vstack(guide), np.concatenate(ids) + 1


def smooth(p, labels):
    """Smooth along each short chain's first principal component."""
    order = labels.argsort(kind='stable')
    p, labels = p[order], labels[order]
    smoothed = []
    for v in np.split(p, np.flatnonzero(labels[1:] != labels[:-1])+1):
        principal = np.linalg.eigh(np.cov(v.T))[1][:, -1]
        v = v[np.argsort(v @ principal, kind='stable')]
        n = min(len(v)-1, 9)
        left = 2*v[0] - v[n:0:-1]
        right = 2*v[-1] - v[-2:-n-2:-1]
        pad = np.vstack([left, v, right])
        smoothed.append(ndi.gaussian_filter1d(pad, 3, axis=0)[n:-n])
    return np.vstack(smoothed), labels


def trace(mask):
    """Label all foreground voxels. Also return an unresolved-region mask."""
    mask = np.asarray(mask)
    if mask.dtype != bool or mask.ndim != 3:
        raise ValueError('require 3D Boolean array in ZYX order')
    p, labels = tracks(mask)
    if not len(p):
        return ndi.label(mask, np.ones((3,3,3)))[0], mask.copy()
    p, labels = smooth(*link(p, labels))
    tree = cKDTree(p)
    result = np.zeros(mask.shape, np.int32)
    extended = np.r_[labels, 0]
    for z in range(0, mask.shape[0], 8):
        block = mask[z:z+8]
        pos = np.argwhere(block)
        pos[:, 0] += z
        d, j = tree.query(pos, distance_upper_bound=7, k=12)
        near = extended[j]
        first = near[:, 0].copy()
        rival = np.where(near != first[:, None], d, np.inf).min(1)
        first[rival < d[:, 0] + .75] = 0
        result[tuple(pos.T)] = first
    # Preserve the input footprint. Unassigned components are separate fragments,
    # never labeled as part of a nearby confident track.
    unknown = (result == 0) & mask
    cc, _ = ndi.label(unknown, np.ones((3, 3, 3)))
    result[unknown] = cc[unknown] + labels.max()
    return result, unknown


def load_mask(path):
    with np.load(path, allow_pickle=False) as f:
        shape = tuple(map(int, f['shape']))
        if len(shape) != 3 or min(shape) < 1 or max(shape) > 512:
            raise ValueError('invalid cube bounds')
        bits = np.unpackbits(f['packed'])
        if len(bits) != 8*((np.prod(shape)+7)//8):
            raise ValueError('invalid mask length')
        return bits[:np.prod(shape)].astype(bool).reshape(shape)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mask', type=Path, help='ScrollGT mask.npz')
    cli.add_argument('output', type=Path, help='output directory for labels and unresolved mask')
    args = cli.parse_args()
    mask = load_mask(args.mask)
    labels, unknown = trace(mask)
    if not np.array_equal(mask, labels > 0):
        raise RuntimeError('input foreground changed')
    args.output.mkdir(exist_ok=True, parents=True)
    np.save(args.output / 'labels.npy', labels)
    np.savez_compressed(args.output / 'unresolved.npz', shape=unknown.shape, packed=np.packbits(unknown))
    print('foreground', mask.sum(), 'unresolved', unknown.sum())
