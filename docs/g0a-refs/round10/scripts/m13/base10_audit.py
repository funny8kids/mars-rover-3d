#!/usr/bin/env python3
"""base10_audit.py — assemble the R9-tree baseline manifest + statistics for Round 10 (m13).

Reads the shot10.mjs outputs previews/base10_<name>.{png,json,net.json}, computes PIL statistics
with the R9 ruler (stats10.py == stats.py core, unchanged definitions), and writes:
  audits/base10_manifest.json — files, sha256, sizes, command, effective pose, env/render snapshot,
                                module/network/console snapshots, timing
  audits/base10_stats.json    — per-shot statistics, per-kind aggregates, R10-target verdicts

Deterministic: no timestamps, PYTHONHASHSEED=0 friendly.
Usage: PYTHONHASHSEED=0 python3 scripts/base10_audit.py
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
from stats10 import PARAMS, aggregate_stats, image_stats  # noqa: E402

# Viewpoints: +X east, +Z south.  Photo mode looks BACK at the rover from rover+dir(face)*8, so
# the visible scene lies opposite dir(face) → face = pos - forward*100.  Chase mode looks along
# the rover heading from behind → face = pos + forward*100 (same visible scene, rover + HUD in frame).
VIEWS = {
    'start':  {'x': -22.0, 'z': -33.6, 'forward': [-1.0, 0.0]},
    'hub':    {'x': 0.0,   'z': 0.0,   'forward': [0.0, 1.0]},
    'site_n': {'x': 0.0,   'z': -175.0, 'forward': [0.0, -1.0]},
    'site_s': {'x': 0.0,   'z': 175.0,  'forward': [0.0, 1.0]},
    'site_e': {'x': 175.0, 'z': 0.0,    'forward': [1.0, 0.0]},
    'site_w': {'x': -175.0, 'z': 0.0,   'forward': [-1.0, 0.0]},
}
NET = ['--net-log']
SHOTS = [
    {'name': 'start',       'kind': 'night', 'view': 'start',  'mode': 'photo', 'args': ['--view=start',  '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'hub',         'kind': 'night', 'view': 'hub',    'mode': 'photo', 'args': ['--view=hub',    '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'site_n',      'kind': 'night', 'view': 'site_n', 'mode': 'photo', 'args': ['--view=site_n', '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'site_s',      'kind': 'night', 'view': 'site_s', 'mode': 'photo', 'args': ['--view=site_s', '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'site_e',      'kind': 'night', 'view': 'site_e', 'mode': 'photo', 'args': ['--view=site_e', '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'site_w',      'kind': 'night', 'view': 'site_w', 'mode': 'photo', 'args': ['--view=site_w', '--day=0.02', '--photo', '--wait=2500'] + NET},
    {'name': 'chase_start', 'kind': 'chase', 'view': 'start',  'mode': 'chase', 'args': ['--view=start',  '--day=0.02', '--chase', '--wait=2500'] + NET},
    {'name': 'chase_hub',   'kind': 'chase', 'view': 'hub',    'mode': 'chase', 'args': ['--view=hub',    '--day=0.02', '--chase', '--wait=2500'] + NET},
    {'name': 'dusk_start',  'kind': 'dusk',  'view': 'start',  'mode': 'photo', 'day': 0.74, 'args': ['--view=start', '--day=0.74', '--photo', '--wait=2500'] + NET},
    {'name': 'day_start',   'kind': 'day',   'view': 'start',  'mode': 'photo', 'day': 0.5,  'args': ['--view=start', '--day=0.5',  '--photo', '--wait=2500'] + NET},
    {'name': 'storm_start', 'kind': 'storm', 'view': 'start',  'mode': 'photo', 'args': ['--view=start', '--day=0.02', '--photo', '--wait=2500', '--storm',
                                                                                         '--eval=window.__RSB.pinStorm("front", -80)'] + NET},
    {'name': 'show_hub',    'kind': 'show',  'view': 'hub',    'mode': 'photo', 'args': ['--view=hub',   '--day=0.02', '--photo', '--wait=2500', '--shot=show', '--show-t=23'] + NET},
    {'name': 'bolt_start',  'kind': 'bolt',  'view': 'start',  'mode': 'photo', 'args': ['--view=start', '--day=0.02', '--photo', '--wait=2500', '--shot=bolt'] + NET},
    {'name': 'menu',        'kind': 'menu',  'view': None,     'mode': 'menu',  'args': ['--menu', '--wait=1500'] + NET},
]

# Round-10 acceptance targets quoted from the Round-10 brief (for judging this baseline).
TARGETS = {
    'night_median_each_max': {'le': 50, 'unit': '0..255 luma median, every one of the 6 night views'},
    'night_median_mean': {'le': 46, 'unit': 'mean of the 6 per-view medians'},
    'night_mean_mean': {'le': 46, 'unit': 'mean luma averaged over the 6 night views'},
    'clip_any_pct': {'lt': 1.2, 'unit': '% pixels any channel >= 250 (mean of 6 night views)'},
    'night_tbr_start_hub_site_e_max': {'le': 1.15, 'unit': 'top/bottom band mean ratio'},
    'blue_red_ratio_mean': {'le': 2.1, 'unit': 'B/R channel mean ratio (6 night views)'},
    'hbar_share_pct_mean': {'le': 3.5, 'unit': '% of frame in the anamorphic horizontal-bar proxy'},
    'hbar_mean_thick_px': {'le': 10, 'unit': 'mean vertical thickness of the bar proxy'},
    'storm_median': {'ge': 38, 'unit': '0..255 luma median of base10_storm_start'},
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


def summarize_neon(neon):
    if not isinstance(neon, dict):
        return None
    out = {}
    for key in ('life', 'weather', 'holo', 'wet', 'thunder', 'show', 'audio'):
        v = neon.get(key)
        if isinstance(v, dict):
            keep = {k: v[k] for k in ('draws', 'tris', 'maxDraws', 'maxTris', 'lanes', 'cars', 'arcs', 'beacons', 'beams',
                                      'pillars', 'rainDrops', 'splashes', 'holograms', 'level', 'active', 'phase', 't',
                                      'flash', 'ribbons', 'strikes', 'activeDraws', 'nextIn', 'schedule', 'nodes')
                    if k in v and isinstance(v[k], (int, float))}
            if key == 'show' and isinstance(v.get('state'), dict):
                st = v['state']
                keep['show_state'] = {k: st[k] for k in ('active', 'phase', 'level', 't', 'cycle', 'program', 'pre') if k in st}
            out[key] = keep
    return out


def summarize_megacity(mc):
    if not isinstance(mc, dict):
        return None
    st = mc.get('stats') or {}
    out = {
        'missing': mc.get('missing'),
        'instances': st.get('instances'), 'draws': st.get('draws'), 'tris': st.get('tris'),
        'materials': st.get('materials'), 'assets': st.get('assets'),
        'airships': st.get('airships'), 'flagship': st.get('flagship'),
        'droppedSkyline': st.get('droppedSkyline'),
        'showArrays': st.get('showArrays'),
    }
    if isinstance(mc.get('showMounts'), dict):
        out['showMounts_summary'] = mc['showMounts']
    if isinstance(mc.get('anchors'), dict):
        out['anchors_summary'] = mc['anchors']
    if isinstance(mc.get('materialGroups'), dict):
        out['materialGroups'] = mc['materialGroups']
    if isinstance(st.get('crown'), dict):
        out['crown'] = st['crown']
    return out


def read_net(name):
    p = os.path.join(OUT, 'previews', f'base10_{name}.net.json')
    if not os.path.exists(p):
        return None, None
    d = json.load(open(p, encoding='utf-8'))
    return d, os.path.relpath(p, OUT)


def verdict(val, rule):
    ok = True
    if 'le' in rule:
        ok = ok and val <= rule['le']
    if 'lt' in rule:
        ok = ok and val < rule['lt']
    if 'ge' in rule:
        ok = ok and val >= rule['ge']
    return 'PASS' if ok else 'FAIL'


def main():
    manifest_shots = []
    stats_views = {}
    by_kind = {}
    total_png_bytes = 0
    integ = {'missing_files': [], 'width_ok': True, 'height_ok': True, 'quality_std': True, 'json_ok': True,
             'net_missing': [], 'exceptions_total': 0, 'console_errors_total': 0, 'console_warnings_max': 0,
             'requests_total': 0, 'ge400_total': 0, 'failed_total': 0, 'canceled_total': 0}
    all_status = {}
    menu_net = None
    for sh in SHOTS:
        name = sh['name']
        png_rel = f'previews/base10_{name}.png'
        json_rel = f'previews/base10_{name}.json'
        png_abs = os.path.join(OUT, png_rel)
        json_abs = os.path.join(OUT, json_rel)
        if not os.path.exists(png_abs) or not os.path.exists(json_abs):
            integ['missing_files'].append(name)
            continue
        shot = json.load(open(json_abs, encoding='utf-8'))
        info = shot.get('info') or {}
        st = image_stats(png_abs)
        st['file'] = png_rel
        png_sha = sha256_file(png_abs)
        json_sha = sha256_file(json_abs)
        total_png_bytes += os.path.getsize(png_abs)
        if st['width'] != 1280:
            integ['width_ok'] = False
        if st['height'] != 720:
            integ['height_ok'] = False
        if info.get('quality') != 'std':
            integ['quality_std'] = False
        if not shot.get('ok'):
            integ['json_ok'] = False
        cam = (info.get('camera') or {}).get('pos')
        rover = (info.get('rover') or {}).get('pos')
        view = VIEWS.get(sh['view']) if sh['view'] else None
        fwd_actual = None
        heading_err = None
        orbit_dist = None
        cam_to_rover = None
        if cam and rover and view:
            d = [round(rover[0] - cam[0], 3), round(rover[2] - cam[2], 3)]
            cam_to_rover = d
            fwd_actual = [round(rover[0] - cam[0], 3), round(rover[2] - cam[2], 3)]
            heading_err = angle_between(d, view['forward'])
            orbit_dist = round(math.hypot(rover[0] - cam[0], rover[2] - cam[2]), 3)
        env = info.get('envState') or {}
        net, net_rel = read_net(name)
        net_summary = None
        if net is None:
            integ['net_missing'].append(name)
        else:
            net_summary = net.get('summary') or {}
            integ['requests_total'] += net_summary.get('total', 0)
            integ['ge400_total'] += net_summary.get('ge400', 0)
            integ['failed_total'] += net_summary.get('failed', 0)
            integ['canceled_total'] += net_summary.get('canceled', 0)
            for k, v in (net_summary.get('byStatus') or {}).items():
                all_status[k] = all_status.get(k, 0) + v
            if name == 'menu':
                menu_net = net
        con = info.get('console') or {}
        integ['exceptions_total'] += len(con.get('exceptions') or [])
        integ['console_errors_total'] += len(con.get('errors') or [])
        integ['console_warnings_max'] = max(integ['console_warnings_max'], len(con.get('warnings') or []))
        shot_meta = None
        if sh['kind'] == 'show':
            s = info.get('shot') or {}
            shot_meta = {
                'kind': 'show', 'triggered': s.get('triggered'), 'program': s.get('program'), 'target': s.get('target'),
                'steps': s.get('steps'), 'dt': s.get('dt'), 'state': s.get('state'), 'uShow': s.get('uShow'),
                'envShow': s.get('envShow'),
                'counts': {k: v for k, v in (s.get('counts') or {}).items() if isinstance(v, (int, float))},
            }
        elif sh['kind'] == 'bolt':
            s = info.get('shot') or {}
            shot_meta = {
                'kind': 'bolt', 'trigger': s.get('trigger'), 'replayTrigger': s.get('replayTrigger'),
                'strength': s.get('strength'), 'dt': s.get('dt'), 'probeSteps': s.get('probeSteps'),
                'peakStep': s.get('peakStep'), 'peakVal': s.get('peakVal'), 'finalFlash': s.get('finalFlash'),
                'envFlash': s.get('envFlash'), 'skyFlash': s.get('skyFlash'), 'counts': s.get('counts'),
            }
        elif sh['kind'] == 'menu':
            m = info.get('menu') or {}
            ms = m.get('state') or {}
            shot_meta = {
                'kind': 'menu', 'ready': m.get('ready'), 'menuVisible': ms.get('menuVisible'),
                'loaderHidden': ms.get('loaderHidden'), 'backgroundImage': ms.get('backgroundImage'),
                'coverResource': ms.get('coverResource'), 'cover': ms.get('cover'), 'fonts': ms.get('fonts'),
                'startBtn': ms.get('startBtn'), 'startLabel': ms.get('startLabel'), 'wordmark': ms.get('wordmark'),
                'title': ms.get('title'),
            }
        rec = {
            'view': name,
            'kind': sh['kind'],
            'mode': sh['mode'],
            'viewpoint': sh['view'],
            'image': png_rel,
            'png_sha256': png_sha,
            'png_bytes': os.path.getsize(png_abs),
            'width': st['width'], 'height': st['height'],
            'shot_json': json_rel,
            'shot_json_sha256': json_sha,
            'net_json': net_rel,
            'net_json_sha256': sha256_file(os.path.join(OUT, net_rel)) if net_rel else None,
            'args': sh['args'],
            'command': 'node .ultramath/smy30sq63/m13/out/shot10.mjs .ultramath/smy30sq63/m13/previews/base10_' + name + ' ' + ' '.join(sh['args']),
            'request': (dict(view, face_kind=('chase' if sh['mode'] == 'chase' else 'photo')) if view else None),
            'effective': {
                'rover_pos': rover, 'rover_yaw_rad': (info.get('rover') or {}).get('yaw'),
                'camera_pos': cam, 'camera_fov': (info.get('camera') or {}).get('fov'),
                'view_forward_xz': fwd_actual, 'heading_error_deg': heading_err,
                'orbit_dist_m': orbit_dist,
            },
            'env': {
                'dayT_pin': sh.get('day'), 'nightF': env.get('nightF'), 'duskF': env.get('duskF'),
                'dayF': env.get('dayF'), 'stormF': env.get('stormF'), 'clock': env.get('clock'),
                'fogDensity': info.get('fogDensity'), 'fogColor': info.get('fogColor'),
                'lights': info.get('lights'), 'envTune': info.get('envTune'), 'exposure': info.get('exposure'),
                'envFlash': info.get('envFlash'), 'envShow': info.get('envShow'),
            },
            'render': {
                'quality': info.get('quality'), 'pixelRatio': info.get('pixelRatio'),
                'drawSize': info.get('drawSize'), 'frameStats': info.get('frameStats'),
                'post': info.get('post'), 'skyUniforms': info.get('skyUniforms'),
            },
            'modules': {
                'neon_counts_summary': summarize_neon(info.get('neon')),
                'megacity': summarize_megacity(info.get('megacity')),
                'nightShow': info.get('nightShow'),
                'thunder': info.get('thunder'),
                'wetGround': info.get('wetGround'),
                'skyHolo': info.get('skyHolo'),
                'nightAudio': info.get('nightAudio'),
                'showBeams': info.get('showBeams'),
                'showOn': info.get('showOn'),
                'modules': info.get('modules'),
            },
            'shot_meta': shot_meta,
            'network': ({'summary': net_summary, 'file': net_rel} if net_summary is not None else None),
            'console': {k: len(v or []) for k, v in con.items()},
            'timing': shot.get('timing'),
            'tool': {'shot': shot.get('tool'), 'version': shot.get('version'), 'kind': shot.get('kind')},
        }
        manifest_shots.append(rec)
        stats_views[name] = st
        by_kind.setdefault(sh['kind'], {})[name] = st

    manifest = {
        'generator': 'm13/scripts/base10_audit.py',
        'version': 2,
        'round': 'RED STARBASE R10 baseline on the R9 working tree (HEAD faf9383), src/public/assets unmodified',
        'tool_chain': {'shot': 'out/shot10.mjs', 'stats': 'out/stats10.py',
                       'runner': 'scripts/shoot_base10.sh', 'assemble': 'scripts/base10_audit.py'},
        'chrome': 'chrome-headless-shell 159 (SwiftShader WebGL2), 1280x720, --wait=2500, auto quality std',
        'view_table': {
            'photo': 'warp face = pos - forward*100 (camera at rover + dir(face)*cos(0.22)*8 looking back)',
            'chase': 'warp face = pos + forward*100 (rover heads along the visible scene; camera ~8.7 m behind, fov 56)',
            'views': VIEWS,
        },
        'shots_expected': [s['name'] for s in SHOTS],
        'counts': {k: len(v) for k, v in sorted(by_kind.items())},
        'total_png_bytes': total_png_bytes,
        'targets_reference_r10': TARGETS,
        'integrity': integ,
        'network_overall': {'byStatus': all_status,
                            'menu_afterglow': [
                                {'url': r['url'], 'status': r['status'], 'mime': r['mime'], 'encodedBytes': r['encodedBytes'],
                                 'failed': r['failed']}
                                for r in ((menu_net or {}).get('requests') or []) if 'afterglow.png' in r['url']]},
        'shots': manifest_shots,
    }
    os.makedirs(os.path.join(OUT, 'audits'), exist_ok=True)
    with open(os.path.join(OUT, 'audits', 'base10_manifest.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(manifest, indent=1, ensure_ascii=False) + '\n')

    # ── statistics + derived verdicts against the Round-10 targets ──────────────────────────────
    agg = {k: aggregate_stats(v) for k, v in sorted(by_kind.items())}
    agg['all14'] = aggregate_stats(stats_views)
    night_names = [s['name'] for s in SHOTS if s['kind'] == 'night']
    night = by_kind.get('night', {})
    derived = {}
    if len(night) == len(night_names):
        m = agg['night']['metric_means']
        medians = {n: night[n]['median'] for n in night_names}
        tbrs = {n: night[n]['band_ratios']['top_over_bottom'] for n in night_names}
        hbars = {n: night[n]['hbar']['share_pct'] for n in night_names}
        thicks = {n: night[n]['hbar']['mean_thick_px'] for n in night_names}
        brs = {n: night[n]['blue_red_ratio'] for n in night_names}
        clips = {n: night[n]['clip_any_pct'] for n in night_names}
        key_tbr = {n: tbrs[n] for n in ('start', 'hub', 'site_e') if n in tbrs}
        tbr_max = max(key_tbr.values())
        med_mean = round(sum(medians.values()) / len(medians), 3)
        d = {
            'night_median_by_view': medians,
            'night_median_max': round(max(medians.values()), 3),
            'night_median_mean': med_mean,
            'night_mean_mean': round(m.get('mean', 0), 3),
            'night_clip_any_max': round(max(clips.values()), 4),
            'night_clip_any_mean': round(m.get('clip_any_pct', 0), 4),
            'night_tbr_by_view': {n: round(v, 4) for n, v in tbrs.items()},
            'night_tbr_start_hub_site_e_max': round(tbr_max, 4),
            'night_blue_red_ratio_mean': round(m.get('blue_red_ratio', 0), 4),
            'night_blue_red_ratio_by_view': {n: round(v, 4) for n, v in brs.items()},
            'night_hbar_share_pct_mean': round(m.get('hbar.share_pct', 0), 4),
            'night_hbar_share_pct_max': round(max(hbars.values()), 4),
            'night_hbar_mean_thick_px_mean': round(m.get('hbar.mean_thick_px', 0), 3),
            'night_hbar_mean_thick_px_max': round(max(thicks.values()), 3),
            'night_dark_pct_mean': round(m.get('dark_pct', 0), 4),
            'night_cyan_pct_mean': round(m.get('cyan.pct', 0), 3),
            'night_magenta_pct_mean': round(m.get('magenta.pct', 0), 3),
            'night_amber_pct_mean': round(m.get('amber.pct', 0), 3),
        }
        d['verdicts_vs_r10_targets'] = {
            'night_median_each_max': verdict(d['night_median_max'], TARGETS['night_median_each_max']),
            'night_median_mean': verdict(d['night_median_mean'], TARGETS['night_median_mean']),
            'night_mean_mean': verdict(d['night_mean_mean'], TARGETS['night_mean_mean']),
            'clip_any_pct': verdict(d['night_clip_any_mean'], TARGETS['clip_any_pct']),
            'night_tbr_start_hub_site_e_max': verdict(d['night_tbr_start_hub_site_e_max'], TARGETS['night_tbr_start_hub_site_e_max']),
            'blue_red_ratio_mean': verdict(d['night_blue_red_ratio_mean'], TARGETS['blue_red_ratio_mean']),
            'hbar_share_pct_mean': verdict(d['night_hbar_share_pct_mean'], TARGETS['hbar_share_pct_mean']),
            'hbar_mean_thick_px': verdict(d['night_hbar_mean_thick_px_mean'], TARGETS['hbar_mean_thick_px']),
        }
        derived['night'] = d
    if 'storm' in by_kind and 'storm_start' in by_kind['storm']:
        s = by_kind['storm']['storm_start']
        derived['storm'] = {
            'median': s['median'], 'mean': s['mean'], 'p5': s['p5'], 'p95': s['p95'],
            'clip_any_pct': s['clip_any_pct'], 'dark_pct': s['dark_pct'],
            'top_over_bottom': s['band_ratios']['top_over_bottom'],
            'blue_red_ratio': s['blue_red_ratio'], 'cyan_pct': s['cyan']['pct'],
            'magenta_pct': s['magenta']['pct'], 'amber_pct': s['amber']['pct'],
            'hbar_share_pct': s['hbar']['share_pct'], 'hbar_mean_thick_px': s['hbar']['mean_thick_px'],
            'stormF': (manifest_shots[[x['view'] for x in manifest_shots].index('storm_start')]['env'].get('stormF') if any(x['view'] == 'storm_start' for x in manifest_shots) else None),
            'verdicts_vs_r10_targets': {'storm_median': verdict(s['median'], TARGETS['storm_median'])},
        }
    if 'chase' in by_kind:
        ch = by_kind['chase']
        derived['chase'] = {
            'views': {n: {'mean': v['mean'], 'median': v['median'], 'clip_any_pct': v['clip_any_pct'],
                          'blue_red_ratio': v['blue_red_ratio'], 'top_over_bottom': v['band_ratios']['top_over_bottom'],
                          'hbar_share_pct': v['hbar']['share_pct'], 'hbar_mean_thick_px': v['hbar']['mean_thick_px'],
                          'dark_pct': v['dark_pct']} for n, v in sorted(ch.items())},
        }
    for kind in ('dusk', 'day'):
        if kind in by_kind:
            n = [s['name'] for s in SHOTS if s['kind'] == kind][0]
            v = by_kind[kind][n]
            derived[kind] = {'view': n, 'median': v['median'], 'mean': v['mean'], 'p5': v['p5'], 'p95': v['p95'],
                             'top_over_bottom': v['band_ratios']['top_over_bottom'], 'blue_red_ratio': v['blue_red_ratio'],
                             'cyan_pct': v['cyan']['pct'], 'magenta_pct': v['magenta']['pct'], 'amber_pct': v['amber']['pct'],
                             'clip_any_pct': v['clip_any_pct']}
    # show / bolt / menu semantic checks from the shot JSONs (not image stats)
    by_name = {x['view']: x for x in manifest_shots}

    def info_of(name):
        p = os.path.join(OUT, 'previews', f'base10_{name}.json')
        return json.load(open(p, encoding='utf-8')).get('info', {}) if os.path.exists(p) else {}

    if 'show_hub' in stats_views and 'hub' in stats_views:
        si = info_of('show_hub')
        s = si.get('shot') or {}
        st = s.get('state') or {}
        derived['show'] = {
            'triggered': s.get('triggered'), 'target_t': s.get('target'), 'steps': s.get('steps'),
            'state': st, 'uShow': s.get('uShow'), 'envShow': s.get('envShow'),
            'showOn': si.get('showOn'),
            'mean_delta_vs_hub': round(stats_views['show_hub']['mean'] - stats_views['hub']['mean'], 3),
            'median_delta_vs_hub': round(stats_views['show_hub']['median'] - stats_views['hub']['median'], 3),
            'active_at_t': bool(st.get('active') and abs((st.get('t') or 0) - 23.0) < 0.05),
            'level': st.get('level'),
        }
    if 'bolt_start' in stats_views and 'start' in stats_views:
        bi = info_of('bolt_start')
        s = bi.get('shot') or {}
        derived['bolt'] = {
            'peakStep': s.get('peakStep'), 'peakVal': s.get('peakVal'), 'finalFlash': s.get('finalFlash'),
            'envFlash': s.get('envFlash'), 'skyFlash': s.get('skyFlash'), 'dt': s.get('dt'),
            'flash_peak_ge_0p5': bool((s.get('finalFlash') or 0) >= 0.5),
            'sky_equals_env': (s.get('skyFlash') is not None and s.get('envFlash') is not None
                               and abs(s['skyFlash'] - s['envFlash']) < 1e-3),
            'sky_uniform_uFlash': (bi.get('skyUniforms') or {}).get('uFlash'),
            'counts': s.get('counts'),
            'mean_delta_vs_start': round(stats_views['bolt_start']['mean'] - stats_views['start']['mean'], 3),
            'median_delta_vs_start': round(stats_views['bolt_start']['median'] - stats_views['start']['median'], 3),
        }
    if 'menu' in stats_views:
        mi = info_of('menu')
        m = mi.get('menu') or {}
        ms = m.get('state') or {}
        res = ms.get('coverResource') or []
        derived['menu'] = {
            'menuVisible': ms.get('menuVisible'), 'loaderHidden': ms.get('loaderHidden'),
            'backgroundImage': ms.get('backgroundImage'),
            'cover_ok': bool(m.get('coverOk')),
            'cover_natural': ms.get('cover'),
            'cover_http': [{'url': r.get('name'), 'status': r.get('responseStatus'), 'transferSize': r.get('transferSize')} for r in res],
            'fonts': ms.get('fonts'), 'startLabel': ms.get('startLabel'), 'wordmark': ms.get('wordmark'),
            'stats': {'mean': stats_views['menu']['mean'], 'median': stats_views['menu']['median'],
                      'clip_any_pct': stats_views['menu']['clip_any_pct'], 'dark_pct': stats_views['menu']['dark_pct'],
                      'cyan_pct': stats_views['menu']['cyan']['pct'], 'amber_pct': stats_views['menu']['amber']['pct']},
        }
    derived['network'] = {
        'requests_total': integ['requests_total'], 'ge400_total': integ['ge400_total'],
        'failed_total': integ['failed_total'], 'canceled_total': integ['canceled_total'],
        'byStatus': all_status,
        'verdict_zero_bad': 'PASS' if (integ['ge400_total'] == 0 and integ['failed_total'] == 0) else 'FAIL',
    }
    derived['console'] = {
        'exceptions_total': integ['exceptions_total'], 'errors_total': integ['console_errors_total'],
        'warnings_max_per_shot': integ['console_warnings_max'],
        'verdict_no_exceptions': 'PASS' if integ['exceptions_total'] == 0 else 'FAIL',
    }
    derived['integrity'] = integ

    out = {
        'tool': 'base10_audit.py', 'version': 2,
        'params': PARAMS,
        'baseline_set_night': night_names,
        'views': stats_views,
        'aggregate': agg,
        'derived': derived,
        'targets_reference_r10': TARGETS,
    }
    with open(os.path.join(OUT, 'audits', 'base10_stats.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    print(json.dumps({'ok': not integ['missing_files'], 'shots': len(manifest_shots),
                      'missing': integ['missing_files'],
                      'out': ['audits/base10_manifest.json', 'audits/base10_stats.json'],
                      'night_verdicts': (derived.get('night') or {}).get('verdicts_vs_r10_targets'),
                      'storm_verdict': (derived.get('storm') or {}).get('verdicts_vs_r10_targets'),
                      'network': {k: derived['network'][k] for k in ('requests_total', 'ge400_total', 'failed_total', 'verdict_zero_bad')}},
                     indent=1, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
