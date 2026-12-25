"""Development tracer using compact-component preservation and guide support."""
from pathlib import Path
import sys
import argparse

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ridge.trace import load_mask, tracks, link, smooth, cKDTree


def compact_components(mask):
    """Preserve narrow components with no broad sections as single instances."""
    cc, n = ndi.label(mask, np.ones((3, 3, 3)))
    pos = np.argwhere(mask)
    index = cc[mask]
    counts = np.bincount(index)
    mean = np.zeros((n+1, 3))
    for i in range(3):
        mean[1:, i] = np.bincount(index, pos[:, i])[1:] / counts[1:]
    points = pos - mean[index]
    cov = np.zeros((n+1, 3, 3))
    for i in range(3):
        for j in range(i, 3):
            values = np.bincount(index, points[:, i] * points[:, j])
            cov[1:, i, j] = cov[1:, j, i] = values[1:] / counts[1:]
    axes = np.linalg.eigh(cov)[1][:, :, -1]
    projection = np.sum(points * axes[index], axis=1)
    minimum = np.full(n+1, np.inf)
    np.minimum.at(minimum, index, projection)
    # Estimate the thickest cross-section within a five-voxel axial band.
    band = ((projection-minimum[index]) // 5).astype(int)
    stride = int(band.max(initial=0)+1)
    keys, group = np.unique(index*stride + band, return_inverse=True)
    sizes = np.bincount(group)
    centroids = np.stack([np.bincount(group, points[:, i]) / sizes
                          for i in range(3)], axis=1)
    distances = np.linalg.norm(points - centroids[group], axis=1)
    width = np.zeros(n+1)
    area = np.zeros(n+1)
    np.maximum.at(width, index, distances)
    np.maximum.at(area, keys // stride, sizes / 5.)
    keep = (width < 20) & (area < 100)
    keep[0] = False
    return cc, keep


def trace_v2(mask):
    """Retain foreground and flag unresolved fragments as in the v1 tracer."""
    if mask.ndim != 3 or mask.dtype != bool:
        raise ValueError('expected a 3D Boolean mask')
    cc, keep = compact_components(mask)
    p, labels = tracks(mask)
    if not len(p):
        return cc, mask.copy()
    p, labels = smooth(*link(p, labels))
    tree = cKDTree(p)
    result = np.zeros(mask.shape, np.int32)
    extended = np.r_[labels, 0]
    # A small preference for long tracks limits fragmentation by short spurs.
    scale = (np.maximum(np.bincount(labels), 10)/100.) ** (-.15)
    preserve = keep[cc]
    result[preserve] = labels.max() + cc[preserve]
    for z in range(0, mask.shape[0], 8):
        pos = np.argwhere(mask[z:z+8] & ~preserve[z:z+8])
        if len(pos) == 0:
            continue
        pos[:, 0] += z
        d, j = tree.query(pos, distance_upper_bound=7, k=12)
        near = extended[j]
        weighted = d*scale[near]
        first = near[np.arange(len(pos)), np.argmin(weighted, axis=1)]
        rival = np.where(near != first[:, None], weighted, np.inf).min(1)
        first[rival < weighted.min(1)+.6] = 0
        result[tuple(pos.T)] = first
    unknown = (result == 0) & mask
    rest, _ = ndi.label(unknown, np.ones((3,3,3)))
    result[unknown] = result.max() + rest[unknown]
    return result, unknown


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mask', type=Path)
    parser.add_argument('out', type=Path)
    args = parser.parse_args()
    mask = load_mask(args.mask)
    labels, unknown = trace_v2(mask)
    if not np.array_equal(mask, labels > 0):
        raise RuntimeError('foreground changed')
    args.out.mkdir(parents=True, exist_ok=True)
    np.save(args.out/'labels.npy', labels)
    np.savez_compressed(args.out/'unresolved.npz', shape=unknown.shape, packed=np.packbits(unknown))
