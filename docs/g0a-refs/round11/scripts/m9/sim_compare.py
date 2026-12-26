#!/usr/bin/env python3
"""Side-by-side CPU calibration strips for wet_ground v3 (not WebGL captures).

  previews/sim_compare_showA_plain_vs_burst.png  plain R10 show | showRefl 1.8 | showRefl 1.8 + burst 0.8
  previews/sim_compare_ring_on_vs_off.png        ringGain 1.0 (R10) | ringGain 0.55 | ringGain 0.0
Deterministic; re-running overwrites bit-identical PNGs.
"""
import os
import numpy as np
from PIL import Image
import sim_preview as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PREV = os.path.join(ROOT, "previews")
os.makedirs(PREV, exist_ok=True)

CAM = (6.0, 6.5, 0.0); YAW = 247.0; PITCH = -3.0; T = 3.7; STATE = (1, 0, 0, 0)
ANCHOR = (-537.0, -310.0)   # WET_GROUND_BURST_ANCHORS stadium (aligned with the spire-pose view)


def panel(tune, show=(0.0, 0.0, 0), burst=None):
    W, H = 480, 270
    Px, Pz, valid, (dx, dy, dz) = S.ray_grid(CAM, YAW, PITCH, W, H, 55.0)
    col, _dbg = S.shade(Px, Pz, CAM, T, STATE, v2=True, v3=True, tune=tune, show=show, burst=burst)
    col = np.where(valid[:, :, None], col.reshape(H, W, 3), 0.0)
    rlen = np.sqrt(dx * dx + dy * dy + dz * dz)
    gcol = np.array([0.008, 0.010, 0.016])[None, None, :] * np.clip(
        0.55 + 0.45 * (-dy / np.maximum(rlen, 1e-6))[:, :, None], 0, 1)
    gcol = np.where(valid[:, :, None], gcol, 0.0)
    return (S.srgb(S.aces(gcol + col)) * 255.0 + 0.5).astype(np.uint8)


def strip(panels, path):
    img = np.concatenate(panels, axis=1)
    Image.fromarray(img).save(path)
    print("wrote", os.path.relpath(path, ROOT), img.shape)


def main():
    tint = S.SHOW_TINTS[0]
    burst = {"energy": 0.8, "x": ANCHOR[0], "z": ANCHOR[1], "tint": tint}
    a = panel(S.TUNE_R10MAIN, show=(0.95, 0.40, 0))
    b = panel({**S.TUNE_R10MAIN, "showRefl": 1.8}, show=(0.95, 0.40, 0))
    c = panel({**S.TUNE_R10MAIN, "showRefl": 1.8}, show=(0.95, 0.40, 0), burst=burst)
    strip([a, b, c], os.path.join(PREV, "sim_compare_showA_plain_vs_burst.png"))

    d = panel({**S.TUNE_R10MAIN, "ringGain": 1.0})
    e = panel({**S.TUNE_R10MAIN, "ringGain": 0.55})
    f = panel({**S.TUNE_R10MAIN, "ringGain": 0.0})
    strip([d, e, f], os.path.join(PREV, "sim_compare_ring_on_vs_off.png"))


if __name__ == "__main__":
    main()
