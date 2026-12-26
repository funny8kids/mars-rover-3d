#!/usr/bin/env python3
"""Generate audits/eval_fw_hubB23.js: hub view, night — create fireworks on the live scene,
drive programme B @ 23.0 s (m13 `--shot=fireworks` climax frame), run the qa11 causal diff
(composer render visible vs group.visible=false, gl.readPixels), check day-hide + program
switch on the same handle, and leave the page on B @ 23 s for the screenshot."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))
SRC = r'''
(async () => {
  const t0 = performance.now();
  const r = window.__RSB;
  try {
    const mod = await import('/.ultramath/smy3piz6g/m4/out/fireworks.js');
    const mega = r.megacity();
    const anchors = mega && Array.isArray(mega.anchors) ? mega.anchors : null;
    const rn = r.post().composer.renderer, gl = rn.getContext();
    const w = rn.domElement.width, h = rn.domElement.height;
    const fw = mod.createFireworks(r.scene(), { pixelRatio: rn.getPixelRatio(), anchors });
    window.__FW = fw;
    const cam = r.camera(), env = r.env();
    cam.updateMatrixWorld(true);
    const out = { ok: true, w, h, anchors: anchors ? anchors.length : null };

    // programme B @ 23.0 s
    fw.setShow(1, 0.75, 1, 0, 23.0);
    fw.update(1 / 30, 123.0, cam, env.state);
    out.countsB23 = JSON.parse(JSON.stringify(fw.counts));
    out.stateB23 = { active: +fw.state.active.toFixed(3), level: fw.state.level, phase: fw.state.phase,
      program: fw.state.program, t: fw.state.t, bursts: fw.state.bursts, fired: fw.state.fired, key: fw.state.key };

    // day-hide on the same handle (no render needed)
    fw.update(1 / 30, 124.0, cam, { nightF: 0, duskF: 0, dayF: 1, stormF: 0 });
    out.day = { visible: fw.group.visible, mesh: fw.group.children[0].visible, activeDraws: fw.counts.activeDraws,
      uLevel: +fw.uniforms[0].uLevel.value.toFixed(4), uNight: +fw.uniforms[0].uNight.value.toFixed(4),
      stateActive: +fw.state.active.toFixed(4) };

    // programme switch C then back to B (telemetry only)
    fw.setShow(1, 0.75, 2, 0, 23.0);
    fw.update(1 / 30, 125.0, cam, env.state);
    out.programC = { program: fw.state.program, countsProgram: fw.counts.program, uProgram: fw.uniforms[0].uProgram.value,
      programKey: fw.programKey, activeBursts: fw.counts.activeBursts };

    // restore B @ 23
    fw.setShow(1, 0.75, 1, 0, 23.0);
    fw.update(1 / 30, 126.0, cam, env.state);
    out.restored = { visible: fw.group.visible, activeDraws: fw.counts.activeDraws, program: fw.state.program };

    // qa11-style causal framebuffer diff for B @ 23 s
    const capture = () => { const b = new Uint8Array(w * h * 4); gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, b); return b; };
    const tDiff = performance.now();
    r.post().composer.render();
    const a = capture();
    const prevVis = fw.group.visible;
    fw.group.visible = false;
    r.post().composer.render();
    const b = capture();
    fw.group.visible = prevVis;
    let changed = 0, strong = 0, sumPos = 0, maxD = 0, top = 0, bot = 0;
    let minX = w, maxX = -1, minY = h, maxY = -1;
    for (let i = 0; i < w * h; i++) {
      const dr = a[i * 4] - b[i * 4], dg = a[i * 4 + 1] - b[i * 4 + 1], db = a[i * 4 + 2] - b[i * 4 + 2];
      const ar = dr < 0 ? -dr : dr, ag = dg < 0 ? -dg : dg, ab = db < 0 ? -db : db;
      const d = ar > ag ? (ar > ab ? ar : ab) : (ag > ab ? ag : ab);
      if (d > maxD) maxD = d;
      if (d > 12) {
        changed++;
        const row = Math.floor(i / w), col = i % w;
        if (row >= h / 2) top++; else bot++;
        if (col < minX) minX = col; if (col > maxX) maxX = col;
        if (row < minY) minY = row; if (row > maxY) maxY = row;
        const dl = 0.2126 * dr + 0.7152 * dg + 0.0722 * db;
        if (dl > 0) sumPos += dl;
      }
      if (d > 40) strong++;
    }
    out.diff = { changed, strong, changedPct: +(100 * changed / (w * h)).toFixed(3),
      meanAddedLuma: changed ? +(sumPos / changed).toFixed(2) : 0, maxDiff: maxD, top, bot,
      bbox: changed ? [minX, minY, maxX, maxY] : null, ms: Math.round(performance.now() - tDiff) };
    r.post().composer.render();
    out.totalMs = Math.round(performance.now() - t0);
    return out;
  } catch (e) {
    return { ok: false, error: String((e && e.stack) || e).slice(0, 1500) };
  }
})()
'''
outp = os.path.join(ROOT, 'audits', 'eval_fw_hubB23.js')
open(outp, 'w').write(SRC)
print(outp)
