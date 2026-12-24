#!/usr/bin/env python3
"""UI/UX GDD (direction d14) 数值验证脚本 —— 只读仓库，不改任何 src/docs/tools。
复算报告中的四类数字：对比度、CVD 色盲 ΔE、ppi/视角尺寸、HUD 像素预算。
数据来源均为仓库内常量：
  src/afterglow.css:2 (--ink #081925, --paper #fff2d7, --amber #ffad63, --cyan #66ffdd, --hot #ff732e)
  src/ui/chart.js:35-37 (INK/AMBER/CYAN/GREEN/RED/DEAD)
  src/frontier.js:4 (siteColor), src/dispatch.js:4 (bayColors)
  src/styles.css:33-60 (font/type tokens)  tools/hud-audit-probe.js:886 (BAR 5/5/3)
"""
import math, json

def hex2rgb(h):
    h = h.lstrip('#'); return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def lum(rgb):
    def f(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)

def ratio(a, b):
    la, lb = lum(a), lum(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)

# ---------- 1. WCAG contrast ----------
TOKENS = {
    'paper #fff2d7': '#fff2d7', 'amber #ffad63': '#ffad63', 'cyan #66ffdd': '#66ffdd',
    'hot #ff732e': '#ff732e', 'chart.AMBER #ffbe5c': '#ffbe5c', 'chart.CYAN #5fd4e8': '#5fd4e8',
    'chart.GREEN #8ee06a': '#8ee06a', 'chart.RED #ff7a62': '#ff7a62', 'chart.DEAD #7a6a58': '#7a6a58',
    'chart.INK_DIM #9a8f7f': '#9a8f7f', 'muted #8a7a63': '#8a7a63',
    'site.N #7fd3ff': '#7fd3ff', 'site.E #54f0ce': '#54f0ce', 'site.S #ffd264': '#ffd264', 'site.W #ff8961': '#ff8961',
    'bay.A #ffb140': '#ffb140', 'bay.B #65d8ff': '#65d8ff', 'bay.C #a2e760': '#a2e760', 'bay.D #ff8159': '#ff8159',
    'pulse.power #ffd264': '#ffd264', 'pulse.water #5fd4e8': '#5fd4e8', 'pulse.oxygen #8ee06a': '#8ee06a',
    'pulse.heat #ff7a62': '#ff7a62', 'pulse.trust #e6bfff': '#e6bfff',
    'postcard.ink #1f3540': '#1f3540', 'postcard.bg #fff1d4': '#fff1d4',
}
BGS = {'ink #081925': '#081925', 'panel #081925 (e8≈opaque)': '#081925', 'postcard #fff1d4': '#fff1d4'}
lines = []
lines.append('== 1. WCAG 2.2 contrast (normal text >=4.5:1, large/UI >=3:1) ==')
for bgname, bgh in BGS.items():
    bg = hex2rgb(bgh)
    lines.append(f'-- on {bgname}')
    for n, h in TOKENS.items():
        if n.startswith('postcard') != bgname.startswith('postcard'):
            continue
        if bgname.startswith('postcard') and not (n.startswith('postcard') or n.startswith('chart.DEAD') or n.startswith('muted')):
            continue
        r = ratio(hex2rgb(h), bg)
        verdict = 'AA' if r >= 4.5 else ('AA-large' if r >= 3 else 'FAIL')
        lines.append(f'{n:26s} {r:5.2f}  {verdict}')

# ---------- 2. CVD simulation (Viénot–Brettel–Mollon 1999, linear RGB) ----------
P = [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]]
D = [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]]
T = [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]]
def h2lin(h):
    v = [c / 255 for c in hex2rgb(h)]
    return [(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4) for c in v]
def mul(M, v): return [sum(M[i][j] * v[j] for j in range(3)) for i in range(3)]
def lab(rgb):
    def f(c): return c ** (1/3) if c > 0.008856 else 7.787 * c + 16/116
    X = 0.4124*rgb[0] + 0.3576*rgb[1] + 0.1805*rgb[2]
    Y = 0.2126*rgb[0] + 0.7152*rgb[1] + 0.0722*rgb[2]
    Z = 0.0193*rgb[0] + 0.1192*rgb[1] + 0.9505*rgb[2]
    fx, fy, fz = f(X/0.95047), f(Y/1.0), f(Z/1.08883)
    return (116*fy - 16, 500*(fx - fy), 200*(fy - fz))
def dE(a, b): return math.dist(lab(a), lab(b))

lines.append('')
lines.append('== 2. CVD pairwise ΔE76 (normal | protan | deutan | tritan). collapse if any CVD < 20 ==')
STATUS = {'ok.green #8ee06a': '#8ee06a', 'warn.amber #ffd264': '#ffd264', 'crit.red #ff7a62': '#ff7a62'}
names = list(STATUS)
for i in range(len(names)):
    for j in range(i+1, len(names)):
        a, b = h2lin(STATUS[names[i]]), h2lin(STATUS[names[j]])
        row = [dE(a, b), dE(mul(P, a), mul(P, b)), dE(mul(D, a), mul(D, b)), dE(mul(T, a), mul(T, b))]
        lines.append(f'{names[i]:20s} vs {names[j]:20s}: {row[0]:5.1f} | {row[1]:5.1f} | {row[2]:5.1f} | {row[3]:5.1f}')
# proposed CVD-safe status set (Okabe-Ito derived blue/orange/vermillion)
lines.append('-- proposed cvd status set: ok #56b4e9, warn #f0e442, crit #d55e00')
ALT = {'ok #56b4e9': '#56b4e9', 'warn #f0e442': '#f0e442', 'crit #d55e00': '#d55e00'}
an = list(ALT)
for i in range(len(an)):
    for j in range(i+1, len(an)):
        a, b = h2lin(ALT[an[i]]), h2lin(ALT[an[j]])
        row = [dE(a, b), dE(mul(P, a), mul(P, b)), dE(mul(D, a), mul(D, b)), dE(mul(T, a), mul(T, b))]
        cr = ratio(hex2rgb(ALT[an[i]]), hex2rgb('#081925'))
        lines.append(f'{an[i]:14s} vs {an[j]:14s}: {row[0]:5.1f} | {row[1]:5.1f} | {row[2]:5.1f} | {row[3]:5.1f}')
lines.append('-- site/bay collision examples --')
for a, b in [('#7fd3ff', '#65d8ff'), ('#ffd264', '#ffb140'), ('#ff8961', '#ff8159')]:
    A, B = h2lin(a), h2lin(b)
    row = [dE(A, B), dE(mul(P, A), mul(P, B)), dE(mul(D, A), mul(D, B)), dE(mul(T, A), mul(T, B))]
    lines.append(f'{a} vs {b}: {row[0]:5.1f} | {row[1]:5.1f} | {row[2]:5.1f} | {row[3]:5.1f}')

# ---------- 3. physical / angular sizes ----------
lines.append('')
lines.append('== 3. display ppi & angular size (distance assumptions stated) ==')
def ppi(w, h, diag): return math.hypot(w, h) / diag
for name, w, h, d, dist in [('Steam Deck LCD 7"', 1280, 800, 7, .35), ('Steam Deck OLED 7.4"', 1280, 800, 7.4, .35),
                            ('Phone 812x375 6.1"', 812, 375, 6.1, .30), ('Desktop 24" 1080p', 1920, 1080, 24, .60),
                            ('Laptop 14" 1440x900', 1440, 900, 14, .50)]:
    p = ppi(w, h, d)
    out = [f'{name:22s} ppi={p:6.1f}']
    for px in (12, 15.6, 19.5):
        mm = px / p * 25.4
        deg = 2 * math.degrees(math.atan((mm / 2) / (dist * 1000)))
        out.append(f'{px}px={mm:4.2f}mm/{deg:4.2f}deg')
    lines.append('  '.join(out))

# ---------- 4. HUD budget ----------
lines.append('')
lines.append('== 4. HUD pixel budget: area formula pct = w*h/(W*H)*100 ==')
for W, H in [(1280, 720), (1280, 800), (1440, 900), (1920, 1080), (812, 375)]:
    A = W * H
    u = max(14, min(22, .0195 * H)); e = max(18, min(54, .034 * H))
    lines.append(f'{W}x{H}: area={A} 1%={A/100:.0f}px2 3%={A*.03:.0f} 5%={A*.05:.0f} --u={u:.2f}px --edge={e:.2f}px')

W, H = 1280, 800; A = W * H
u = max(14, min(22, .0195 * H)); e = max(18, min(54, .034 * H))
lines.append(f'-- nominal box areas at {W}x{H} (--u {u:.2f}px, --edge {e:.2f}px) --')
# existing afterglow resting boxes (CSS nominal, min/max widths)
brief_min_w, brief_min_h = 18 * u, (1 + .96) * u + .88 * u * 1.2 + 1.5 * u * 1.2 + .94 * u * 1.5 + .72 * u + 3
brief_max_w = .32 * W
topbar_max_w = .42 * W
items_exist = [
    ('#brief min (18em wide)', brief_min_w, brief_min_h),
    ('#brief max (32vw wide)', brief_max_w, brief_min_h),
    ('#topbar max-width 42vw', topbar_max_w, 2.65 * u),
    ('#topbar typical (time+weather ~330px)', 330, 2.65 * u),
    ('#tele-fab', 9 * u, 1.9 * u),
    ('#pause-btn', 2.48 * u, 2.48 * u),
    ('#battery-bar', 112, 11),
    ('#jet track', 15.1 * u, .46 * u),
    ('#film-row (post-storm)', 17 * u, 5.1 * u),
    ('#context ~14 CJK', 14 * u + 2.4 * u, 2.6 * u),
    ('#sync (width 21em)', 21 * u, 3.8 * u),
]
for n, w, h in items_exist:
    lines.append(f'{n:40s} {w:6.0f} x {h:5.0f} = {w*h/A*100:5.2f}%')
lines.append('-- 3A target quotas at 1280x800 --')
items_new = [
    ('#brief collapsed chip (16em x ~2.4em)', 16 * u, 2.4 * u),
    ('#pulse collapsed (5 dots, 10em x 1.4em)', 10 * u, 1.4 * u),
    ('#pulse expanded (16em x 9.6em, 6s transient)', 16 * u, 9.6 * u),
    ('#forecast ribbon (15em x 1.4em)', 15 * u, 1.4 * u),
    ('#topbar (20em x 2.4em)', 20 * u, 2.4 * u),
    ('#tele-fab', 9 * u, 1.9 * u),
    ('#pause-btn', 2.48 * u, 2.48 * u),
    ('#battery-bar + #jet', 112, 11 + .46 * u + 10),
    ('#hint card (28em x 2.6em)', 28 * u, 2.6 * u),
]
for n, w, h in items_new:
    lines.append(f'{n:44s} {w:6.0f} x {h:5.0f} = {w*h/A*100:5.2f}%')

# ---------- 5. menu capacity ----------
lines.append('')
lines.append('== 5. menu nav capacity (afterglow.css:16-28,128-129) ==')
for W, H in [(1280, 800), (1280, 720), (1440, 900), (1920, 1080), (960, 600)]:
    vw, vh = W / 100, H / 100
    wm = 2 * min(14.4 * vh, 9.9 * vw) * .83
    st_fs = min(2.32 * vh, 1.65 * vw)
    st = st_fs + 1.15 * st_fs + min(5.2 * vh, 3.4 * vw)
    btn_fs = max(14, min(28, 2.24 * vh))
    btn = btn_fs * 1.16 + 2 * .48 * btn_fs
    nav11 = 11 * btn
    total = wm + st + nav11
    top = .46 * H - total / 2
    bottom = top + total
    keys_top = H - .04 * H - (max(14, min(22, .0195 * H)) + 10)
    lines.append(f'{W}x{H}: btn={btn:.1f}px 11btn={nav11:.0f} total={total:.0f} main={top:.0f}..{bottom:.0f} keysTop~{keys_top:.0f} spare={(keys_top-bottom)/btn:+.1f} buttons')

print('\n'.join(lines))
