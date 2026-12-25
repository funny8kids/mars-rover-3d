#!/usr/bin/env python3
"""base_audit.py — assemble the R8 baseline manifest + statistics for Round 9 (m13).

Reads the shot9.mjs outputs previews/base_<name>.{png,json}, computes PIL statistics via
stats.py, and writes:
  audits/base_manifest.json  — files, sha256, sizes, view request + effective pose, env/timing
  audits/base_stats.json     — per-view statistics, aggregates, and R9 target deltas

Deterministic: no timestamps, sorted keys, PYTHONHASHSEED-friendly.
Usage: PYTHONHASHSEED=0 python3 scripts/base_audit.py
"""
import hashlib
import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.dirname(HERE)
REPO = os.path.abspath(os.path.join(OUT, '..', '..', '..'))
sys.path.insert(0, HERE)
from stats import PARAMS, aggregate_stats, image_stats  # noqa: E402

# Viewpoints follow the R8 Blender preview set (.ultramath/smy2ic203/m16/scripts/assemble_preview.py
# DEFAULT_VIEWS): +X east, +Z south, forward given in glTF xz. In game the photo camera sits at
# rover + dir(face)*cos(pitch)*8 and looks back at the rover, so warp face = pos - forward*100.
VIEWS = {
    'start':  {'x': -22.0, 'z': -33.6, 'forward': [-1.0, 0.0], 'face': [78.0, -33.6]},
    'hub':    {'x': 0.0,   'z': 0.0,   'forward': [0.0, 1.0],  'face': [0.0, -100.0]},
    'site_n': {'x': 0.0,   'z': -175.0, 'forward': [0.0, -1.0], 'face': [0.0, -75.0]},
    'site_s': {'x': 0.0,   'z': 175.0,  'forward': [0.0, 1.0],  'face': [0.0, 75.0]},
    'site_e': {'x': 175.0, 'z': 0.0,    'forward': [1.0, 0.0],  'face': [75.0, 0.0]},
    'site_w': {'x': -175.0, 'z': 0.0,   'forward': [-1.0, 0.0], 'face': [-75.0, 0.0]},
}
SHOTS = [
    {'name': 'start',       'kind': 'night', 'view': 'start',  'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=-22,-33.6,78,-33.6']},
    {'name': 'hub',         'kind': 'night', 'view': 'hub',    'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=0,0,0,-100']},
    {'name': 'site_n',      'kind': 'night', 'view': 'site_n', 'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=0,-175,0,-75']},
    {'name': 'site_s',      'kind': 'night', 'view': 'site_s', 'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=0,175,0,75']},
    {'name': 'site_e',      'kind': 'night', 'view': 'site_e', 'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=175,0,75,0']},
    {'name': 'site_w',      'kind': 'night', 'view': 'site_w', 'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=-175,0,-75,0']},
    {'name': 'dusk_start',  'kind': 'dusk',  'view': 'start',  'args': ['--day=0.74', '--photo', '--wait=2500', '--warp=-22,-33.6,78,-33.6']},
    {'name': 'storm_start', 'kind': 'storm', 'view': 'start',  'args': ['--day=0.02', '--photo', '--wait=2500', '--warp=-22,-33.6,78,-33.6', '--storm', '--eval=window.__RSB.pinStorm("front", -80)']},
    {'name': 'day_start',   'kind': 'day',   'view': 'start',  'args': ['--day=0.5', '--photo', '--wait=2500', '--warp=-22,-33.6,78,-33.6']},
]

# R9 acceptance targets quoted from the Round-9 brief (WP m14) for judging the baseline.
TARGETS = {
    'night_median_luma': {'range': [25, 50], 'unit': '0..255'},
    'night_clip_any_pct': {'max': 1.5, 'unit': '% pixels any channel >= 250'},
    'night_top_over_bottom': {'range': [0.5, 1.0], 'unit': 'band mean ratio'},
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def angle_between(v, w):
    nv = math.hypot(*v)
    nw = math.hypot(*w)
    if nv < 1e-9 or nw < 1e-9:
        return None
    c = max(-1.0, min(1.0, (v[0] * w[0] + v[1] * w[1]) / (nv * nw)))
    return round(math.degrees(math.acos(c)), 2)


def main():
    manifest_shots = []
    stats_views = {}
    by_kind = {}
    total_png_bytes = 0
    for sh in SHOTS:
        name = sh['name']
        png_rel = f'previews/base_{name}.png'
        json_rel = f'previews/base_{name}.json'
        png_abs = os.path.join(OUT, png_rel)
        json_abs = os.path.join(OUT, json_rel)
        for p in (png_abs, json_abs):
            if not os.path.exists(p):
                raise SystemExit(f'missing {p}')
        shot = json.load(open(json_abs, encoding='utf-8'))
        info = shot['info']
        st = image_stats(png_abs)
        st['file'] = png_rel
        png_sha = sha256_file(png_abs)
        json_sha = sha256_file(json_abs)
        total_png_bytes += os.path.getsize(png_abs)
        view = VIEWS[sh['view']]
        cam = (info.get('camera') or {}).get('pos')
        rover = (info.get('rover') or {}).get('pos')
        fwd_actual = None
        heading_err = None
        if cam and rover:
            fwd_actual = [round(rover[0] - cam[0], 3), round(rover[2] - cam[2], 3)]
            heading_err = angle_between(fwd_actual, view['forward'])
        env = info.get('envState') or {}
        rec = {
            'view': sh['name'],
            'kind': sh['kind'],
            'viewpoint': sh['view'],
            'image': png_rel,
            'png_sha256': png_sha,
            'png_bytes': os.path.getsize(png_abs),
            'width': st['width'], 'height': st['height'],
            'shot_json': json_rel,
            'shot_json_sha256': json_sha,
            'args': sh['args'],
            'request': view,
            'effective': {
                'rover_pos': rover, 'rover_yaw_rad': (info.get('rover') or {}).get('yaw'),
                'camera_pos': cam, 'camera_fov': (info.get('camera') or {}).get('fov'),
                'view_forward_xz': fwd_actual, 'heading_error_deg': heading_err,
            },
            'env': {
                'dayT_pin': None, 'nightF': env.get('nightF'), 'duskF': env.get('duskF'),
                'dayF': env.get('dayF'), 'stormF': env.get('stormF'), 'clock': env.get('clock'),
                'fogDensity': info.get('fogDensity'), 'fogColor': info.get('fogColor'),
                'lights': info.get('lights'),
            },
            'render': {
                'quality': info.get('quality'), 'pixelRatio': info.get('pixelRatio'),
                'drawSize': info.get('drawSize'), 'frameStats': info.get('frameStats'),
                'post': info.get('post'), 'skyUniforms': info.get('skyUniforms'),
            },
            'modules': {
                'neon_counts_summary': summarize_neon(info.get('neon')),
                'megacity': summarize_megacity(info.get('megacity')),
            },
            'console': {k: len(v) for k, v in (info.get('console') or {}).items()},
            'timing': shot.get('timing'),
            'tool': {'shot9': shot.get('tool'), 'version': shot.get('version')},
        }
        manifest_shots.append(rec)
        stats_views[sh['name']] = st
        by_kind.setdefault(sh['kind'], {})[sh['name']] = st

    manifest = {
        'generator': 'm13/scripts/base_audit.py',
        'version': 1,
        'baseline': 'RED STARBASE R8 working tree (HEAD 51c1cee), src/public/assets unmodified',
        'tool_chain': {'shot': 'scripts/shot9.mjs', 'stats': 'scripts/stats.py',
                       'runner': 'scripts/shoot_base.sh', 'assemble': 'scripts/base_audit.py'},
        'chrome': 'chrome-headless-shell 159 (SwiftShader WebGL2), 1280x720, --day=0.02 --photo --wait=2500',
        'view_table': 'm16/smy2ic203 assemble_preview.py DEFAULT_VIEWS (start/hub/site_n/site_s/site_e/site_w); warp face = pos - forward*100',
        'counts': {'shots': len(SHOTS), 'night': len(by_kind.get('night', {})),
                   'dusk': len(by_kind.get('dusk', {})), 'storm': len(by_kind.get('storm', {})),
                   'day': len(by_kind.get('day', {}))},
        'total_png_bytes': total_png_bytes,
        'targets_reference': TARGETS,
        'shots': manifest_shots,
    }
    os.makedirs(os.path.join(OUT, 'audits'), exist_ok=True)
    with open(os.path.join(OUT, 'audits', 'base_manifest.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(manifest, indent=1, ensure_ascii=False, sort_keys=False) + '\n')

    night = by_kind.get('night', {})
    agg = {k: aggregate_stats(v) for k, v in by_kind.items()}
    agg_night = agg['night']['metric_means']
    med = agg_night.get('median', 0)
    clip_any = agg_night.get('clip_any_pct', 0)
    tbr = agg_night.get('band_ratios.top_over_bottom', 0)
    derived = {
        'night_median_luma_mean_of_views': round(med, 3),
        'night_mean_luma_mean_of_views': round(agg_night.get('mean', 0), 3),
        'night_clip_any_pct_mean': round(clip_any, 4),
        'night_top_over_bottom_mean': round(tbr, 4),
        'verdicts_vs_r9_targets': {
            'night_median_luma': 'FAIL (too bright)' if med > 50 else ('PASS' if med >= 25 else 'FAIL (too dark)'),
            'night_clip_any_pct': 'PASS' if clip_any <= 1.5 else 'FAIL (clipping)',
            'night_top_over_bottom': 'PASS' if 0.5 <= tbr <= 1.0 else 'FAIL (sky/ground imbalance)',
        },
        'night_blue_red_ratio_mean': round(agg_night.get('blue_red_ratio', 0), 4),
        'night_sat_mean_mean': round(agg_night.get('sat_mean', 0), 4),
        'night_cyan_pct_mean': round(agg_night.get('cyan.pct', 0), 3),
        'night_magenta_pct_mean': round(agg_night.get('magenta.pct', 0), 3),
        'night_amber_pct_mean': round(agg_night.get('amber.pct', 0), 3),
        'night_hbar_share_pct_mean': round(agg_night.get('hbar.share_pct', 0), 4),
        'night_hbar_mean_thick_px_mean': round(agg_night.get('hbar.mean_thick_px', 0), 3),
        'night_hbar_p95_thick_px_mean': round(agg_night.get('hbar.p95_thick_px', 0), 3),
        'night_hbar_lum_share_pct_mean': round(agg_night.get('hbar.lum_share_pct', 0), 4),
        'night_hbar_bright_share_pct_mean': round(agg_night.get('hbar_bright.share_pct', 0), 4),
    }
    out = {
        'tool': 'base_audit.py', 'version': 1,
        'params': PARAMS,
        'baseline_set': [s['name'] for s in SHOTS if s['kind'] == 'night'],
        'views': stats_views,
        'aggregate': {
            'night': agg['night'],
            **{k: agg[k] for k in ('dusk', 'storm', 'day') if k in agg},
        },
        'derived': derived,
    }
    with open(os.path.join(OUT, 'audits', 'base_stats.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'ok': True, 'shots': len(SHOTS), 'out': ['audits/base_manifest.json', 'audits/base_stats.json'],
                      'derived': derived}, indent=1))


def summarize_neon(neon):
    if not isinstance(neon, dict):
        return None
    out = {}
    for key in ('life', 'weather', 'holo'):
        v = neon.get(key)
        if isinstance(v, dict):
            keep = {k: v[k] for k in ('lanes', 'cars', 'arcs', 'beacons', 'beams', 'pillars', 'draws', 'tris',
                                      'rainDrops', 'mistPlanes', 'mistActive', 'holograms', 'level', 'maxDraws', 'maxTris')
                    if k in v and isinstance(v[k], (int, float))}
            out[key] = keep
    return out


def summarize_megacity(mc):
    if not isinstance(mc, dict):
        return None
    st = mc.get('stats') or {}
    return {
        'missing': mc.get('missing'),
        'instances': st.get('instances'), 'draws': st.get('draws'), 'tris': st.get('tris'),
        'materials': st.get('materials'), 'assets': st.get('assets'),
        'airships': st.get('airships'), 'flagship': st.get('flagship'),
        'droppedSkyline': st.get('droppedSkyline'),
    }


if __name__ == '__main__':
    main()
