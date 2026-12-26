"""Small tests with no hand traces and no network access."""
import numpy as np
from recover import N, Z, edit, height
from surface import RAD, U, V


def test():
    seed = np.array([500, 500, 600])
    base = np.where((RAD <= 300)[..., None],
                    seed+np.stack([U, V, 0*V], -1), -1).astype('<f4')
    z = np.arange(-Z, Z+1)[None, None, :]
    a = np.cos(np.arange(N)[:, None, None]*2*np.pi/N)
    radius = np.arange(121)[None, :, None]*2.5
    for rise in (0., .24):
        p = np.exp(-.5*((z-rise*a*radius)/2.5)**2)
        q = edit(seed, base, np.eye(3), (180*p+40).astype('u1'))
        assert np.array_equal(q[..., 0:2], base[..., 0:2])
        assert np.array_equal(q[60, 60], seed)
        assert np.array_equal(q[base[..., 0]<0], base[base[..., 0]<0])
        assert np.all(np.isfinite(q))
        assert np.max(np.linalg.norm(q-base, axis=2)) <= 38.001
        if rise == 0:
            assert np.array_equal(base, q)
        else:
            assert q[60, 80, 2] > 610 and q[60, 40, 2] < 590
    print('Flat and tilted sheet checks passed.')


if __name__ == '__main__':
    test()
