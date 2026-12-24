#!/usr/bin/env python3
"""glb_art_audit.py — RED STARBASE art-library baseline audit (stdlib only).

Usage:  python3 glb_art_audit.py [--repo <repo-root>] [--json out.json]

Reads only; prints a markdown-ish baseline (asset count / bytes / tris / verts /
embedded texture raw RGBA footprint / material count) and the runtime-loaded vs
never-loaded split. Used by the art & production pipeline chapter (direction 12).
"""
import argparse, glob, json, os, struct, sys

def glb_json(path):
    data = open(path, 'rb').read()
    magic, ver, length = struct.unpack('<III', data[:12])
    clen, ctype = struct.unpack('<II', data[12:20])
    return data, json.loads(data[20:20 + clen]), 20 + clen + 8

def tri_count(j):
    acc = j.get('accessors', [])
    tris = verts = prims = 0
    for m in j.get('meshes', []):
        for p in m.get('primitives', []):
            prims += 1
            if 'indices' in p:
                tris += acc[p['indices']]['count'] // 3
            else:
                pos = p.get('attributes', {}).get('POSITION')
                tris += (acc[pos]['count'] // 3) if pos is not None else 0
            pos = p.get('attributes', {}).get('POSITION')
            if pos is not None:
                verts += acc[pos]['count']
    return tris, verts, prims

def image_dims(b):
    if b[:8] == b'\x89PNG\r\n\x1a\n':
        return (*struct.unpack('>II', b[16:24]), 'png')
    if b[:2] == b'\xff\xd8':
        i = 2
        while i < len(b) - 9:
            if b[i] != 0xff:
                i += 1
                continue
            m = b[i + 1]
            if m in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack('>HH', b[i + 5:i + 9])
                return (w, h, 'jpg')
            L = struct.unpack('>H', b[i + 2:i + 4])[0]
            i += 2 + L
    return (0, 0, '?')

def asset_stub(path):
    data, j, boff = glb_json(path)
    tris, verts, prims = tri_count(j)
    acc = j.get('accessors', [])
    bvs = j.get('bufferViews', [])
    img_bytes = 0
    gpu_px = 0
    res = []
    for im in j.get('images', []):
        v = bvs[im['bufferView']]
        b = data[boff + v.get('byteOffset', 0): boff + v.get('byteOffset', 0) + v['byteLength']]
        w, h, fmt = image_dims(b)
        img_bytes += v['byteLength']
        gpu_px += w * h
        res.append(w)
    used = set()
    for a in acc:
        if 'bufferView' in a:
            used.add(a['bufferView'])
    imgv = {im['bufferView'] for im in j.get('images', []) if 'bufferView' in im}
    geo_bytes = sum(bvs[i]['byteLength'] for i in used if i not in imgv)
    mats = [m.get('name', '') for m in j.get('materials', [])]
    return dict(
        file=os.path.basename(path), bytes=len(data), tris=tris, verts=verts, prims=prims,
        images=len(res), img_bytes=img_bytes, tex_px=gpu_px, max_res=max(res) if res else 0,
        geo_bytes=geo_bytes, materials=mats,
    )

def runtime_loaded_names(repo):
    """Names the runtime actually asks `loadModel()` for (hero arrays + direct calls)."""
    props = open(os.path.join(repo, 'src/world/props.js'), encoding='utf-8').read()
    loaded = set()
    for arr in ('HERO', 'CC0', 'KENNEY'):
        m = re.search(r'const\s+' + arr + r'\s*=\s*\[(.*?)\];', props, re.S)
        if not m:
            continue
        names = re.findall(r"'([^']+)'", m.group(1))
        if arr == 'KENNEY':
            loaded.update('kenney/space/' + n for n in names)
        else:
            loaded.update(names)
    for root, _, files in os.walk(os.path.join(repo, 'src')):
        for fn in files:
            if not fn.endswith('.js'):
                continue
            txt = open(os.path.join(root, fn), encoding='utf-8', errors='ignore').read()
            for call in re.findall(r"loadModel\(([^)]*)\)", txt):
                for n in re.findall(r"'([^']+)'", call):
                    loaded.add(n)
    return loaded

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..')))
    ap.add_argument('--json', default=None)
    a = ap.parse_args()
    root = a.repo
    assets = os.path.join(root, 'public', 'assets')
    root_glbs = sorted(glob.glob(os.path.join(assets, '*.glb')))
    nested_glbs = sorted(glob.glob(os.path.join(assets, '*', '*.glb')) + glob.glob(os.path.join(assets, '*', '*', '*.glb')))
    loaded = runtime_loaded_names(root)
    # Root assets loaded by name (Kenney names live in kenney/space)
    loaded_root = {n for n in loaded if not n.startswith('kenney/')}
    rows = []
    for f in root_glbs:
        s = asset_stub(f)
        s['name'] = os.path.splitext(s['file'])[0]
        s['loaded'] = s['name'] in loaded_root
        rows.append(s)
    nested = []
    for f in nested_glbs:
        s = asset_stub(f)
        rel = os.path.relpath(f, assets).replace(os.sep, '/')[:-4]
        s['name'] = rel
        s['loaded'] = rel in loaded
        nested.append(s)

    def agg(rs):
        return dict(files=len(rs), bytes=sum(r['bytes'] for r in rs), tris=sum(r['tris'] for r in rs),
                    verts=sum(r['verts'] for r in rs), images=sum(r['images'] for r in rs),
                    img_bytes=sum(r['img_bytes'] for r in rs), tex_px=sum(r['tex_px'] for r in rs),
                    geo_bytes=sum(r['geo_bytes'] for r in rs),
                    materials=len({m for r in rs for m in r['materials']}))
    used_root = [r for r in rows if r['loaded']]
    unused_root = [r for r in rows if not r['loaded']]
    used_kenney = [r for r in nested if r['loaded']]
    print('# RED STARBASE art-library baseline (generated by glb_art_audit.py)')
    print(f'repo: {root}')
    print()
    print('| group | files | MB | tris | verts | images | raw RGBA MB | +mips MB | geo MB | material names |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
    for label, rs in (('root GLB — loaded', used_root), ('root GLB — never loaded', unused_root),
                      ('kenney GLB — loaded', used_kenney), ('kenney GLB — unused', [r for r in nested if not r['loaded']])):
        g = agg(rs)
        print(f"| {label} | {g['files']} | {g['bytes']/1e6:.2f} | {g['tris']:,} | {g['verts']:,} | {g['images']} | "
              f"{g['tex_px']*4/1e6:.1f} | {g['tex_px']*4*4/3/1e6:.1f} | {g['geo_bytes']/1e6:.1f} | {g['materials']} |")
    print()
    print('## Never-loaded root GLBs (candidates to prune / reuse)')
    for r in sorted(unused_root, key=lambda r: -r['bytes']):
        print(f"- {r['name']}: {r['bytes']/1024:.0f} KB, {r['tris']:,} tris, {r['verts']:,} verts, {r['images']} images")
    print()
    print('## Loaded root GLBs sorted by raw texture footprint')
    for r in sorted(used_root, key=lambda r: -r['tex_px'])[:15]:
        print(f"- {r['name']}: tex {r['tex_px']*4/1e6:.1f} MB raw / {r['images']} imgs / max {r['max_res']}px; "
              f"{r['bytes']/1024:.0f} KB glb; {r['tris']:,} tris")
    print()
    print('## Texture resolution histogram (loaded root GLBs)')
    hist = {}
    for r in used_root:
        pass
    # re-read widths
    allres = {}
    for r in used_root:
        data, j, boff = glb_json(os.path.join(assets, r['file']))
        for im in j.get('images', []):
            v = j['bufferViews'][im['bufferView']]
            b = data[boff + v.get('byteOffset', 0): boff + v.get('byteOffset', 0) + v['byteLength']]
            w, h, fmt = image_dims(b)
            allres[w] = allres.get(w, 0) + 1
    print('width -> count: ' + ', '.join(f'{k}:{v}' for k, v in sorted(allres.items())))
    print()
    print('## Top 15 loaded root GLBs by triangles')
    for r in sorted(used_root, key=lambda r: -r['tris'])[:15]:
        print(f"- {r['name']}: {r['tris']:,} tris / {r['verts']:,} verts / {r['bytes']/1024:.0f} KB / {len(r['materials'])} materials")
    if a.json:
        json.dump(dict(root=rows, kenney=nested, loaded=sorted(loaded)), open(a.json, 'w'), indent=1)
        print('\nJSON written:', a.json)

if __name__ == '__main__':
    import re  # noqa: E402  (used in runtime_loaded_names)
    main()
