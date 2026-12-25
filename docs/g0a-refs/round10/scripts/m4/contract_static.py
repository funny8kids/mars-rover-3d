#!/usr/bin/env python3
"""m4 (R10) static contract audit — mirrors m15 verify_round9's contract_static checks for
night_audio.js on comment-stripped code and adds the R10 v2 token set."""
import re, sys, json, pathlib

root = pathlib.Path(__file__).resolve().parent.parent
src = (root / 'out' / 'night_audio.js').read_text(encoding='utf-8')
code = re.sub(r'/\*[\s\S]*?\*/', '', src)
code = re.sub(r'^\s*//.*$', '', code, flags=re.M)
code = re.sub(r'//.*$', '', code, flags=re.M)

r9_markers = [r"\bupdate\b", r"\bthunder\b", r"\bshowCue\b", r"\bsetEnabled\b", r"\bsetVolume\b",
              r"\bdispose\b", r"\bcounts\b", r"\bgetFlash\b", r"\bisMuted\b", r"AudioContext",
              r"\b2200\b", r"\b0\.22\b", r"\bnightF\b", r"\bduskF\b", r"\bstormF\b", r"\bgust\b"]
r10_markers = [r"\bnear\b", r"\bfar\b", r"\broll\b", r"\bpan\b", r"createStereoPanner", r"\bstereo\b",
               r"RAIN_MID_BASE", r"RAIN_HIGH_BASE", r"\bsquall\b", r"CUE_PRE", r"CUE_A", r"CUE_B",
               r"CUE_C", r"\bpre\b", r"\bprogram\b", r"showCuePre", r"showCueKinds", r"\btune\b",
               r"thunderForm", r"SEED"]
forbidden = [r"new\s+Audio\s*\(", r"\.(?:ogg|mp3|wav|flac)\b"]
exports_ok = bool(re.search(r'export\s+function\s+createNightAudio', code)) and bool(re.search(r'export\s+default\s+createNightAudio', code))
imports = re.findall(r'^\s*import\s+[^\'"]+[\'"]([^\'"]+)[\'"]', code, flags=re.M)
math_random = len(re.findall(r'Math\.random|Date\.now|performance\.now', code))
miss9 = [p for p in r9_markers if not re.search(p, code)]
miss10 = [p for p in r10_markers if not re.search(p, code)]
bad_forbidden = [p for p in forbidden if re.search(p, code)]
numbers = {
    'master_0.22': bool(re.search(r"\b0\.22\b", code)),
    'band_2200': bool(re.search(r"\b2200\b", code)),
    'bed_0.10': bool(re.search(r"\b0\.1(?:0)?\b", code)),
}
out = {
    'ok': exports_ok and not miss9 and not miss10 and not bad_forbidden and math_random == 0
          and not imports and all(numbers.values()),
    'exports_named_default': exports_ok,
    'r9_markers': f'{len(r9_markers) - len(miss9)}/{len(r9_markers)}', 'r9_missing': miss9,
    'r10_markers': f'{len(r10_markers) - len(miss10)}/{len(r10_markers)}', 'r10_missing': miss10,
    'forbidden_hits': bad_forbidden,
    'imports': imports, 'no_random_hits': math_random, 'numbers': numbers,
    'code_bytes': len(code), 'source_bytes': len(src),
}
print(json.dumps(out))
sys.exit(0 if out['ok'] else 1)
