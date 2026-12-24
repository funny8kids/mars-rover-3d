#!/usr/bin/env python3
"""push_manifest_scan.py — WP-06 repository hygiene / push-size scanner (read-only).

Committed copy of the scanner that produced docs/GDD/PUSH-MANIFEST.md (WP-06 / m6).
Run from the repository root:
    python3 docs/GDD/push_manifest_scan.py
    python3 docs/GDD/push_manifest_scan.py --json /tmp/scan.json

Reports, for the current working tree and the active .gitignore:
  * push set      = tracked files + untracked files NOT ignored  (what `git add -A` would stage)
  * change set    = untracked non-ignored files + modified/deleted tracked files (this round)
  * ignored set   = every on-disk file outside the push set, grouped by reason
  * largest files, >100 MB check, >50 MB warnings
  * heuristic secret scan over all text files in the push set
No git write operations are performed.
"""
import argparse, json, os, re, subprocess, sys, time
from collections import defaultdict
from pathlib import Path

ROOT = Path.cwd()

def git_bytes(*args):
    p = subprocess.run(['git', *args], capture_output=True)
    if p.returncode != 0:
        raise RuntimeError('git %s failed: %s' % (' '.join(args), p.stderr.decode('utf-8', 'replace')))
    return p.stdout

def git_text(*args):
    return git_bytes(*args).decode('utf-8', 'replace').strip()

TEXT_EXT = {'.md', '.txt', '.json', '.py', '.js', '.mjs', '.cjs', '.ts', '.sh', '.css',
            '.html', '.htm', '.yml', '.yaml', '.toml', '.ini', '.cfg', '.csv', '.tsv',
            '.svg', '.xml', '.gltf', '.java', '.c', '.h', '.cpp', '.rs', '.go', '.bat', '.ps1'}
BINARY_EXT = {'.glb', '.bin', '.png', '.jpg', '.jpeg', '.webp', '.gif', '.bmp',
              '.woff', '.woff2', '.ttf', '.otf', '.eot', '.ico', '.zip', '.gz', '.tar', '.7z',
              '.pdf', '.mp3', '.ogg', '.wav', '.mp4', '.webm', '.wasm', '.exe', '.dll', '.so',
              '.dylib', '.pyc', '.o', '.a', '.blend', '.hdr', '.exr', '.ktx2', '.basis'}

SECRET_PATTERNS = [
    ('aws_access_key_id', re.compile(r'\bAKIA[0-9A-Z]{16}\b')),
    ('aws_secret_access_key', re.compile(r'(?i)aws[^\n]{0,24}secret[^\n]{0,24}[:=]\s*["\']?[A-Za-z0-9/+=]{40}\b')),
    ('github_token', re.compile(r'\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b')),
    ('github_fine_grained_pat', re.compile(r'\bgithub_pat_[A-Za-z0-9_]{20,}\b')),
    ('openai_sk', re.compile(r'\bsk-[A-Za-z0-9]{20,}\b')),
    ('stripe', re.compile(r'\b(?:sk|pk|rk)_(?:live|test)_[A-Za-z0-9]{16,}\b')),
    ('slack_token', re.compile(r'\bxox[baprs]-[A-Za-z0-9-]{10,}')),
    ('google_api_key', re.compile(r'\bAIza[0-9A-Za-z_\-]{35}\b')),
    ('private_key_block', re.compile(r'-----BEGIN (?:RSA |DSA |EC |OPENSSH |PGP )?PRIVATE KEY-----')),
    ('jwt', re.compile(r'\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b')),
    ('bearer_token', re.compile(r'\bBearer\s+[A-Za-z0-9._\-]{20,}')),
    ('url_with_credentials', re.compile(r'https?://[A-Za-z0-9._%+-]+:[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+')),
    ('generic_secret_assignment', re.compile(
        r'(?i)\b(api[_-]?key|secret[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret|password|passwd)\b'
        r'\s*[:=]\s*["\']([^"\'\s]{8,})["\']')),
]
SENSITIVE_NAMES = re.compile(r'(?i)(^|/)(\.env(\..*)?|\.npmrc|\.pypirc|\.netrc|\.git-credentials|id_rsa[^/]*|id_dsa[^/]*|id_ed25519[^/]*|credentials(\..*)?|.*\.(pem|key|p12|pfx|kdbx))$')


def classify_secret_file(rel):
    low = rel.lower()
    ext = os.path.splitext(low)[1]
    if ext in BINARY_EXT:
        return False
    if ext in TEXT_EXT:
        return True
    try:
        with open(rel, 'rb') as f:
            head = f.read(8192)
        return b'\x00' not in head
    except OSError:
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', default=None)
    a = ap.parse_args()

    head = git_text('rev-parse', 'HEAD')
    branch = git_text('rev-parse', '--abbrev-ref', 'HEAD')
    now = time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())

    raw = git_bytes('ls-files', '-z', '--cached', '--others', '--exclude-standard')
    cand = [p for p in raw.decode('utf-8', 'surrogateescape').split('\0') if p]
    push_existing = sorted({p for p in cand if os.path.lexists(p)})
    tracked = set(p for p in git_bytes('ls-files', '-z').decode('utf-8', 'surrogateescape').split('\0') if p)

    st_raw = git_bytes('status', '--porcelain=v1', '-z', '-uall')
    fields = st_raw.decode('utf-8', 'surrogateescape').split('\0')
    modified, deleted, untracked = [], [], []
    i = 0
    while i < len(fields):
        f = fields[i]
        if not f:
            i += 1
            continue
        code, path = f[:2], f[3:]
        if code[0] in 'RC':
            i += 1
        if code == '??':
            untracked.append(path)
        elif 'D' in code:
            deleted.append(path)
        elif code.strip():
            modified.append(path)
        i += 1
    untracked_existing = sorted(p for p in untracked if os.path.lexists(p))

    def size_of(p):
        try:
            st = os.lstat(p)
            if os.path.islink(p):
                return 0
            return st.st_size
        except OSError:
            return 0

    is_link = lambda p: os.path.islink(p)

    groups = defaultdict(lambda: {'files': 0, 'bytes': 0})
    total_files = total_bytes = links = 0
    all_rows = []
    for p in push_existing:
        if is_link(p):
            links += 1
            continue
        s = size_of(p)
        total_files += 1
        total_bytes += s
        all_rows.append((s, p))
        parts = p.split('/')
        if parts[0] == 'docs' and len(parts) >= 3:
            key = 'docs/' + parts[1] + '/'
        elif parts[0] == 'docs':
            key = 'docs/ (root files)'
        elif len(parts) > 1:
            key = parts[0] + '/'
        else:
            key = '(root files)'
        groups[key]['files'] += 1
        groups[key]['bytes'] += s

    cgroups = defaultdict(lambda: {'files': 0, 'bytes': 0})
    for p in untracked_existing:
        if is_link(p):
            continue
        parts = p.split('/')
        if parts[0] == 'docs' and len(parts) >= 3:
            key = 'docs/' + parts[1] + '/'
        elif parts[0] == 'docs':
            key = 'docs/ (root files)'
        elif len(parts) > 1:
            key = parts[0] + '/'
        else:
            key = '(root files)'
        cgroups[key]['files'] += 1
        cgroups[key]['bytes'] += size_of(p)
    mod_rows = []
    for p in sorted(set(modified) | set(deleted)):
        ex = os.path.lexists(p)
        mod_rows.append({'path': p, 'status': 'M' if p in modified else 'D',
                         'bytes': size_of(p) if ex else 0, 'exists': ex})

    largest = sorted(all_rows, reverse=True)[:20]
    over100 = [r for r in all_rows if r[0] > 100 * 1024 * 1024]
    over50 = [r for r in all_rows if r[0] > 50 * 1024 * 1024]

    push_set = set(push_existing)
    on_disk = []
    for dp, dns, fns in os.walk('.'):
        dns[:] = sorted(d for d in dns if d != '.git')
        for f in sorted(fns):
            rel = os.path.relpath(os.path.join(dp, f), '.')
            on_disk.append(rel)
    ignored = [p for p in on_disk if p not in push_set]
    igroups = defaultdict(lambda: {'files': 0, 'bytes': 0})
    for p in ignored:
        s = 0 if os.path.islink(p) else size_of(p)
        parts = p.split('/')
        if parts[0] == '.scratch':
            key = '.scratch/'
        elif parts[0] == '.ultramath':
            key = '.ultramath/'
        elif parts[0] == 'docs' and len(parts) > 4 and parts[1] == 'g0a-refs' and parts[3] in ('out', 'previews'):
            key = f'docs/g0a-refs/*/{parts[3]}/'
        elif '__pycache__' in parts:
            key = '__pycache__/'
        elif p.endswith('.log'):
            key = '*.log (pre-existing rule)'
        else:
            key = '/'.join(parts[:2]) + '/' if len(parts) > 1 else '(root ignored)'
        igroups[key]['files'] += 1
        igroups[key]['bytes'] += s
    ign_total_files = len(ignored)
    ign_total_bytes = sum(g['bytes'] for g in igroups.values())

    ci = subprocess.run(['git', 'check-ignore', '--stdin', '-z'],
                        input=b'\0'.join(p.encode('utf-8', 'surrogateescape') for p in ignored),
                        capture_output=True)
    ci_set = set(x for x in ci.stdout.decode('utf-8', 'surrogateescape').split('\0') if x)
    unexplained = [p for p in ignored if p not in ci_set]

    hits = []
    scanned_files = scanned_bytes = 0
    name_hits = []
    for p in push_existing:
        if SENSITIVE_NAMES.search(p):
            name_hits.append(p)
        if is_link(p) or not classify_secret_file(p):
            continue
        try:
            data = open(p, 'rb').read()
        except OSError:
            continue
        scanned_files += 1
        scanned_bytes += len(data)
        text = data.decode('utf-8', 'ignore')
        if len(text) > 4_000_000:
            text = text[:4_000_000]
        for name, rx in SECRET_PATTERNS:
            for m in rx.finditer(text):
                line = text.count('\n', 0, m.start()) + 1
                frag = m.group(0).replace('\n', ' ')
                if len(frag) > 120:
                    frag = frag[:60] + '…' + frag[-20:]
                hits.append({'pattern': name, 'path': p, 'line': line, 'match': frag})

    out = {
        'generated_utc': now,
        'head': head, 'branch': branch,
        'push_set': {'files': total_files, 'bytes': total_bytes, 'symlinks': links,
                     'tracked_files': len(tracked), 'untracked_not_ignored': len(untracked_existing)},
        'groups': {k: v for k, v in sorted(groups.items(), key=lambda kv: -kv[1]['bytes'])},
        'change_set': {'untracked_groups': dict(sorted(cgroups.items(), key=lambda kv: -kv[1]['bytes'])),
                       'modified_or_deleted_tracked': mod_rows},
        'largest': [{'bytes': s, 'path': p} for s, p in largest],
        'over_100mb': [{'bytes': s, 'path': p} for s, p in over100],
        'over_50mb': [{'bytes': s, 'path': p} for s, p in over50],
        'ignored': {'files': ign_total_files, 'bytes': ign_total_bytes,
                    'groups': dict(sorted(igroups.items(), key=lambda kv: -kv[1]['bytes'])),
                    'unexplained_not_in_check_ignore': unexplained[:20]},
        'secret_scan': {'files_scanned': scanned_files, 'bytes_scanned': scanned_bytes,
                        'regex_hits': hits, 'sensitive_name_hits': name_hits},
    }
    if a.json:
        Path(a.json).write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
        print('wrote', a.json)

    print(f"snapshot {now}  HEAD {head[:12]} ({branch})")
    print(f"PUSH SET: {total_files} files, {total_bytes:,} bytes ({total_bytes/2**20:.2f} MiB), {links} symlinks "
          f"(tracked={len(tracked)}, untracked-not-ignored={len(untracked_existing)})")
    print("\n-- push-set groups --")
    for k, v in sorted(groups.items(), key=lambda kv: -kv[1]['bytes']):
        print(f"  {k:28s} {v['files']:5d} files {v['bytes']:>14,} B  {v['bytes']/2**20:8.2f} MiB")
    print("\n-- change set (untracked dirs) --")
    for k, v in sorted(cgroups.items(), key=lambda kv: -kv[1]['bytes']):
        print(f"  {k:28s} {v['files']:5d} files {v['bytes']:>14,} B  {v['bytes']/2**20:8.2f} MiB")
    print(f"  modified/deleted tracked: {len(mod_rows)}")
    for r in mod_rows:
        print(f"    {r['status']} {r['path']}  {r['bytes']:,} B")
    print("\n-- largest 12 in push set --")
    for s, p in largest[:12]:
        print(f"  {s:>12,}  {p}")
    print(f"\n>100MB files: {len(over100)}   >50MB files: {len(over50)}")
    print("\n-- ignored inventory --")
    print(f"  TOTAL {ign_total_files} files, {ign_total_bytes:,} B ({ign_total_bytes/2**20:.2f} MiB); "
          f"unexplained={len(unexplained)}")
    for k, v in sorted(igroups.items(), key=lambda kv: -kv[1]['bytes']):
        print(f"  {k:36s} {v['files']:6d} files {v['bytes']:>16,} B  {v['bytes']/2**20:9.2f} MiB")
    print("\n-- secret scan --")
    print(f"  text files scanned: {scanned_files} ({scanned_bytes:,} B); regex hits: {len(hits)}; "
          f"sensitive filenames: {len(name_hits)}")
    for h in hits[:60]:
        print(f"  [{h['pattern']}] {h['path']}:{h['line']}  {h['match']}")
    for n in name_hits:
        print('  [filename]', n)

if __name__ == '__main__':
    main()
