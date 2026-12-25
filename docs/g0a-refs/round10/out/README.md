# m13 `out/` — Round 10 deliverables

m13's work package is the real-machine capture tool + the R9-tree baseline (no JS module / GLB).
The runnable tool copies live here; previews and audits live at the member root.

| path | what |
|---|---|
| `out/shot10.mjs` | real-machine capture tool (run: `.scratch/node/bin/node .ultramath/smy30sq63/m13/out/shot10.mjs <prefix> ...`); byte-identical copy in `../scripts/shot10.mjs` |
| `out/stats10.py` | colourimetric stats (R9 ruler, unchanged definitions); copy in `../scripts/stats10.py` |
| `out/base10_audit.py` | assembles `../audits/base10_manifest.json` + `../audits/base10_stats.json` |
| `out/selftest.mjs` | `node .ultramath/smy30sq63/m13/out/selftest.mjs` → exit 0, prints JSON, writes `../audits/selftest.json` |

- `../previews/base10_<name>.{png,json,net.json}` — 14 baseline shots (1280×720 std, R9 tree HEAD faf9383)
- `../audits/base10_manifest.json`, `../audits/base10_stats.json` — manifest (with commands) + stats + R10-target verdicts
- `../SHOT-TOOL10.md` — usage / options / timings / pitfalls / m14 injection recipes
- `../REPORT.md` — method, measured numbers, integration notes, leftovers (`STATUS: READY`)
