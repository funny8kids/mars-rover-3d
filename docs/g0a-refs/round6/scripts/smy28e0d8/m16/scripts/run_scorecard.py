#!/usr/bin/env python3
"""Scan all members' out/*.glb candidates, run the independent quality gate
(tools/qa/glb_quality_gate.py logic), texture diff audit and evidence check,
cache per-candidate JSON in audits/gate/, and (re)write
.ultramath/smy28e0d8/QA-SCORECARD.md.

Usage: python3 .ultramath/smy28e0d8/m16/scripts/run_scorecard.py [--no-three] [--members m3,m4]
"""
import argparse
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SWARM = os.path.abspath(os.path.join(ROOT, '..'))
REPO = os.path.abspath(os.path.join(SWARM, '..', '..'))
OUTDIR = os.path.join(ROOT, 'audits', 'gate')
TEXTDIR = os.path.join(ROOT, 'audits', 'text')
os.makedirs(OUTDIR, exist_ok=True)
os.makedirs(TEXTDIR, exist_ok=True)

spec = importlib.util.spec_from_file_location('gate', os.path.join(REPO, 'tools', 'qa', 'glb_quality_gate.py'))
gate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gate)
sys.path.insert(0, HERE)
import text_diff  # noqa: E402
import check_evidence  # noqa: E402

MEMBERS = ['m1', 'm2', 'm3', 'm4', 'm5', 'm6', 'm7', 'm8', 'm9', 'm10', 'm11', 'm12', 'm13', 'm14', 'm15', 'm16']
CACHE = os.path.join(ROOT, 'audits', 'cache')
os.makedirs(CACHE, exist_ok=True)


def audit_cached(path):
    import hashlib
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()
    cp = os.path.join(CACHE, h[:32] + '.json')
    if os.path.isfile(cp):
        try:
            r = json.load(open(cp))
            if r.get('sha256') == h:
                return r
        except Exception:
            pass
    r = gate.audit_glb(path, do_coplanar=True)
    json.dump(r, open(cp, 'w'))
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--no-three', action='store_true')
    ap.add_argument('--members', default=None)
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--no-text', action='store_true')
    a = ap.parse_args()
    members = a.members.split(',') if a.members else MEMBERS
    candidates = []
    for m in members:
        for p in sorted(glob.glob(os.path.join(SWARM, m, 'out', '*.glb'))):
            candidates.append((m, p))
    if not candidates:
        print('NO_CANDIDATES: no <member>/out/*.glb found')
    # Keep the scorecard complete when --members filters a subset: reuse cached gate JSON rows
    # for every other member's current out/*.glb (re-read from disk only if candidate missing from rows).
    existing = {}
    if a.members:
        for p in glob.glob(os.path.join(OUTDIR, '*__*.json')):
            try:
                rr = json.load(open(p))
                existing[(rr.get('member'), rr['asset'])] = rr
            except Exception:
                pass
    base_cache = {}
    rows = []
    # batch three.js GLTFLoader check: one node process for all candidates (much faster than 1/file)
    three_batch = {}
    if not a.no_three and candidates:
        node_bin = os.environ.get('RSB_NODE_BIN') or os.path.join(REPO, '.scratch', 'node', 'bin', 'node')
        checker = os.path.join(HERE, 'three_load_check.mjs')
        try:
            pr = subprocess.run([node_bin, checker] + [os.path.abspath(c) for _, c in candidates],
                                capture_output=True, text=True, cwd=REPO, timeout=900)
            js = json.loads(pr.stdout[pr.stdout.find('{'):])
            for k, v in js.get('files', {}).items():
                rr = dict(v)
                rr['three'] = js.get('three', '?')
                rr['rc'] = 0 if v.get('ok') else 1
                rr['ok'] = bool(v.get('ok'))
                three_batch[os.path.abspath(k)] = rr
        except Exception as e:
            print('WARN three batch failed:', e)
    waivers_all = {}
    wf = os.path.join(ROOT, 'audits', 'waivers.json')
    if os.path.isfile(wf):
        try:
            waivers_all = json.load(open(wf))
        except Exception as e:
            print('WARN bad waivers.json:', e)
    for m, cand in candidates:
        asset = os.path.splitext(os.path.basename(cand))[0]
        base = os.path.join(REPO, 'public', 'assets', asset + '.glb')
        if not os.path.isfile(base):
            # m14: GDD-assets source library prefabs (baseline is the docs/GDD-assets source GLB)
            hits = sorted(glob.glob(os.path.join(REPO, 'docs', 'GDD-assets', '**', asset + '.glb'), recursive=True))
            if hits:
                base = hits[0]
        ev = check_evidence.evidence_for(m, asset)
        if not os.path.isfile(base):
            rec = dict(asset=asset, member=m, candidate=cand, baseline=base, status='RETURN',
                       failed=['no_baseline'], checks=[dict(id='no_baseline', ok=False, required=True,
                                                           detail='no public/assets/%s.glb baseline' % asset)],
                       summary={}, evidence=ev, text_audit=None)
            rows.append(rec)
            continue
        if base not in base_cache:
            base_cache[base] = audit_cached(base)
        # race guard: member scripts may overwrite out/*.glb while the scorecard runs
        for attempt in range(3):
            cand_audit = audit_cached(cand)
            rec = gate.run_gate(cand, base, repo=REPO, use_three=not a.no_three, verbose=False,
                                base_audit=base_cache[base], cand_audit=cand_audit,
                                waivers=waivers_all.get(asset, {}),
                                precomputed_three=three_batch.get(os.path.abspath(cand)) if attempt == 0 else None)
            try:
                import hashlib
                sha_now = hashlib.sha256(open(cand, 'rb').read()).hexdigest()
            except Exception:
                sha_now = cand_audit.get('sha256')
            if sha_now == cand_audit.get('sha256'):
                break
            # candidate changed mid-run: recompute fresh (loop)
            if not a.quiet:
                print('  (retry %s: candidate changed during gate run)' % asset)
        rec['member'] = m
        rec['evidence'] = ev
        # unchanged / near-no-op detection (gate PASS only guarantees non-regression)
        try:
            ca = rec['candidate_audit']; ba = rec['baseline_audit']
            rec['same_sha'] = (ca['sha256'] == ba['sha256'])
            ch = [k for k in ('boundary_edges', 'nonmanifold_edges', 'degenerate_tris', 'duplicate_faces',
                              'coplanar_overlap_pairs', 'floating_components', 'flipped_normals',
                              'consistency_pct') if ca['metrics'].get(k) != ba['metrics'].get(k)]
            rec['metrics_changed'] = ch
            rec['tris_changed'] = ca['tris'] != ba['tris']
            rec['noop'] = bool(rec['same_sha'] or (not rec['tris_changed'] and not ch))
        except Exception:
            rec['same_sha'] = False; rec['metrics_changed'] = []; rec['tris_changed'] = True; rec['noop'] = False
        ta = None
        if not a.no_text:
            try:
                ta = text_diff.audit(cand, base)
                json.dump(ta, open(os.path.join(TEXTDIR, '%s__%s.json' % (m, asset)), 'w'), indent=1)
            except Exception as e:
                ta = dict(verdict='ERROR', error=str(e))
        rec['text_audit'] = ta
        rows.append(rec)
        jp = os.path.join(OUTDIR, '%s__%s.json' % (m, asset))
        json.dump(rec, open(jp, 'w'), indent=1)
        if not a.quiet:
            print('%-4s %-20s %-6s %-12s %s' % (m, asset, rec['status'], (ta or {}).get('verdict', '-'),
                                                ','.join(rec.get('failed', []))))
    if a.members:
        have = {(r.get('member'), r['asset']) for r in rows}
        for m in MEMBERS:
            if m in members:
                continue
            for p in sorted(glob.glob(os.path.join(SWARM, m, 'out', '*.glb'))):
                asset = os.path.splitext(os.path.basename(p))[0]
                if (m, asset) in have:
                    continue
                rr = existing.get((m, asset))
                if rr is not None:
                    rows.append(rr)
    rows.sort(key=lambda r: (r.get('member', ''), r['asset']))
    # ---- scorecard markdown ----
    ts = time.strftime('%Y-%m-%d %H:%M:%S')
    npass = sum(1 for r in rows if r['status'] == 'PASS')
    nret = sum(1 for r in rows if r['status'] == 'RETURN')
    lines = []
    lines.append('# QA-SCORECARD · 独立质量闸复验（WP-Q3 / m16）\n')
    lines.append('> 工具：`tools/qa/glb_quality_gate.py <candidate.glb> <baseline.glb>`（纯 Python numpy/scipy 独立解码，不依赖修复成员的脚本）')
    lines.append('> 口径：glTF 世界空间 0.1 mm 焊接；up = glTF Y = Blender Z；退化三角面须为 0；其余几何指标不劣化；')
    lines.append('> 节点/层级/局部变换/材质名/bbox/原点 parity；m14 `art_budget_check.py` PASS；three r169 GLTFLoader (Node) 载入。')
    lines.append('> 最近刷新：%s；候选 %d 件；**PASS %d / RETURN %d**。\n' % (ts, len(rows), npass, nret))
    lines.append('复跑：`python3 .ultramath/smy28e0d8/m16/scripts/run_scorecard.py`；单件：`python3 tools/qa/glb_quality_gate.py <cand.glb> public/assets/<name>.glb`。\n')
    if not rows:
        lines.append('_尚无修复成员输出 `out/*.glb`；本表待更新。_\n')
    else:
        lines.append('## 总表\n')
        lines.append('| member | asset | status | tris b→a | bboxΔ m | deg | bnd | nm | dup | cop | float | budget | 3load | text | 证据 | failed checks |')
        lines.append('|---|---|---|---:|---:|---|---|---|---|---|---|---|---|---|---|---|')
        for r in rows:
            s = r.get('summary') or {}
            mt = s.get('metrics', {}) if s else {}
            def pair(k):
                v = mt.get(k) or [None, None]
                return '%s→%s' % (v[0], v[1]) if v[0] != v[1] else str(v[1])
            tr = s.get('tris', ['?', '?']) if s else ['?', '?']
            bb = next((c['detail'] for c in r['checks'] if c['id'] == 'parity_bbox'), '')
            mm = re.search(r'delta ([0-9.]+) m', bb)
            bd = mm.group(1) if mm else '-'
            bcheck = next((c for c in r['checks'] if c['id'] == 'budget_m14'), None)
            bud = ('PASS' if bcheck['ok'] else 'FAIL') if bcheck else '-'
            tcheck = next((c for c in r['checks'] if c['id'] == 'three_load'), None)
            thr = '-' if not tcheck else ('PASS' if tcheck['ok'] else ('skip' if 'SKIPPED' in tcheck['detail'] else 'FAIL'))
            ta = r.get('text_audit') or {}
            tv = ta.get('verdict', '-')
            ev = r.get('evidence') or {}
            fails = ', '.join(r.get('failed', [])) or ('(waived)' if r.get('waived_failed') else '')
            st = r['status'] + (' (未改=基线)' if r.get('same_sha') else (' (近乎未改)' if r.get('noop') else ''))
            lines.append('| %s | %s | **%s** | %s→%s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
                r.get('member', '?'), r['asset'], st, tr[0], tr[1] if len(tr) > 1 else '?', bd,
                pair('degenerate_tris'), pair('boundary_edges'), pair('nonmanifold_edges'),
                pair('duplicate_faces'), pair('coplanar_overlap_pairs'), pair('floating_components'),
                bud, thr, tv, ev.get('score', '-'), fails))
        lines.append('')
        rets = [r for r in rows if r['status'] == 'RETURN']
        if rets:
            lines.append('## 退回明细（RETURN）\n')
            for r in rets:
                lines.append('### %s · `%s` — RETURN\n' % (r['asset'], os.path.relpath(r['candidate'], SWARM)))
                for c in r['checks']:
                    if not c['ok']:
                        lines.append('- **%s**%s: %s' % (c['id'], ' (required)' if c['required'] else ' (warn)',
                                                         c['detail']))
                if r.get('waived_failed'):
                    lines.append('- waived: ' + ', '.join('%s [%s]' % (w['id'], w['waiver']) for w in r['waived_failed']))
                lines.append('')
        noops = [r for r in rows if r.get('noop')]
        if noops:
            lines.append('## 未改动 / 近乎未改动的 PASS 候选（闸 PASS 仅代表不劣化，请成员补实际修复或无纰漏证据）\n')
            for r in noops:
                lines.append('- `%s`（%s）：%s，changed metrics=%s' % (
                    r['asset'], r.get('member', '?'),
                    'sha256 与基线逐字节相同' if r.get('same_sha') else 'tris/指标与基线相同或几乎相同',
                    ','.join(r.get('metrics_changed', [])) or 'none'))
            lines.append('')
        passes = [r for r in rows if r['status'] == 'PASS']
        if passes:
            lines.append('## 通过（PASS）\n')
            for r in passes:
                wnote = ''
                if r.get('waived_failed'):
                    wnote = '（waived: ' + ', '.join(w['id'] for w in r['waived_failed']) + '）'
                lines.append('- `%s`（%s）%s' % (r['asset'], r.get('member', '?'), wnote))
            lines.append('')
        # texture changes
        tchanges = [r for r in rows if (r.get('text_audit') or {}).get('changed') or
                    (r.get('text_audit') or {}).get('added') or (r.get('text_audit') or {}).get('removed')]
        if tchanges:
            lines.append('## 贴图/文字变更审计（text_diff.py）\n')
            lines.append('| asset | verdict | changed images | cmap | notes |')
            lines.append('|---|---|---|---|---|')
            for r in tchanges:
                ta = r['text_audit']
                ch = ', '.join('%s(%s→%s, iou=%s)' % (
                    x['name'], 'x'.join(map(str, x['dims_before'])), 'x'.join(map(str, x['dims_after'])),
                    x.get('ink_iou', '-')) for x in ta.get('changed', []))
                if ta.get('added'):
                    ch += ' added: ' + ','.join(ta['added'])
                if ta.get('removed'):
                    ch += ' removed: ' + ','.join(ta['removed'])
                cmap = ta.get('cmap') or {}
                cm = ('missing=%d notdef=%d' % (len(cmap.get('missing', [])), len(cmap.get('notdef_collisions', [])))) if cmap else '-'
                notes = '; '.join('%s:%s' % (x['name'], ','.join(x.get('problems', []))) for x in ta.get('changed', []) if x.get('problems'))
                lines.append('| %s | %s | %s | %s | %s |' % (r['asset'], ta.get('verdict'), ch or '-', cm, notes or '-'))
            lines.append('')
        # evidence gaps
        gaps = []
        for r in rows:
            ev = r.get('evidence') or {}
            probs = []
            if not ev.get('scripts'):
                probs.append('无脚本')
            elif not ev.get('blender_scripts'):
                probs.append('脚本未见 bpy/blender')
            if len(ev.get('previews', [])) < 2:
                probs.append('预览<%d' % 2)
            if not ev.get('report_mentions'):
                probs.append('REPORT 未提该资产')
            if probs:
                gaps.append((r['asset'], r.get('member', '?'), probs))
        if gaps:
            lines.append('## 证据齐套性缺口（不参与 GLB 合格判定，仅提示）\n')
            for asset, mem, probs in gaps:
                lines.append('- `%s`（%s）：%s' % (asset, mem, '；'.join(probs)))
            lines.append('')
    lines.append('## 口径与阈值（与 `tools/qa/glb_quality_gate.py --help` 一致）\n')
    lines.append('- `glb_valid`：GLB 头/块/长度、bufferView/accessor 越界、索引越界、NaN、POSITION min/max 与实际一致、节点/材质/贴图引用合法。')
    lines.append('- `budget_m14`：直接运行 `python3 docs/GDD-refs/m14/art_budget_check.py --repo . <candidate>`，rc=0 才 PASS。')
    lines.append('- parity：节点路径多重集、局部矩阵（容差 1e-4）、节点→mesh→材质指派、材质名多重集、世界 bbox（容差 1e-3 m）、bbox 中心/原点（1e-3 m）、镜像节点数。')
    lines.append('- 几何：退化三角面（面积≤1e-12 m²）必须 **0**；边界边（0.1 mm 焊接，1 面邻接）基线为 0 时必须 0，否则 ≤ 基线×1.02+16；非流形边/重合面/共面重叠对/悬空连通分量/翻转法线/零法线/缺法线/UV 均不得劣化；绕向一致率回退 ≤0.5 个百分点。')
    lines.append('- 悬空（hovering）：焊接拓扑连通分量，与所有其他分量 3D bbox（按 gap_tol 膨胀）均不相交，但其 x/z 平面投影 bbox 与另一分量重叠 => 悬在别的部件正上方/正下方而不接触，计悬空；`unattached`（所有 3D 不相交分量，含地面分散件）仅作 WARN 对照。gap_tol=max(0.01, 0.0005×diag)。')
    lines.append('- 共面重叠对：非邻接（共享顶点 < 2）的共面三角形，2D 交叠面积 > 1e-7 m² 计 1 对；**gate 判定只看同向（法线点积≥0.5）且≥1 cm² 的对数与面积**（真 z-fight 代理）；反向（背靠背）接触面重叠仅作 WARN（`geo_coplanar_contact_opp`，通常为隐蔽接触面）。')
    lines.append('- `three_load`：`.scratch/node/bin/node .ultramath/smy28e0d8/m16/scripts/three_load_check.mjs <candidate>`，GLTFLoader 解析 + 三角形数/bbox 与独立解码交叉核对。')
    lines.append('- `text_diff.py`：逐图对比 candidate/baseline 内嵌贴图；文字贴图（hazard_face_col / cryo_placard_col）要求墨迹 IoU≥0.80、宽高比≤2%变化、墨迹不触边、墨迹面积比 0.70–1.40、DejaVuSans-Bold cmap 缺字=0 且 .notdef 碰撞=0，否则 REVIEW。')
    lines.append('- 未覆盖（需目检/其它工具）：通用自相交/穿模（非共面）、UV 接缝错位、贴图文字可读性（OCR 级）、法线平滑观感、倒角美观度。这些由 m2 目检与修复成员 before/after 预览补足。\n')
    out = os.path.join(SWARM, 'QA-SCORECARD.md')
    tmp = out + '.tmp'
    open(tmp, 'w').write('\n'.join(lines) + '\n')
    os.replace(tmp, out)
    print('SCORECARD_WRITTEN', out, 'candidates=%d pass=%d return=%d' % (len(rows), npass, nret))
    return 0


if __name__ == '__main__':
    sys.exit(main())
