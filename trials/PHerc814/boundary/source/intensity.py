"""Guard interpolation roundoff before validation. Preserve NaNs for missing data."""
import numpy as np
def u8_range(values):
    x=np.asarray(values,float)
    if (x > 255 + 1.e-12).any() or (x < -1.e-12).any():
        raise ValueError('CT interpolation outside source range')
    return np.clip(x,0.,255.)
