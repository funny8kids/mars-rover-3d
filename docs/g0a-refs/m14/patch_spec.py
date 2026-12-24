#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""B3 · S-02 P-STORM patch specification for src/world/storm.js (1.4.0 candidate fe0115e).

The repository file is NEVER modified.  This module holds the exact text replacements used by:
  * js_parity.py        — loads the real src/world/storm.js into QuickJS, applies this patch in
                          memory and runs A/B traces against the original;
  * storm_patch.diff    — generated unified diff (proposed change, for review);
  * storm_patch.methods.js — the changed/new methods with line anchors.

Design invariants (all tested in js_parity.py / test_storm_ref.py):
  I1  arm(lead, heading=null): Number.isFinite(heading) pins the bearing; null/undefined/NaN is
      the 1.4 dice roll.  With heading = null every existing frame is bit-for-bit unchanged.
  I2  A beat queued behind a crossing slab keeps its heading through the aftermath re-arm.
  I3  holdSky()/freeSky()/force() clear pendingHeading so no stale bearing leaks.
  I4  The calm veer is frozen only while a finite pendingHeading is waiting for watch launch.
  I5  impactIn(x,z) is a pure read; exact to <= 0.08 s over the full 90 s warning (real veer
      included) and exact to <= 1/60 s on a frozen axis.
"""
from __future__ import annotations

import difflib
import pathlib
from typing import List, Tuple

HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]  # .ultramath/smy1jjz8j/m14 → repo
STORM_JS = REPO / 'src' / 'world' / 'storm.js'

# ── exact replacement pairs: (old, new) — each old must occur exactly once ──────────────────
REPLACEMENTS: List[Tuple[str, str]] = [
    # 1 · arm(lead = 100, heading = null)
    (
        "  arm(lead = 100) {\n"
        "    this.enabled = true; this.pinned = false; this.scheduled = true;\n",
        "  arm(lead = 100, heading = null) {\n"
        "    this.enabled = true; this.pinned = false; this.scheduled = true;\n"
        "    // P-STORM: a finite heading pins the wind axis for slice/QA; null keeps the 1.4 dice.\n"
        "    this.pendingHeading = Number.isFinite(heading) ? heading : null;\n"
        "    if (Number.isFinite(this.pendingHeading) && this.phase === 'calm') {\n"
        "      this.heading = this.targetHeading = this.h0 = this.pendingHeading; this.veer = 0;\n"
        "      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);\n"
        "    }\n",
    ),
    # 2 · holdSky() clears a pending heading
    (
        "  holdSky() {\n"
        "    this.enabled = true; this.pinned = false; this.scheduled = true; this.pendingLead = 0;\n",
        "  holdSky() {\n"
        "    this.enabled = true; this.pinned = false; this.scheduled = true; this.pendingLead = 0;\n"
        "    this.pendingHeading = null;\n",
    ),
    # 3 · freeSky() clears a pending heading
    (
        "  freeSky() {\n"
        "    this.scheduled = false; this.pendingLead = 0;\n",
        "  freeSky() {\n"
        "    this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null;\n",
    ),
    # 4 · force() clears a pending heading before it can leak into _startEvent()
    (
        "  force(phase) {\n"
        "    this.phase = phase; this.t = 0;\n",
        "  force(phase) {\n"
        "    this.pendingHeading = null;\n"
        "    this.phase = phase; this.t = 0;\n",
    ),
    # 5 · _startEvent() consumes pendingHeading exactly where Math.random() was drawn
    (
        "  _startEvent() {\n"
        "    this.targetHeading = this.heading = Math.random() * Math.PI * 2;\n",
        "  _startEvent() {\n"
        "    const fixed = this.pendingHeading; this.pendingHeading = null;\n"
        "    this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;\n",
    ),
    # 6 · a queued beat re-arms with the heading it was queued with
    (
        "          if (this.pendingLead) { const lead = this.pendingLead; this.pendingLead = 0; this.arm(lead); }\n",
        "          if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; "
        "this.pendingLead = 0; this.arm(lead, hd); }\n",
    ),
    # 7 · calm veer freeze while a finite heading is pending (heading = null → original block)
    (
        "    this.veer += dt;\n"
        "    this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;\n"
        "    this.heading = damp(this.heading, this.targetHeading, 0.4, dt);\n"
        "    this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);\n",
        "    if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {\n"
        "      this.veer += dt;\n"
        "      this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;\n"
        "      this.heading = damp(this.heading, this.targetHeading, 0.4, dt);\n"
        "      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);\n"
        "    }\n",
    ),
    # 8 · impactIn() + veer helpers (inserted before `get state()`)
    (
        "  get state() {\n",
        "  // ── P-STORM: veer-aware impactIn(x, z) ────────────────────────────────────────────\n"
        "  // Exact damped heading of the deterministic veer law at clock v (storm.js:305-308):\n"
        "  //   h' = 0.4 (h0 + 0.35 sin(0.045 v) + 0.2 sin(0.013 v) − h), h(0) = h0.\n"
        "  _headingAt(v) {\n"
        "    const k = 0.4; let h = this.h0;\n"
        "    for (const [A, w] of [[0.35, 0.045], [0.2, 0.013]]) {\n"
        "      const den = k * k + w * w;\n"
        "      h += A * (k * k * Math.sin(w * v) - k * w * Math.cos(w * v) + k * w * Math.exp(-k * v)) / den;\n"
        "    }\n"
        "    return h;\n"
        "  }\n"
        "  _alongAt(x, z, v) { const h = this._headingAt(v); return x * Math.cos(h) + z * Math.sin(h); }\n"
        "  // Seconds from now until the leading face first reaches (x,z). Pure read.\n"
        "  // -1 = nothing scheduled (calm unscheduled / holdSky); 0 = already reached or no future hit.\n"
        "  impactIn(x, z) {\n"
        "    if (this.phase === 'calm') {\n"
        "      if (!this.scheduled || !Number.isFinite(this.hold)) return -1;\n"
        "      const toWatch = Math.max(0, this.hold - this.t);\n"
        "      let tw = HOLD.watch + Math.max(0, this._alongAt(x, z, HOLD.watch) + FACE_AT_LAUNCH) / LEAD_SPEED;\n"
        "      for (let i = 0; i < 6; i++) {\n"
        "        const v = Math.min(tw, HOLD.watch);\n"
        "        const a = this._alongAt(x, z, v);\n"
        "        tw = a <= -SPAWN + WATCH_CREEP * v + BAND\n"
        "          ? Math.max(0, (a - (-SPAWN + BAND)) / WATCH_CREEP)\n"
        "          : HOLD.watch + (this._alongAt(x, z, tw) + FACE_AT_LAUNCH) / LEAD_SPEED;\n"
        "      }\n"
        "      return toWatch + Math.max(0, tw);\n"
        "    }\n"
        "    if (this.phase === 'watch' || this.phase === 'front' || this.phase === 'peak') {\n"
        "      const rem = this.phase === 'watch' ? Math.max(0, HOLD.watch - this.t) : 0;\n"
        "      const edgeNow = this.edge, v0 = this.veer, eL = -FACE_AT_LAUNCH - BAND;\n"
        "      let tau = Math.max(0, (this.along(x, z) - (edgeNow + BAND)) / LEAD_SPEED);\n"
        "      for (let i = 0; i < 6; i++) {\n"
        "        const a = this._alongAt(x, z, v0 + tau);\n"
        "        if (rem > 0 && tau <= rem) tau = Math.max(0, (a - (edgeNow + BAND)) / WATCH_CREEP);\n"
        "        else if (rem > 0) tau = rem + Math.max(0, (a - (eL + BAND)) / LEAD_SPEED);\n"
        "        else tau = Math.max(0, (a - (edgeNow + BAND)) / LEAD_SPEED);\n"
        "      }\n"
        "      return Math.max(0, tau);\n"
        "    }\n"
        "    return 0;\n"
        "  }\n"
        "\n"
        "  get state() {\n",
    ),
]


def apply_patch(src: str) -> str:
    """Apply REPLACEMENTS to storm.js source; assert every anchor is unique."""
    out = src
    for i, (old, new) in enumerate(REPLACEMENTS):
        n = out.count(old)
        if n != 1:
            raise AssertionError(f'P-STORM anchor #{i + 1} occurs {n} times, expected 1:\n{old[:120]}')
        out = out.replace(old, new)
    return out


def load_sources(repo: pathlib.Path = REPO):
    storm = (repo / 'src' / 'world' / 'storm.js').read_text(encoding='utf-8')
    noise = (repo / 'src' / 'utils' / 'noise.js').read_text(encoding='utf-8')
    return storm, noise


def make_js_bundle(storm_src: str, noise_src: str) -> str:
    """Turn the two ES modules into one classic script for QuickJS (strips import/export)."""
    import re
    noise_js = re.sub(r'\bexport\s+', '', noise_src)
    storm_js = re.sub(r'^import .*$', '', storm_src, flags=re.M)
    storm_js = re.sub(r'\bexport\s+', '', storm_js)
    return noise_js + '\n' + storm_js


def build_diff(repo: pathlib.Path = REPO) -> str:
    storm, _ = load_sources(repo)
    patched = apply_patch(storm)
    diff = difflib.unified_diff(
        storm.splitlines(keepends=True), patched.splitlines(keepends=True),
        fromfile='a/src/world/storm.js', tofile='b/src/world/storm.js', n=3)
    header = (
        '# B3 · S-02 P-STORM — PROPOSED diff for src/world/storm.js (1.4.0 candidate fe0115e)\n'
        '# NOT applied to the repository.  Generated by patch_spec.py.\n'
        '# Verified in-memory against the real JS by js_parity.py (heading=null max |Δ| = 0).\n'
    )
    return header + ''.join(diff)


PROPOSED_METHODS = r'''// B3 · S-02 P-STORM — proposed methods for src/world/storm.js (1.4.0 candidate fe0115e)
// Anchors are line numbers in the unmodified file; see storm_patch.diff for exact edits.

// storm.js:95-104  ── arm(lead, heading): deterministic bearing for slice/QA ──
  arm(lead = 100, heading = null) {
    this.enabled = true; this.pinned = false; this.scheduled = true;
    // P-STORM: a finite heading pins the wind axis for slice/QA; null keeps the 1.4 dice.
    this.pendingHeading = Number.isFinite(heading) ? heading : null;
    if (Number.isFinite(this.pendingHeading) && this.phase === 'calm') {
      this.heading = this.targetHeading = this.h0 = this.pendingHeading; this.veer = 0;
      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    }
    // A beat that lands while a slab is still crossing queues behind that slab.
    if (this.phase !== 'calm') { this.pendingLead = lead; return this; }
    this.pendingLead = 0;
    this.phase = 'calm'; this.t = 0;
    this.hold = Math.max(4, lead - HOLD.watch);
    return this;
  }

// storm.js:219-224  ── _startEvent consumes the pending bearing where the dice roll was ──
  _startEvent() {
    const fixed = this.pendingHeading; this.pendingHeading = null;
    this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;
    this.h0 = this.heading; this.veer = 0;
    this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    this.edge = -SPAWN; this.trail = -SPAWN - SLAB_TAIL;
  }

// storm.js:305-308  ── advance(): calm veer freeze while a finite heading is pending ──
    if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {
      this.veer += dt;
      this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;
      this.heading = damp(this.heading, this.targetHeading, 0.4, dt);
      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    }

// storm.js:289  ── aftermath: queued beat keeps its heading across the re-arm ──
          if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }

// storm.js:108-118, 209-212  ── hygiene: holdSky/freeSky/force clear pendingHeading ──
  holdSky() { ... this.pendingLead = 0; this.pendingHeading = null; ... }
  freeSky() { ... this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null; ... }
  force(phase) { this.pendingHeading = null; this.phase = phase; this.t = 0; ... }

// storm.js:363 (before `get state`)  ── veer-aware impactIn ──
  _headingAt(v) {
    const k = 0.4; let h = this.h0;
    for (const [A, w] of [[0.35, 0.045], [0.2, 0.013]]) {
      const den = k * k + w * w;
      h += A * (k * k * Math.sin(w * v) - k * w * Math.cos(w * v) + k * w * Math.exp(-k * v)) / den;
    }
    return h;
  }
  _alongAt(x, z, v) { const h = this._headingAt(v); return x * Math.cos(h) + z * Math.sin(h); }
  impactIn(x, z) {
    if (this.phase === 'calm') {
      if (!this.scheduled || !Number.isFinite(this.hold)) return -1;
      const toWatch = Math.max(0, this.hold - this.t);
      let tw = HOLD.watch + Math.max(0, this._alongAt(x, z, HOLD.watch) + FACE_AT_LAUNCH) / LEAD_SPEED;
      for (let i = 0; i < 6; i++) {
        const v = Math.min(tw, HOLD.watch);
        const a = this._alongAt(x, z, v);
        tw = a <= -SPAWN + WATCH_CREEP * v + BAND
          ? Math.max(0, (a - (-SPAWN + BAND)) / WATCH_CREEP)
          : HOLD.watch + (this._alongAt(x, z, tw) + FACE_AT_LAUNCH) / LEAD_SPEED;
      }
      return toWatch + Math.max(0, tw);
    }
    if (this.phase === 'watch' || this.phase === 'front' || this.phase === 'peak') {
      const rem = this.phase === 'watch' ? Math.max(0, HOLD.watch - this.t) : 0;
      const edgeNow = this.edge, v0 = this.veer, eL = -FACE_AT_LAUNCH - BAND;
      let tau = Math.max(0, (this.along(x, z) - (edgeNow + BAND)) / LEAD_SPEED);
      for (let i = 0; i < 6; i++) {
        const a = this._alongAt(x, z, v0 + tau);
        if (rem > 0 && tau <= rem) tau = Math.max(0, (a - (edgeNow + BAND)) / WATCH_CREEP);
        else if (rem > 0) tau = rem + Math.max(0, (a - (eL + BAND)) / LEAD_SPEED);
        else tau = Math.max(0, (a - (edgeNow + BAND)) / LEAD_SPEED);
      }
      return Math.max(0, tau);
    }
    return 0;
  }

// OPTIONAL separate fix (S-02b, not part of the A/B-equivalent patch):
// storm.js:45/116/203/211/290  lerp(...HOLD.calm) → NaN because lerp(a,b,t) gets t=undefined.
// Fix: lerp(HOLD.calm[0], HOLD.calm[1], Math.random())  → uniform [140,230] s.
'''


def main() -> int:
    here = pathlib.Path(__file__).resolve().parent
    storm, _ = load_sources()
    patched = apply_patch(storm)
    diff = build_diff()
    (here / 'storm_patch.diff').write_text(diff, encoding='utf-8')
    (here / 'storm_patch.methods.js').write_text(PROPOSED_METHODS, encoding='utf-8')
    print(f'[patch_spec] anchors ok: {len(REPLACEMENTS)} replacements; '
          f'storm.js {len(storm)} → {len(patched)} bytes')
    print(f'[patch_spec] wrote storm_patch.diff ({len(diff)} bytes) and storm_patch.methods.js')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
