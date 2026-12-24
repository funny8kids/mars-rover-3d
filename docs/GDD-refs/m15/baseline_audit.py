#!/usr/bin/env python3
"""RED STARBASE 1.4.0 — read-only baseline audit for the content/QA/telemetry toolchain (m15, d16).
Usage: python3 baseline_audit.py [--root PATH] [--out baseline.json]
No third-party deps. Reads the repo only; writes only the requested output file.
"""
import argparse, glob, json, os, re, sys
from collections import Counter
from pathlib import Path

def read(p):
    try:
        return Path(p).read_text(encoding='utf-8')
    except Exception:
        return ''

def walk(root, pat):
    return sorted(glob.glob(os.path.join(root, pat), recursive=True))

# ---------- i18n: parse EN object literal and literal call sites ----------
def parse_en_keys(text):
    marker = 'const EN = {'
    if marker not in text:
        return [], []
    start = text.index(marker) + len(marker)
    i, depth, q, esc = start, 1, None, False
    body = []
    while depth > 0 and i < len(text):
        c = text[i]
        nxt = text[i+1] if i+1 < len(text) else ''
        if q:
            body.append(c)
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == q: q = None
            i += 1; continue
        if c == '/' and nxt == '/':
            while i < len(text) and text[i] != '\n': i += 1
            continue
        if c == '/' and nxt == '*':
            i += 2
            while i+1 < len(text) and not (text[i] == '*' and text[i+1] == '/'): i += 1
            i += 2; continue
        if c in "'\"`":
            q = c; body.append(c); i += 1; continue
        if c == '{': depth += 1
        if c == '}': depth -= 1
        if depth > 0: body.append(c)
        i += 1
    body = ''.join(body)
    segs, cur, depth, q, esc = [], '', 0, None, False
    for c in body:
        if q:
            cur += c
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == q: q = None
            continue
        if c in "'\"`": q = c; cur += c; continue
        if c in '{[(': depth += 1
        if c in '}])': depth -= 1
        if c == ',' and depth == 0:
            segs.append(cur); cur = ''
        else:
            cur += c
    if cur.strip(): segs.append(cur)
    keys, bad = [], []
    for sg in segs:
        sg = sg.strip()
        if not sg: continue
        m = re.match(r"^(?:'((?:[^'\\]|\\.)*)'|\"((?:[^\"\\]|\\.)*)\"|([A-Za-z0-9_\u4e00-\u9fff][^:]*?))\s*:", sg, re.S)
        if m:
            keys.append(m.group(1) or m.group(2) or m.group(3).strip())
        else:
            bad.append(sg[:80])
    return keys, bad

def i18n_audit(root, src_files):
    text = read(os.path.join(root, 'src/i18n.js'))
    keys, bad = parse_en_keys(text)
    K = set(keys)
    missing, literal_t, literal_tr, tr_calls, dynamic_t = {}, 0, 0, 0, 0
    zh_eq_en, empty_en, placeholder_bad = [], [], []
    for f in src_files:
        rel = os.path.relpath(f, root)
        txt = read(f)
        tr_calls += len(re.findall(r'\btr\(', txt))
        for m in re.finditer(r"\btr\(\s*'((?:[^'\\]|\\.)*)'\s*,\s*'((?:[^'\\]|\\.)*)'", txt):
            literal_tr += 1
            zh, en = m.group(1), m.group(2)
            if zh == en: zh_eq_en.append((rel, zh))
            if not en.strip(): empty_en.append((rel, zh))
            pz = set(re.findall(r'\{[A-Za-z0-9_]+\}', zh)); pe = set(re.findall(r'\{[A-Za-z0-9_]+\}', en))
            if pz != pe: placeholder_bad.append((rel, zh, en))
        for m in re.finditer(r"(?<![A-Za-z_$])t\(\s*'((?:[^'\\]|\\.)*)'\s*\)", txt):
            literal_t += 1
            k = m.group(1)
            if k not in K:
                missing.setdefault(k, []).append(rel)
        dynamic_t += len(re.findall(r"(?<![A-Za-z_$])t\(\s*(?!['\"])", txt))
    dups = sorted([k for k, v in Counter(keys).items() if v > 1])
    # template literal tr pairs
    tmpl_pair = sum(len(re.findall(r"\btr\(\s*`[^`]*`\s*,\s*`[^`]*`", read(f))) for f in src_files)
    # CJK chars in src/**/*.js
    cjk = sum(len(re.findall(r'[\u4e00-\u9fff]', read(f))) for f in src_files)
    return {
        'en_entries_total': len(keys), 'en_entries_unique': len(K), 'en_parse_failed': bad,
        'duplicate_en_keys': dups,
        't_literal_calls': literal_t, 't_dynamic_calls': dynamic_t,
        't_literal_missing_in_en': sum(len(v) for v in missing.values()),
        't_literal_missing_unique': len(missing),
        't_missing_by_key': {k: sorted(set(v)) for k, v in sorted(missing.items())},
        'tr_calls_total': tr_calls, 'tr_literal_pairs': literal_tr, 'tr_template_pairs': tmpl_pair,
        'tr_call_sites_without_literal_pair': tr_calls - literal_tr - tmpl_pair,
        'tr_zh_equals_en': zh_eq_en[:10], 'tr_empty_en': empty_en[:10],
        'tr_placeholder_mismatch': placeholder_bad[:10],
        'en_table_words_approx': sum(len(v.split()) for v in re.findall(r":\s*'([^']*)'", text)),
        'cjk_chars_in_src_js': cjk,
    }

# ---------- import graph / orphan modules ----------
def import_graph(root, src_files):
    imports = {}
    for f in src_files:
        txt = read(f)
        deps = []
        for m in re.finditer(r"(?:from|import)\s*['\"]([^'\"]+)['\"]", txt):
            d = m.group(1)
            if d.startswith('.'):
                p = os.path.normpath(os.path.join(os.path.dirname(f), d))
                deps.append(p)
        imports[f] = deps
    roots = [os.path.join(root, 'src/main.js')]
    reach, stack = set(), roots[:]
    while stack:
        f = stack.pop()
        if f in reach: continue
        reach.add(f)
        for d in imports.get(f, []):
            for cand in (d, d + '.js', os.path.join(d, 'index.js')):
                if cand in imports:
                    stack.append(cand)
    orphans = []
    for f in src_files:
        if f not in reach:
            orphans.append({'path': os.path.relpath(f, root), 'lines': read(f).count('\n')})
    return {'reachable_from_main': len(reach), 'orphans': orphans, 'orphan_lines': sum(o['lines'] for o in orphans)}

# ---------- content inventory (regex on canonical data tables) ----------
def block(text, start_marker, end_marker='\n};'):
    i = text.find(start_marker)
    if i < 0: return ''
    j = text.find(end_marker, i + len(start_marker))
    return text[i:j if j >= 0 else len(text)]

def arr_block(text, start_marker):
    i = text.find(start_marker)
    if i < 0: return ''
    j = text.find('\n];', i + len(start_marker))
    return text[i:j if j >= 0 else len(text)]

def content_inventory(root):
    cfg = read(os.path.join(root, 'src/config.js'))
    zones = block(cfg, 'export const ZONES = {')
    zone_entries = re.findall(r"^\s{2}(\w+):\s*\{", zones, re.M)
    zones_with_pad = re.findall(r"^\s{2}(\w+):\s*\{[^\n]*padHeight", zones, re.M)
    fp = read(os.path.join(root, 'src/world/frontierPlan.js'))
    sites = re.findall(r"\{id:'([^']+)'", arr_block(fp, 'export const SITES=['))
    landmarks = re.findall(r"\{id:'([^']+)'", arr_block(fp, 'export const LANDMARKS=['))
    pods = re.search(r'PODS=\[\[[^\]]+\],\[[^\]]+\],\[[^\]]+\],\[[^\]]+\]\]', fp)
    ct = read(os.path.join(root, 'src/contracts.js'))
    tpl = block(ct, 'const TEMPLATES = [')
    tpl_types = re.findall(r"type:\s*'([^']+)'", tpl)
    tpl_rewards = [int(x) for x in re.findall(r"reward:\s*(\d+)", tpl)]
    tpl_counts = [int(x) for x in re.findall(r"targetCount:\s*(\d+)", tpl)]
    tpl_modes = re.findall(r"mode:\s*'([^']+)'", tpl)
    dl = read(os.path.join(root, 'src/deliveries.js'))
    dl_limits = [int(x) for x in re.findall(r"limit:\s*(\d+)", dl)]
    dl_names = re.findall(r"name:\['([^']+)'", dl)
    dp = read(os.path.join(root, 'src/dispatch.js'))
    depots = re.findall(r"\{id:'([^']+)'", block(dp, 'export const depots=['))
    dur = re.search(r'export const duration=([\d.]+),\s*dockRadius=([\d.]+),\s*unload=([\d.]+)', dp)
    ex = read(os.path.join(root, 'src/expedition.js'))
    courses = arr_block(ex, 'export const courses=[')
    course_names = re.findall(r"name:\['([^']+)'", courses)
    course_paths = re.findall(r"path:\[(\[[^\]]+\](?:,\[[^\]]+\])*)\]", courses)
    course_gates = [len(re.findall(r'\[', p)) for p in course_paths]
    upgrades = re.findall(r"^\s{2}(\w+):\[", block(ex, 'export const upgrades={'), re.M)
    letter_blocks = re.findall(r"\[(-?\d+),(-?\d+),\[", read(os.path.join(root, 'src/ui/letters.js')))
    liveries = re.findall(r"zh:\s*'([^']+)'", read(os.path.join(root, 'src/vehicle/livery.js')))
    return {
        'zones_total': len(zone_entries), 'zone_keys': zone_entries,
        'zones_with_padHeight': len(zones_with_pad), 'zone_pad_keys': zones_with_pad,
        'frontier_sites': sites, 'frontier_landmarks': landmarks, 'frontier_pods': 4 if pods else None,
        'contract_templates': len(tpl_types), 'contract_template_types': tpl_types,
        'contract_template_rewards': tpl_rewards, 'contract_target_counts': tpl_counts,
        'contract_modes': tpl_modes,
        'freight_runs': len(dl_limits), 'freight_limits': dl_limits, 'freight_names': dl_names,
        'dispatch_depots': depots,
        'dispatch_duration_dockRadius_unload': list(dur.groups()) if dur else None,
        'time_trial_courses': len(course_names), 'time_trial_names': course_names,
        'time_trial_gates': course_gates,
        'upgrades': upgrades,
        'letters': len(letter_blocks), 'letter_coords': [list(map(int, x)) for x in letter_blocks],
        'liveries': len(liveries), 'livery_names': liveries,
    }

def storage_audit(root, src_files):
    keys = {}
    for f in src_files:
        rel = os.path.relpath(f, root)
        for m in re.finditer(r"['\"](rsb[._][A-Za-z0-9._]*)['\"]", read(f)):
            k = m.group(1)
            keys.setdefault(k, set()).add(rel)
    # merge dynamic prefixes
    out = {}
    for k, v in sorted(keys.items()):
        out[k] = sorted(v)
    versioned = {k: v for k, v in out.items() if re.search(r'\.v\d+$', k)}
    return {'keys': out, 'unique_patterns': len(out), 'explicitly_versioned': versioned}

def tooling_inventory(root, src_files):
    tools = [p for p in walk(root, 'tools/**/*') if os.path.isfile(p)]
    top = [p for p in os.listdir(os.path.join(root, 'tools')) if os.path.isfile(os.path.join(root, 'tools', p))]
    def ext(n): return sum(1 for p in top if p.endswith(n))
    glbs = walk(root, 'public/assets/**/*.glb')
    glb_sizes = [os.path.getsize(p) for p in glbs]
    all_src = ''.join(read(f) for f in src_files)
    glb_mentioned = sum(1 for p in glbs if os.path.splitext(os.path.basename(p))[0] in all_src)
    pk = read(os.path.join(root, 'package.json'))
    scripts = re.findall(r'"([^"]+)":\s*"([^"]*)"', block(pk, '"scripts": {', '\n  }'))
    ver = read(os.path.join(root, 'docs/VERIFICATION.md'))
    ci_line = next((i + 1 for i, l in enumerate(ver.splitlines()) if '仓库没有 CI' in l), None)
    return {
        'tools_files': len(tools), 'tools_top_level_scripts': sum(1 for p in top if p.endswith(('.mjs','.js','.py'))), 'tools_top_level_files': len(top),
        'tools_mjs': ext('.mjs'), 'tools_js': ext('.js'), 'tools_py': ext('.py'),
        'tools_cdp_scripts': len(glob.glob(os.path.join(root, 'tools/cdp-*'))),
        'tools_sol_files': len(glob.glob(os.path.join(root, 'tools/sol/*'))),
        'tools_blender_files': len(glob.glob(os.path.join(root, 'tools/blender/*'))),
        'tools_logs_files': len(glob.glob(os.path.join(root, 'tools/logs/*'))),
        'public_glb_files': len(glbs), 'public_glb_mb': round(sum(glb_sizes) / 1e6, 2),
        'glb_basenames_mentioned_in_src': glb_mentioned,
        'public_files_total': len([p for p in walk(root, 'public/**/*') if os.path.isfile(p)]),
        'package_scripts': dict(scripts),
        'verification_ci_sentence_line': ci_line,
    }

def main():
    ap = argparse.ArgumentParser()
    here = Path(__file__).resolve()
    default_root = here.parents[3]
    ap.add_argument('--root', default=str(default_root))
    ap.add_argument('--out', default=str(here.parent / 'baseline.json'))
    args = ap.parse_args()
    root = os.path.abspath(args.root)
    src_files = walk(root, 'src/**/*.js')
    js_lines = sum(read(f).count('\n') for f in src_files)
    inv = content_inventory(root)
    out = {
        'schema': 'rsb.baseline.v1',
        'repo': {'root': root, 'version': '1.4.0'},
        'src': {'js_files': len(src_files), 'js_lines': js_lines},
        'i18n': i18n_audit(root, src_files),
        'import_graph': import_graph(root, src_files),
        'content': inv,
        'storage': storage_audit(root, src_files),
        'tooling': tooling_inventory(root, src_files),
        'checks': {
            'node_available': bool(os.system('command -v node >/dev/null 2>&1') == 0),
            'git_head': re.findall(r'^([0-9a-f]{7,})', os.popen('git -C "%s" log --oneline -1 2>/dev/null' % root).read()),
        },
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    print('WROTE', args.out)
    print('src js files', out['src']['js_files'], 'lines', out['src']['js_lines'])
    print('i18n EN entries', out['i18n']['en_entries_total'], 'dups', len(out['i18n']['duplicate_en_keys']),
          'missing t()', out['i18n']['t_literal_missing_unique'])
    print('orphans', out['import_graph']['orphans'])
    print('content', {k: v for k, v in inv.items() if k.endswith(('_total', '_sites', '_landmarks', '_templates', '_depots', '_courses', '_runs', '_gates'))})
    print('storage patterns', out['storage']['unique_patterns'], 'versioned', list(out['storage']['explicitly_versioned']))
    print('tools', {k: v for k, v in out['tooling'].items() if k.startswith('tools_') or k.startswith('public_glb')})

if __name__ == '__main__':
    main()
