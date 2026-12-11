import numpy as np, cv2
_J = _K = None
FA, FB = 168, 193                     # rampa da correção (costura em 179 -> 180 -> 181)
def seam(f, V):
    """V: frame v8 float32 4K. Distribui o salto da costura do v8 (6,0 s) por FA..FB."""
    global _J, _K
    if f < FA or f > FB: return V
    if _J is None:
        _J = cv2.resize(np.load('/root/seam/jump.npy'), (3840, 2160), interpolation=cv2.INTER_CUBIC)
        _K = cv2.resize(np.load('/root/seam/mid.npy'), (3840, 2160), interpolation=cv2.INTER_CUBIC)
    def ss(x): x = min(max(x, 0.0), 1.0); return x * x * (3 - 2 * x)
    if f <= 179:   c = _J * (0.5 * ss((f - FA + 1) / (179 - FA + 1)))
    elif f == 180: c = _K
    else:          c = _J * (-0.5 * ss((FB - f + 1) / (FB - 181 + 1)))
    return np.clip(V + c, 0, 255)
