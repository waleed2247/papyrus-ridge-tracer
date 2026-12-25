"""Estimate the CT tangent in each marching plane using a broad structure tensor."""
import numpy as np
from scipy.ndimage import gaussian_filter, uniform_filter


def pool(a):
    """Three box passes, variance 90 voxels squared on each axis."""
    for _ in range(3):
        uniform_filter(a, size=19, output=a)
    return a


def wide_fields(tile):
    """Tangent from the principal gradient direction in each Y / advance plane."""
    gy = gaussian_filter(tile, 1.2, order=(0,1,0), output=np.float32)
    yy = pool(gy*gy)
    yy += 1.
    for name, deriv in (("z",(1,0,0)), ("x",(0,0,1))):
        g = gaussian_filter(tile, 1.2, order=deriv, output=np.float32)
        yy_minus_ii = yy - pool(g*g)
        g *= gy
        twice_yi = pool(g)
        twice_yi *= 2.
        # Rotate the Y axis toward the principal gradient and take the
        # perpendicular in (advance, Y). Reject nearly vertical slopes by clipping.
        angle = np.arctan2(twice_yi, yy_minus_ii)
        np.clip(angle, -2*np.arctan(1.6), 2*np.arctan(1.6), out=angle)
        angle *= -.5
        np.tan(angle, out=angle)
        yield name, angle.transpose((0,2,1) if name=="z" else (2,0,1))
        del angle, twice_yi, yy_minus_ii, g
