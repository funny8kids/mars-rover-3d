#!/usr/bin/env python3
"""Read-only baseline metrics for the RED STARBASE 1.4.0 repo.

Usage:  python3 metrics_collect.py [repo_root]   (default: ../../.. relative to this file's dir)
Writes nothing to the repo; prints a text report to stdout.
Every number quoted in RISK-REGISTER-3A.md should be reproducible from this script
or named directly from the cited file:line.
"""
import os, re, sys, glob, subprocess, json

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, sys.argv[1] if len(sys.argv) > 1 else os.path.join('..', '..', '..')))

def sh(cmd):
    try:
        return subprocess.run(cmd, cwd=ROOT, shell=True, capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception as e:
        return f'<err {e}>'

def read(p):
    return open(os.path.join(ROOT, p), encoding='utf-8', errors='ignore').read()

out = []
def P(*a): out.append(' '.join(str(x) for x in a))

P('== RED STARBASE baseline metrics ==')
P('repo:', ROOT)
pkg = json.loads(read('package.json'))
P('version:', pkg.get('version'), '| deps:', ','.join(pkg.get('dependencies', {})), '| devDeps:', ','.join(pkg.get('devDependencies', {})))
P('scripts:', ','.join(pkg.get('scripts', {})))

# --- source size ---
js = sorted(glob.glob(os.path.join(ROOT, 'src', '**', '*.js'), recursive=True))
css = sorted(glob.glob(os.path.join(ROOT, 'src', '**', '*.css'), recursive=True))
loc = lambda fs: sum(len(open(f, encoding='utf-8', errors='ignore').read().splitlines()) for f in fs)
P('src js files:', len(js), 'lines:', loc(js), '| css lines:', loc(css))
main = read('src/main.js').splitlines()
P('src/main.js lines:', len(main))
for i, l in enumerate(main, 1):
    if l.startswith('function update(dt)'):
        start = i
    if l.startswith('function tick()'):
        P('  update(dt) starts line', start, '; tick() starts line', i, '=> update body ~', i - start, 'lines')
        break

# --- tools / tests ---
tools_all = [f for f in glob.glob(os.path.join(ROOT, 'tools', '**', '*'), recursive=True) if os.path.isfile(f) and f.rsplit('.', 1)[-1] in ('mjs', 'js', 'py', 'sh')]
sol = [f for f in glob.glob(os.path.join(ROOT, 'tools', 'sol', '*')) if os.path.isfile(f)]
cdp = [f for f in glob.glob(os.path.join(ROOT, 'tools', '*')) if os.path.isfile(f) and ('cdp' in os.path.basename(f) or 'probe' in os.path.basename(f) or 'audit' in os.path.basename(f))]
logs = glob.glob(os.path.join(ROOT, 'tools', 'logs', '*'))
P('tools scripts:', len(tools_all), 'lines:', loc(tools_all))
P('tools/sol files:', len(sol), 'lines:', loc(sol))
P('tools CDP/probe/audit scripts:', len(cdp), '| tools/logs files:', len(logs))

# --- assets ---
def dirsize(pat):
    fs = [f for f in glob.glob(os.path.join(ROOT, pat), recursive=True) if os.path.isfile(f)]
    return len(fs), sum(os.path.getsize(f) for f in fs)
glb = dirsize('public/assets/*.glb')
audio = dirsize('public/assets/audio/*')
assets = dirsize('public/assets/**/*')
P('glb:', glb[0], 'files', round(glb[1] / 1e6, 2), 'MB | audio:', audio[0], 'files', round(audio[1] / 1e6, 2), 'MB | assets total:', assets[0], 'files', round(assets[1] / 1e6, 2), 'MB')
big = sorted(((os.path.getsize(f), os.path.basename(f)) for f in glob.glob(os.path.join(ROOT, 'public/assets/*.glb'))), reverse=True)[:5]
P('largest glb:', ', '.join(f'{n} {s/1e6:.1f}MB' for s, n in big))

# --- world geometry constants ---
cfg = read('src/config.js')
def const(name, text=cfg):
    m = re.search(r'export const ' + name + r'\s*=\s*([^;]+);', text)
    return m.group(1).strip() if m else '?'
P('ISLAND:', const('ISLAND'), '| RIM face via code (RIM_DISC_R-RIM_DISC):', (243.6 - 3.6))
P('TERRAIN:', const('TERRAIN'))
P('playable area (radius 240 m):', round(3.14159265 * 240 * 240), 'm2 =', round(3.14159265 * 240 * 240 / 1e6, 3), 'km2')
P('ring RING=175 => ring road circumference:', round(2 * 3.14159265 * 175), 'm (release doc: ~1.1 km outer ring)')

# --- content counts from source, not from docs ---
def count(pattern, path):
    s = read(path)
    return len(re.findall(pattern, s, re.M))
P('ZONES keys:', len(re.findall(r'^\s{2}[a-zA-Z]+\s*:\s*\{', read('src/config.js').split('export const ZONES')[1].split('};')[0], re.M)))
P('LIVERIES:', count(r"\b(?:zh|en)\s*:\s*['\"]", 'src/vehicle/livery.js') // 2)
P('upgrades:', count(r'^\s{2}[a-z]+:\[', 'src/expedition.js'))
P('courses:', count(r"\{name:\[", 'src/expedition.js'))
P('deliveries:', count(r"\{name:\[", 'src/deliveries.js'), '(3 story + mineHaul + stormRelay)')
for f in ['src/deliveries.js']:
    pass
P('contracts TEMPLATES:', count(r"type: '", 'src/contracts.js'), '| SOL=', re.search(r'const SOL = (\d+)', read('src/contracts.js')).group(1))
P('dispatch depots:', count(r"\{id:'[A-D]'", 'src/dispatch.js'), '| duration=', re.search(r'export const duration=(\d+)', read('src/dispatch.js')).group(1), 's | unload=', re.search(r'unload=([\d.]+)', read('src/dispatch.js')).group(1), 's')
P('frontier circuit gates: 32 (Array.from length in src/frontier.js:29)')
P('letters:', count(r"^\s*\[-?\d", 'src/ui/letters.js'))
P('audio cue ids:', len(set(re.findall(r"cue\('([a-zA-Z]+)'\)", ''.join(read(f) for f in js)))))
P('localStorage keys (rsb.* literals):', ', '.join(sorted(set(re.findall(r"rsb\.[A-Za-z0-9._-]+", ''.join(read(f) for f in js))))))

# --- orphan modules (static import graph) ---
imported = set()
for f in js:
    s = open(f, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r"(?:from|import)\s*\(?['\"]([^'\"]+)['\"]", s):
        p = m.group(1)
        if p.startswith('.'):
            imported.add(os.path.normpath(os.path.join(os.path.dirname(f), p)))
orph = [os.path.relpath(f, ROOT) for f in js if f not in imported and not f.endswith('main.js')]
P('src modules never imported by any src module:', len(orph))
for f in orph:
    P('   ', f, len(read(f).splitlines()), 'lines')

# --- text volume ---
def cjk_strings():
    tot = 0
    uniq = set()
    for f in js + [os.path.join(ROOT, 'index.html')]:
        s = open(f, encoding='utf-8', errors='ignore').read()
        s = re.sub(r'/\*.*?\*/', '', s, flags=re.S)
        keep = []
        for ln in s.split('\n'):
            i = ln.find('//')
            if i >= 0:
                b = ln[:i]
                if b.count("'") % 2 == 0 and b.count('"') % 2 == 0 and b.count('`') % 2 == 0:
                    ln = b
            keep.append(ln)
        for a, b, c in re.findall(r"'([^'\n]*)'|\"([^\"\n]*)\"|`([^`]*)`", '\n'.join(keep)):
            lit = a or b or c
            n = sum(1 for ch in lit if '\u4e00' <= ch <= '\u9fff')
            if n:
                tot += n
                uniq.add(lit)
    return tot, len(uniq), sum(1 for lit in uniq for ch in lit if '\u4e00' <= ch <= '\u9fff')
t, u, uc = cjk_strings()
P('CJK chars in string literals (crude, duplicates):', t, '| unique literals:', u, '| CJK in unique literals:', uc)

# --- git facts ---
P('git commits:', sh('git log --oneline | wc -l'))
P('git commit dates:', sh('git log --format=%ad --date=short | sort | uniq -c | tail -3 | tr "\\n" ";"'))
P('1.4.0 commit (fe0115e):', sh("git show --shortstat --format='%h %ad' --date=short fe0115e | tr '\\n' ' '"))
P('1.4.0 src insertions/deletions:', sh("git show --numstat --format='' fe0115e -- src | awk -F'\\t' '$1!=\"-\"{a+=$1;d+=$2} END{print a\" / \"d}'"))

print('\n'.join(out))
