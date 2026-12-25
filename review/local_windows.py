"""Rank short Ridge windows on a registered local mask and CT, with no annotations."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

import numpy as np

from center_inputs import ROOT, trace, check, export, parse_nml, packed_mask
from export_centers import sidecar
from reproduce import digest, inspect_output
from scan_windows import scan, rank, propose


def trace_three(source, run):
    """Private subprocess. Keep the detector switch out of the caller's interpreter."""
    import axis_diagnostic as axes

    if Path.cwd().resolve() != ROOT or run.exists():
        raise ValueError('Expected a fresh output in a worker launched from the repository')
    mask = axes.tracer.load_mask(source)
    axes.tracer.detect = axes.all_directions
    try:
        labels, unresolved = axes.trace_v2(mask)
    finally:
        axes.tracer.detect = axes.NATIVE
    run.mkdir()
    np.save(run / 'labels.npy', labels, allow_pickle=False)
    np.savez_compressed(run / 'unresolved.npz', shape=mask.shape, packed=np.packbits(unresolved))


def predict(source, run, detector, side):
    if detector == 'native':
        return trace(source, run, 'ridge')
    if detector != 'three':
        raise ValueError('Unknown detector')
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    # Worker runs from the repository root, even when the CLI is called elsewhere.
    if 'PYTHONPATH' in env:
        env['PYTHONPATH'] = os.pathsep.join(str(Path(p).resolve()) for p in
                                             env['PYTHONPATH'].split(os.pathsep) if p)
    subprocess.run([sys.executable, '-B', str(Path(__file__).resolve()), '--trace-three',
                    str(source.resolve()), str(run.resolve())], cwd=ROOT, env=env, check=True)
    return inspect_output(run, source, side, 'ridge')


def save_subset(full, destination, seeds, selected):
    """Keep source tree and node IDs. The selected ranges are contiguous and ranked."""
    root = ET.parse(full).getroot()
    trees = {int(t.attrib['id']): t for t in root.findall('thing')}
    for t in trees.values():
        root.remove(t)
    for q in selected:
        tree = trees[q.seed]
        ids = set(seeds.fibers[q.seed-1].node_ids[q.start:q.stop].tolist())
        for node in tree.findall('nodes/node'):
            if int(node.attrib['id']) not in ids:
                tree.find('nodes').remove(node)
        for edge in tree.findall('edges/edge'):
            if not {int(edge.attrib[k]) for k in ('source', 'target')} <= ids:
                tree.find('edges').remove(edge)
        root.append(tree)
    ET.ElementTree(root).write(destination, encoding='utf-8', xml_declaration=True)
    restored = parse_nml(destination, origin_zyx=seeds.origin_zyx)
    if (len(restored.fibers) != len(selected) or restored.scale_um != seeds.scale_um
            or restored.origin_zyx != seeds.origin_zyx):
        raise ValueError('Unexpected crop frame or path count')
    if len({q.label for q in selected}) != len(selected):
        raise ValueError('Duplicate predicted label')
    for f, q in zip(restored.fibers, selected):
        src = seeds.fibers[q.seed-1]
        n = q.stop-q.start
        if (f.id != src.id or f.name != src.name or n<3
                or not np.array_equal(f.coords, src.coords[q.start:q.stop])
                or not np.array_equal(f.node_ids, src.node_ids[q.start:q.stop])
                or not np.array_equal(f.edges, np.column_stack((np.arange(n-1), np.arange(1,n))))
                or np.linalg.norm(f.coords[0]-f.coords[-1]) < 50):
            raise ValueError('Selected range did not round-trip')
    return restored


def local(mask, ct, out, *, name, dataset, voxel_um, confirm_aligned, detector='native', count=10):
    m = re.fullmatch(r's\d+_(\d+)_(\d+)_(\d+)_(\d+)', name)
    if (not m or not confirm_aligned or voxel_um != 7.91 or count < 1
            or detector not in ('native', 'three') or not dataset.strip() or not dataset.isprintable()):
        raise ValueError('Require a named, aligned 7.91 µm crop and positive count')
    z, y, x, side = map(int, m.groups())
    if not 1 <= side <= 512 or out.exists() or out.is_symlink():
        raise ValueError('Use a fresh output path and a cube of at most 512 voxels per side')
    if ct.suffix != '.npy':
        raise ValueError('Expected a .npy CT file')
    raw = np.load(ct, mmap_mode='r', allow_pickle=False)
    if (raw.shape != (side,)*3 or raw.dtype not in (np.uint8, np.uint16)
            or not raw.flags.c_contiguous):
        raise ValueError('Expected C-order, ZYX uint8 or uint16 CT matching the side')
    ct_sha = digest(ct)
    frame = dict(cube=name, shape=[side]*3, origin_zyx=[z,y,x], voxel_size_um=voxel_um)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        folder = Path(tmp)
        run, stage = folder/'prediction', folder/'result'
        stage.mkdir()
        full, subset = stage/'full.nml', stage/'windows.nml'
        source = folder/'mask.npz'
        copyfile(mask, source)
        (folder/'meta.json').write_text(json.dumps(frame))
        binary = packed_mask(source, (side,)*3)
        if not binary.any():
            raise ValueError('Mask has no foreground')
        del binary
        prediction = predict(source, run, detector, side)
        export(folder, run, full, dataset)
        check(folder, run, full, dataset)
        seeds = parse_nml(full, origin_zyx=(z,y,x))
        binary = packed_mask(source, (side,)*3).view('u1')
        volume = raw if raw.dtype==np.uint8 else (raw // 257).astype(np.uint8)
        choices = rank(scan(seeds, binary, volume), count)
        if not choices:
            raise ValueError('No eligible 50-voxel windows')
        restored = save_subset(full, subset, seeds, choices)
        options, records = {}, []
        for q in choices:
            points, reset = propose(q, seeds, binary, volume)
            options[q.seed] = {'combined': points}
            records.append(dict(**asdict(q), endpoints_reset=reset))
        if ct_sha != digest(ct) or digest(mask) != digest(source):
            raise ValueError('Inputs changed during processing')
        frame.update(dataset=dataset, detector=detector, sha256=ct_sha, ct_sha256=ct_sha,
                     mask_sha256=digest(source), nml_sha256=digest(subset),
                     source_nml_sha256=digest(full), model_sha256=digest(ROOT/'review/profiles.json'),
                     prediction=prediction, count_requested=count, count_returned=len(choices))
        doc = sidecar(name, restored, options, frame=frame)
        doc.update(detector=detector, mask_sha256=frame['mask_sha256'],
                   source_nml_sha256=frame['source_nml_sha256'], model_sha256=frame['model_sha256'])
        for file, content in [('frame.json',frame), ('choices.json',records), ('centers.json',doc)]:
            (stage/file).write_text(json.dumps(content, indent=2, allow_nan=False)+'\n')
        if out.exists() or out.is_symlink():
            raise FileExistsError(out)
        stage.rename(out)
    return [q.seed for q in choices]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('mask','ct','out'):
        parser.add_argument(key, type=Path)
    parser.add_argument('--name', required=True, help='sN_Z_Y_X_SIDE with full-resolution voxel origin')
    parser.add_argument('--dataset', required=True, help='WEBKNOSSOS dataset name')
    parser.add_argument('--voxel-um', type=float, required=True)
    parser.add_argument('--confirm-aligned', action='store_true', required=True)
    parser.add_argument('--detector', choices=('native','three'), default='native')
    parser.add_argument('--count', type=int, default=10)
    print('UNREVIEWED seeds', local(**vars(parser.parse_args())))


if __name__ == '__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--trace-three':
        trace_three(Path(sys.argv[2]), Path(sys.argv[3]))
    else:
        main()
