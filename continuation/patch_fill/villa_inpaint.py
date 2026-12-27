"""Local harness for Villa's optional vc_tifxyz2obj --inpaint kernel."""
from pathlib import Path
import ctypes
import numpy as np

def _load():
    fn = ctypes.CDLL(str(Path(__file__).resolve().with_name('libvilla_inpaint.so'))).villa_inpaint
    fn.argtypes = [np.ctypeslib.ndpointer(dtype=np.float32, ndim=3,
                  flags=('C_CONTIGUOUS', 'ALIGNED', 'WRITEABLE')), ctypes.c_int, ctypes.c_int]
    fn.restype = ctypes.c_int
    return fn

_kernel = _load()

def fill(tile,center=False):
    """Fill the entire rectangular centre, retaining the two-cell rim and optional centre.

    Input and output are H by W by 3 XYZ arrays in native voxel units. Results are
    float32, matching vc::core::util::inpaintSurfaceHoles. Does not modify tile.
    """
    a = np.asarray(tile)
    if a.ndim != 3 or a.shape[2] != 3 or min(a.shape[:2]) < 5:
        raise ValueError('expected at least 5 by 5 XYZ grid')
    out = np.full(a.shape, -1., np.float32)
    keep = np.ones(a.shape[:2], bool)
    keep[2:-2,2:-2] = False
    if center: keep[a.shape[0]//2,a.shape[1]//2]=True
    known = a[keep].astype(np.float32)
    if not np.isfinite(known).all() or (known[:,0] == -1).any():
        raise ValueError('invalid rim')
    out[keep] = known
    filled = _kernel(out, *out.shape[:2])
    if (filled != (~keep).sum() or not np.isfinite(out).all()
        or (out[:,:,0] == -1).any() or not np.array_equal(out[keep], known)):
        raise RuntimeError('Villa hole count, coordinate or rim check failed')
    return out
