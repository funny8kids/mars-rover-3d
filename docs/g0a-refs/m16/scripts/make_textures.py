#!/usr/bin/env python3
"""Forge the overhead_crane PBR texture set (deterministic, numpy + PIL only).

Outputs (in <member>/tex):
  truss_col.png   512x512 RGB   cool painted structural steel (grey) for material `overhead_crane`
  truss_nrm.png   512x512 RGB   tangent-space normal: plate seams, rivet heads, weld ripple
  trim_col.png    512x512 RGB   safety vermilion machinery paint for material `overhead_crane_trim`
  trim_nrm.png    512x512 RGB   tangent-space normal: hatch seams, bolt heads, cast ripple
  paint_rgh.png   512x512 L     roughness field shared by both painted materials
  crane_decal.png 512x128 RGB   data plate "RSB CR-03 / SWL 12.5 t" + hazard chevrons

Tile scale: truss = 1.6 m per UV repeat (320 px/m); trim = 1.2 m (427 px/m);
decal = 1.6 m x 0.4 m at 320 px/m.  All noise is FFT-synthesised, hence periodic:
the maps tile with no visible seam at the UV repeat.
"""
import os, sys, math
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex')
os.makedirs(OUT, exist_ok=True)
S = 512

def periodic_noise(seed, beta=2.2, lo=1.0, hi=64.0):
    """Seamless 2-D noise: random spectrum * f^-beta, inverse FFT, mean 0 std 1."""
    rng = np.random.default_rng(seed)
    fx = np.fft.fftfreq(S)[:, None] * S
    fy = np.fft.fftfreq(S)[None, :] * S
    f = np.sqrt(fx * fx + fy * fy)
    f[0, 0] = 1.0
    amp = np.where((f >= lo) & (f <= hi), f ** (-beta), 0.0)
    amp[0, 0] = 0.0
    ph = rng.uniform(0, 2 * np.pi, (S, S))
    spec = amp * np.exp(1j * ph)
    n = np.real(np.fft.ifft2(spec))
    n = (n - n.mean()) / (n.std() + 1e-9)
    return n

def linear_to_srgb_approx(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)

def srgb_to_linear(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, np.power((c + 0.055) / 1.055, 2.4))

def rgb_to_float(arr):
    return np.asarray(arr, dtype=np.float64) / 255.0

# ----------------------------------------------------------------------------
# shared height-field furniture (periodic)
# ----------------------------------------------------------------------------
def seam_mask(grid_px, width=1.6, hl=0.9):
    """Seams at every multiple of grid_px (wraps). Returns (groove, highlight) masks."""
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    dx = np.minimum(xx % grid_px, grid_px - (xx % grid_px))
    dy = np.minimum(yy % grid_px, grid_px - (yy % grid_px))
    d = np.minimum(dx, dy)
    groove = np.exp(-(d / width) ** 2)
    # highlight sits on the +side of the groove (directional bevel read)
    hx = np.minimum((xx - hl) % grid_px, grid_px - ((xx - hl) % grid_px))
    hy = np.minimum((yy - hl) % grid_px, grid_px - ((yy - hl) % grid_px))
    high = np.exp(-(np.minimum(hx, hy) / (width * 0.8)) ** 2)
    return groove, high

def rivet_map(seed, spacing=32, rows_per_tile=2, r=2.3):
    """Rivet domes on rows offset from the seams; returns height field + mask."""
    rng = np.random.default_rng(seed)
    h = np.zeros((S, S), dtype=np.float64)
    m = np.zeros((S, S), dtype=np.float64)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float64)
    step = S // rows_per_tile
    for k in range(rows_per_tile):
        y0 = (k * step + 10) % S
        xoff = (k * spacing // 2) % spacing
        for i in range(S // spacing):
            x0 = (i * spacing + xoff + rng.integers(-1, 2)) % S
            y1 = (y0 + rng.integers(-1, 2)) % S
            dx = (xx - x0 + S / 2) % S - S / 2
            dy = (yy - y1 + S / 2) % S - S / 2
            rr = np.sqrt(dx * dx + dy * dy)
            dome = np.clip(1.0 - (rr / r) ** 2, 0, 1)
            m = np.maximum(m, np.clip((r - rr) / 1.0, 0, 1))
            h += dome * 0.9
    return h, m

def height_to_normal(h, strength=2.2):
    """Periodic central-difference normal (OpenGL / glTF: +Y up)."""
    dhdu = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5
    dhdv = -(np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * 0.5  # image y down -> v up
    nx = -dhdu * strength
    ny = -dhdv * strength
    nz = np.ones_like(h)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    n = np.stack([nx / ln, ny / ln, nz / ln], axis=-1)
    return np.clip((n * 0.5 + 0.5) * 255.0 + 0.5, 0, 255).astype(np.uint8)

def over(base, color, mask):
    """Alpha-over an RGB colour (0..1) described by mask (0..1) on base (H,W,3 0..1)."""
    m = mask[..., None]
    return base * (1 - m) + np.asarray(color)[None, None, :] * m

# ----------------------------------------------------------------------------
# truss: cool grey painted structural steel
# ----------------------------------------------------------------------------
def make_truss():
    n1 = periodic_noise(101, beta=2.1, lo=1, hi=12)     # broad mottling
    n2 = periodic_noise(102, beta=1.2, lo=8, hi=96)     # fine tooth
    n3 = periodic_noise(103, beta=1.6, lo=1, hi=40)
    # vertical run-off streaks: noise stretched along v (row index = v)
    streak = periodic_noise(104, beta=1.0, lo=2, hi=40)
    streak = 0.6 * streak + 0.4 * np.roll(streak, 17, axis=1)
    # anisotropic: average along rows to smear vertically
    streak = (streak + np.roll(streak, 1, axis=0) + np.roll(streak, -1, axis=0)
              + np.roll(streak, 2, axis=0) + np.roll(streak, -2, axis=0)) / 5.0
    base_srgb = np.array([152, 158, 167], dtype=np.float64) / 255.0   # cool grey paint
    img = np.ones((S, S, 3)) * base_srgb[None, None, :]
    img *= (1.0 + 0.075 * n1 + 0.025 * n2)[..., None]
    # cool/warm drift: some areas oxidised slightly warmer
    warm = np.clip(n3 * 0.5 + 0.1, 0, 1)
    img = over(img, [0.50, 0.47, 0.42], warm * 0.22)
    # rain / oil run-off streaks (dark, slightly warm)
    img = over(img, [0.30, 0.26, 0.22], np.clip(streak - 0.55, 0, 1) * 0.55)
    # rust blooms / chipped paint at a few seeded spots
    spots = periodic_noise(105, beta=0.8, lo=6, hi=48)
    chip = np.clip((spots - 1.55) * 1.8, 0, 1) * np.clip(0.4 + 0.6 * n2, 0, 1)
    img = over(img, [0.36, 0.20, 0.11], chip * 0.85)
    img = over(img, [0.22, 0.13, 0.08], np.clip((spots - 1.95) * 2.2, 0, 1) * 0.9)
    # plate seams: dark groove + lit bevel on the far side
    groove, high = seam_mask(256, width=1.5, hl=1.5)
    img = over(img, [0.30, 0.32, 0.35], groove * 0.72)
    img = over(img, [0.76, 0.78, 0.82], high * 0.35)
    # rivets along rows (drawn as dark ring + light crown)
    rh, rm = rivet_map(106, spacing=32, rows_per_tile=2, r=2.35)
    ring = np.clip(rm - np.clip(rh - 0.55, 0, 1), 0, 1)
    img = over(img, [0.26, 0.27, 0.30], ring * 0.65)
    img = over(img, [0.70, 0.72, 0.76], np.clip(rh - 0.35, 0, 1) * 0.32)
    # scratches
    rng = np.random.default_rng(107)
    for _ in range(26):
        x0, y0 = rng.integers(0, S), rng.integers(0, S)
        ln = rng.integers(10, 48); ang = rng.uniform(-0.5, 0.5)
        xs = (x0 + np.arange(ln) * np.cos(ang)).astype(int) % S
        ys = (y0 + np.arange(ln) * np.sin(ang)).astype(int) % S
        c = rng.uniform(0.55, 0.85)
        img[ys, xs] = img[ys, xs] * 0.55 + c * 0.45
    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'truss_col.png'))
    # height -> normal
    h = -groove * 1.25 + high * 0.35 + rh * 0.7 + n2 * 0.06 + n3 * 0.05
    nm = height_to_normal(h, strength=2.4)
    Image.fromarray(nm).save(os.path.join(OUT, 'truss_nrm.png'))
    return img

# ----------------------------------------------------------------------------
# trim: safety orange / vermilion machinery paint
# ----------------------------------------------------------------------------
def make_trim():
    n1 = periodic_noise(201, beta=2.0, lo=1, hi=10)
    n2 = periodic_noise(202, beta=1.1, lo=8, hi=96)
    n3 = periodic_noise(203, beta=1.5, lo=2, hi=40)
    base_srgb = np.array([198, 98, 44], dtype=np.float64) / 255.0
    img = np.ones((S, S, 3)) * base_srgb[None, None, :]
    img *= (1.0 + 0.09 * n1 + 0.03 * n2)[..., None]
    # dirt / dust settling in broad patches
    dirt = np.clip(n3 * 0.6 + 0.25, 0, 1)
    img = over(img, [0.42, 0.27, 0.17], dirt * 0.30)
    # chipped paint: bare primer/steel spots
    spots = periodic_noise(204, beta=0.7, lo=5, hi=64)
    chip = np.clip((spots - 1.45) * 1.9, 0, 1)
    img = over(img, [0.33, 0.31, 0.29], chip * 0.80)
    img = over(img, [0.20, 0.19, 0.18], np.clip((spots - 1.85) * 2.0, 0, 1) * 0.9)
    # hatch / plate seams every 128 px (0.3 m at trim tile 1.2 m) - lighter than truss
    groove, high = seam_mask(128, width=1.3, hl=1.3)
    img = over(img, [0.38, 0.15, 0.06], groove * 0.65)
    img = over(img, [0.93, 0.56, 0.30], high * 0.42)
    # bolt heads: bigger, on rows 16 px inside the seams
    bh, bm = rivet_map(205, spacing=64, rows_per_tile=2, r=3.0)
    ring = np.clip(bm - np.clip(bh - 0.55, 0, 1), 0, 1)
    img = over(img, [0.24, 0.10, 0.05], ring * 0.7)
    img = over(img, [0.95, 0.60, 0.33], np.clip(bh - 0.4, 0, 1) * 0.30)
    # scuffs
    rng = np.random.default_rng(206)
    for _ in range(18):
        x0, y0 = rng.integers(0, S), rng.integers(0, S)
        ln = rng.integers(8, 34); ang = rng.uniform(-0.8, 0.8)
        xs = (x0 + np.arange(ln) * np.cos(ang)).astype(int) % S
        ys = (y0 + np.arange(ln) * np.sin(ang)).astype(int) % S
        img[ys, xs] = img[ys, xs] * 0.6 + np.array([0.62, 0.55, 0.48]) * 0.4
    img = np.clip(img, 0, 1)
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'trim_col.png'))
    h = -groove * 1.1 + high * 0.30 + bh * 0.8 + n2 * 0.07 + n3 * 0.04
    nm = height_to_normal(h, strength=2.2)
    Image.fromarray(nm).save(os.path.join(OUT, 'trim_nrm.png'))
    return img

# ----------------------------------------------------------------------------
# shared roughness (L)
# ----------------------------------------------------------------------------
def make_rough():
    n1 = periodic_noise(301, beta=1.9, lo=1, hi=16)
    n2 = periodic_noise(302, beta=0.9, lo=12, hi=128)
    # roughness: base 0.58 painted, dirt 0.78, burnished scratches 0.32
    r = 0.58 + 0.085 * n1 + 0.035 * n2
    spots = periodic_noise(303, beta=0.7, lo=5, hi=64)
    chip = np.clip((spots - 1.45) * 1.9, 0, 1)
    r = r * (1 - chip) + 0.40 * chip          # bare steel chips are smoother
    r = np.clip(r, 0.18, 0.92)
    Image.fromarray((r * 255 + 0.5).astype(np.uint8), mode='L').save(os.path.join(OUT, 'paint_rgh.png'))
    return r

# ----------------------------------------------------------------------------
# data plate decal: 512 x 128, 1.6 m x 0.4 m
# ----------------------------------------------------------------------------
def make_decal():
    W, H = 512, 128
    img = Image.new('RGB', (W, H), (43, 46, 52))
    d = ImageDraw.Draw(img)
    # border
    d.rectangle([2, 2, W - 3, H - 3], outline=(170, 174, 180), width=3)
    d.rectangle([8, 8, W - 9, H - 9], outline=(198, 98, 44), width=2)
    try:
        f_big = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 42)
        f_small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 22)
    except Exception:
        f_big = ImageFont.load_default(); f_small = ImageFont.load_default()
    d.text((22, 10), 'RSB · CR-03', font=f_big, fill=(232, 228, 214))
    d.text((24, 70), 'SWL 12.5 t   CARGO GANTRY', font=f_small, fill=(205, 202, 190))
    d.text((24, 96), 'INSPECT ROPE / HOOK EVERY 500 h', font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15), fill=(160, 165, 172))
    # hazard chevrons on the right 118 px
    hx0 = 382
    for i in range(-3, 10):
        pts = [(hx0 + i * 18, 8), (hx0 + i * 18 + 12, 8), (hx0 + i * 18 + 52, H - 9), (hx0 + i * 18 + 40, H - 9)]
        d.polygon(pts, fill=(226, 176, 34) if i % 2 == 0 else (24, 24, 26))
    d.rectangle([hx0 - 4, 8, W - 10, H - 9], outline=(24, 24, 26), width=2)
    arr = np.asarray(img, dtype=np.float64) / 255.0
    # light weathering so it is not a clean vector patch on a weathered crane
    n = periodic_noise(401, beta=1.2, lo=4, hi=80)[:H, :W]
    arr *= (1.0 + 0.05 * n)[..., None]
    grime = np.clip(periodic_noise(402, beta=1.6, lo=2, hi=24)[:H, :W] * 0.5 + 0.15, 0, 1)
    arr = arr * (1 - grime[..., None] * 0.22) + np.array([0.25, 0.20, 0.16]) * grime[..., None] * 0.22
    arr = np.clip(arr, 0, 1)
    Image.fromarray((arr * 255 + 0.5).astype(np.uint8)).save(os.path.join(OUT, 'crane_decal.png'))

def report(name, path):
    im = Image.open(path)
    a = np.asarray(im.convert('RGB'), dtype=float) / 255.0
    print('%-16s %s %-4s %6.1f KB  mean rgb=(%.3f,%.3f,%.3f) lum p5/50/95=%.2f/%.2f/%.2f' % (
        name, im.size, im.mode, os.path.getsize(path) / 1024.0,
        *a.mean((0, 1)), *np.percentile(a.mean(2), [5, 50, 95])))

if __name__ == '__main__':
    make_truss()
    make_trim()
    make_rough()
    make_decal()
    for fn in ('truss_col.png', 'truss_nrm.png', 'trim_col.png', 'trim_nrm.png', 'paint_rgh.png', 'crane_decal.png'):
        report(fn, os.path.join(OUT, fn))
    raw = sum(Image.open(os.path.join(OUT, f)).size[0] * Image.open(os.path.join(OUT, f)).size[1] * 4 for f in
              ('truss_col.png', 'truss_nrm.png', 'trim_col.png', 'trim_nrm.png', 'paint_rgh.png', 'crane_decal.png'))
    print('TEX_RAW_MB %.2f (budget <= 6.0)' % (raw / 1e6))
