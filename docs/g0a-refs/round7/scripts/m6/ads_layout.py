# Shared layout of the mega_ads 1024x1024 emissive atlas.
# Pix rects are (x0, y0, x1, y1) in image pixels (PIL origin top-left).
# Blender/glTF UV: u = x / 1024, v = 1 - y / 1024 (v up).
ATLAS_SIZE = 1024

# Each screen samples one quadrant sub-rect whose aspect matches its panel.
PIX = {
    # quadrant 0 (top-left): billboard_a  75.2 x 41.2 m  aspect 1.825
    'billboard_a': (0, 116, 512, 396),
    # quadrant 1 (top-right): billboard_b 30.8 x 84.8 m aspect 0.363
    'billboard_b': (676, 0, 860, 512),
    # quadrant 2 (bottom-left): billboard_c 115.6 x 31.6 m aspect 3.659
    'billboard_c': (0, 698, 512, 838),
    # quadrant 3 (bottom-right): neon_arch banner 26.0 x 4.2 m aspect 6.190
    'neon_arch': (512, 726, 1024, 809),
}


def uv_rect(name):
    x0, y0, x1, y1 = PIX[name]
    s = float(ATLAS_SIZE)
    return (x0 / s, 1.0 - y1 / s, x1 / s, 1.0 - y0 / s)  # (u0, v0, u1, v1)
