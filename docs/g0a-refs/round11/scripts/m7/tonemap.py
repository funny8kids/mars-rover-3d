import numpy as np
def aces_curve(v): return (v*(v+0.0245786)-0.000090537)/(v*(0.983729*v+0.4329510)+0.238081)
def tonemap(rgb, exposure):
    r = rgb[...,0]*exposure/0.6; g = rgb[...,1]*exposure/0.6; b = rgb[...,2]*exposure/0.6
    R = 0.59719*r+0.35458*g+0.04823*b
    G = 0.07600*r+0.90834*g+0.01566*b
    B = 0.02840*r+0.13383*g+0.83777*b
    R,G,B = aces_curve(R), aces_curve(G), aces_curve(B)
    r = np.clip(1.60475*R-0.53108*G-0.07367*B, 0, 1)
    g = np.clip(-0.10208*R+1.10813*G-0.00605*B, 0, 1)
    b = np.clip(-0.00327*R-0.07276*G+1.07602*B, 0, 1)
    out = np.stack([r,g,b],-1)
    srgb = np.where(out <= 0.0031308, 12.92*out, 1.055*np.power(np.maximum(out,1e-9),1/2.4)-0.055)
    return srgb*255.0
def lum(rgb): return 0.2126*rgb[...,0]+0.7152*rgb[...,1]+0.0722*rgb[...,2]
def post_night(col_lin, exposure=0.555, night=1.0, vignette=0.26, w=1280, h=720):
    # emulate post.js final shader split tone + vignette before exposure (operates on linear HDR)
    col = np.maximum(col_lin, 0)
    cLum = lum(col)
    shW = 1.0 - np.clip((cLum-0.015)/(0.34-0.015),0,1)**2*(3-2*np.clip((cLum-0.015)/(0.34-0.015),0,1))
    toeW = 1.0 - np.clip(cLum/0.10,0,1)**2*(3-2*np.clip(cLum/0.10,0,1))
    hiW = np.clip((cLum-0.30)/0.70,0,1)**2*(3-2*np.clip((cLum-0.30)/0.70,0,1))
    warmPix = np.clip((col[...,0]-col[...,2])/(np.abs(col[...,0])+np.abs(col[...,2])+0.06)+0.5,0,1)
    hs = np.clip((warmPix-0.52)/0.40,0,1)**2*(3-2*np.clip((warmPix-0.52)/0.40,0,1))
    hot = np.array([1.19,0.82,1.24])*(1-hs[...,None]) + np.array([1.18,0.98,0.70])*hs[...,None]
    cool = np.array([0.73,1.015,1.33])
    ct = np.ones_like(col)*(1-0.98*shW[...,None]) + cool*(0.98*shW[...,None])
    ct *= (1-0.92*hiW[...,None]) + hot*(0.92*hiW[...,None])
    col = col*ct*(night) + (np.array([0.0006,0.0028,0.0110])*(shW[...,None]) + np.array([0.0,0.0006,0.0030])*(toeW[...,None]))
    yy,xx = np.mgrid[0:col.shape[0],0:col.shape[1]]
    u = (xx+0.5)/col.shape[1]; v = (yy+0.5)/col.shape[0]
    r2 = (u-0.5)**2 + (v-0.5)**2
    col = col*np.clip(1.0 - r2*vignette*(1.45*0+0.85*night + 1.45*(1-night)), 0, 1.5)[...,None]
    return tonemap(col, exposure)


def _ss(x):
    t = np.clip(x, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def post_r10_night(col_lin, exposure=0.555, vignette=0.26, w=1280, h=720):
    """Approximate R10 post v4 FINAL shader at full night (uNight=1, storm=0, 26-frame bs):
    cyber R10 block (white balance + 0.75 warm split closure + warm toe floor) + vignette + ACES.
    Mirrors m7-R10 out/post.js lines 632-665; bloom / anamorphic / starburst / rain are NOT
    modelled (same limitation as post_night above)."""
    col = np.maximum(col_lin, 0).astype(np.float64).copy()
    cLum = lum(col)
    shW = 1.0 - _ss((cLum - 0.015) / (0.34 - 0.015))
    toeW = 1.0 - _ss(cLum / 0.10)
    hiW = _ss((cLum - 0.30) / 0.70)
    r, g, b = col[..., 0], col[..., 1], col[..., 2]
    warmPix = np.clip((r - b) / (np.abs(r) + np.abs(b) + 0.06) + 0.5, 0.0, 1.0)
    hs = _ss((warmPix - 0.52) / 0.40)
    magKeep = _ss((np.minimum(r, b) - g - 0.03) / 0.15)
    cyanPix = np.clip((g - r) / (g + r + 0.05), 0.0, 1.0)
    wb = (1.0 - 0.90 * hiW) * (1.0 - 0.65 * magKeep)
    col[..., 0] *= 1.0 + 0.040 * wb
    col[..., 1] *= 1.0 - 0.008 * wb
    col[..., 2] *= 1.0 - 0.060 * wb
    cool = np.array([0.73, 1.015, 1.33])
    hot = np.array([1.19, 0.82, 1.24])[None, None, :] * (1 - hs[..., None]) + np.array([1.18, 0.98, 0.70])[None, None, :] * hs[..., None]
    cyanHi = _ss((cyanPix - 0.25) / 0.40) * hiW
    hot = hot * (1 - 0.95 * cyanHi[..., None]) + np.array([1.01, 0.995, 1.03])[None, None, :] * (0.95 * cyanHi[..., None])
    ctint = np.ones_like(col) * (1 - (0.75 * shW)[..., None]) + cool[None, None, :] * (0.75 * shW)[..., None]
    ctint *= (1 - (0.92 * hiW)[..., None]) + hot * (0.92 * hiW)[..., None]
    col = col * ctint + np.array([0.0120, 0.0108, 0.0078])[None, None, :] * toeW[..., None]
    yy, xx = np.mgrid[0:col.shape[0], 0:col.shape[1]]
    u = (xx + 0.5) / col.shape[1]
    v = (yy + 0.5) / col.shape[0]
    r2 = (u - 0.5) ** 2 + (v - 0.5) ** 2
    col = col * np.clip(1.0 - r2 * vignette * 0.85, 0.0, 1.5)[..., None]
    return tonemap(col, exposure)
