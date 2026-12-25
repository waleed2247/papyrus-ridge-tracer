"""Split thin contacts, reconnect coherent ridges and interpolate short gaps.

Read one binary ScrollGT mask in ZYX order. The added mask identifies every
inferred foreground voxel. All labels and bridges are hypotheses for review.
"""

import argparse
from pathlib import Path
import sys

import numpy as np
from scipy import ndimage as ndi
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ridge.trace import load_mask, tracks


def split_contacts(mask):
    """Regrow substantial, one-voxel-eroded cores within each parent component."""
    connected = np.ones((3, 3, 3), bool)
    labels, count = ndi.label(mask, connected)
    # Treat the cube boundary as censored. Erosion uses the six face neighbours.
    core = ndi.binary_erosion(mask, border_value=1)
    ids, n = ndi.label(core, connected)
    locations = np.argwhere(core)
    del core
    index = ids[tuple(locations.T)]
    del ids
    use = np.bincount(index, minlength=n + 1)[index] >= 40
    locations, index = locations[use], index[use]
    parent = labels[tuple(locations.T)]
    lookup = np.zeros(n + 1, int)
    lookup[index] = parent
    split = np.bincount(lookup, minlength=count + 1) > 1
    split[0] = False
    use = split[parent]
    if not use.any():
        return labels
    # At most 512^3. A fourth-axis step of 1000 exceeds the spatial diagonal,
    # so no nearest-core assignment can cross a parent component boundary.
    tree = cKDTree(np.column_stack([locations[use], parent[use].astype(np.int64) * 1000]))
    kept = index[use]
    del locations, index, parent
    for z in range(0, len(mask), 16):
        block = labels[z:z + 16]
        local = np.argwhere(split[block])
        if not len(local):
            continue
        points = local + [z, 0, 0]
        group = block[tuple(local.T)]
        nearest = tree.query(np.column_stack([points, group.astype(np.int64) * 1000]))[1]
        block[tuple(local.T)] = count + kept[nearest]
    return labels


def coalesce(labels, a, b):
    """Union the labels at either end of supported links. Keep zero separate."""
    if not len(a):
        return labels
    if np.any(a <= 0) or np.any(b <= 0):
        raise ValueError('Ridge links must start and end on foreground')
    size = int(labels.max()) + 1
    graph = coo_matrix((np.ones(len(a)), (a, b)), shape=(size, size))
    _, ids = connected_components(graph, directed=False)
    return ids[labels]


def match_tips(chains):
    """Greedily match disjoint, outward-facing tips of distinct ridge chains."""
    tips, tangents = [], []
    for chain in chains:
        for sign in (1, -1):
            samples = chain[::sign][:14]
            time = np.arange(len(samples), dtype=float) - (len(samples) - 1) / 2
            outward = -time @ samples
            tangents.append(outward / np.linalg.norm(outward))
            tips.append(samples[0])
    tips, tangents = np.asarray(tips), np.asarray(tangents)
    i, j = cKDTree(tips).query_pairs(52, output_type='ndarray').T
    delta = tips[j] - tips[i]
    distance = np.linalg.norm(delta, axis=1)
    forward = (delta * tangents[i]).sum(1)
    backward = (-delta * tangents[j]).sum(1)
    agreement = -(tangents[i] * tangents[j]).sum(1)
    err1 = np.linalg.norm(delta - tangents[i] * forward[:, None], axis=1)
    err2 = np.linalg.norm(delta + tangents[j] * backward[:, None], axis=1)
    cost = (err1 + err2) / 2 + 3 * (1 - agreement) + distance * .07
    valid = ((i // 2 != j // 2) & (forward > 0) & (backward > 0)
             & (agreement > .5))
    used = set()
    bridges = []
    for k in np.argsort(cost, kind='stable'):
        if not valid[k] or i[k] in used or j[k] in used:
            continue
        # A nearer-cost rival beyond the interpolation limit still vetoes
        # a weaker choice at either tip.
        used.update([i[k], j[k]])
        if cost[k] < 8 and distance[k] <= 40:
            axis = np.linspace(tips[i[k]], tips[j[k]], int(distance[k] * 2) + 2)
            bridges.append(np.rint(axis).astype(int))
    return bridges


def repair(mask):
    """Return int32 provisional IDs and a Boolean map of inferred foreground."""
    if (mask.dtype != bool or mask.ndim != 3
            or min(mask.shape) < 1 or max(mask.shape) > 512):
        raise ValueError('Expected a nonempty Boolean ZYX volume up to 512 per axis')
    p, l = tracks(mask)
    labels = split_contacts(mask)
    if not len(p):
        return labels, np.zeros_like(mask)

    # Reunite cores traversed by an uninterrupted oriented ridge chain.
    order = np.argsort(l, kind='stable')
    points, chain = p[order], l[order]
    path = labels[tuple(points.T)]
    same = chain[1:] == chain[:-1]
    labels = coalesce(labels, path[:-1][same], path[1:][same])
    bridges = match_tips(np.split(points, np.where(~same)[0] + 1))
    if not bridges:
        return labels, np.zeros_like(mask)

    start = labels[tuple(np.array([b[0] for b in bridges]).T)]
    end = labels[tuple(np.array([b[-1] for b in bridges]).T)]
    labels = coalesce(labels, start, end)
    # Draw a 2.5 voxel radius tube along each connection, keeping the original
    # mask and higher-ranked interpolations intact at any conflicting voxel.
    offsets = np.mgrid[-2:3, -2:3, -2:3].reshape(3, -1).T
    offsets = offsets[(offsets ** 2).sum(1) <= 2.5 ** 2]
    for line in bridges:
        tube = (line[:, None, :] + offsets).reshape(-1, 3)
        tube = tube[((tube >= 0) & (tube < labels.shape)).all(1)]
        tube = tube[labels[tuple(tube.T)] == 0]
        labels[tuple(tube.T)] = labels[tuple(line[0])]
    return labels, (labels > 0) & ~mask


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mask', type=Path)
    parser.add_argument('out', type=Path, help='a new output directory')
    args = parser.parse_args()
    if args.out.exists():
        parser.error('Use a fresh output directory')
    mask = load_mask(args.mask)
    labels, added = repair(mask)
    if labels.dtype != np.int32 or not np.array_equal(labels > 0, mask | added):
        raise RuntimeError('Unexpected label type or foreground change')
    args.out.mkdir(parents=True, exist_ok=False)
    np.save(args.out / 'labels.npy', labels, allow_pickle=False)
    np.savez_compressed(args.out / 'added.npz', shape=added.shape,
                        packed=np.packbits(added))
    print('original', int(mask.sum()), 'added', int(added.sum()))


if __name__ == '__main__':
    main()
