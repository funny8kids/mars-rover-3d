#!/usr/bin/env python3
"""Generate the shot10 --eval-after-file probe for the R11 m4 fireworks module.

Writes audits/eval_fw_<tag>.js.  The probe is intentionally cheap (no composer.render() /
readPixels in-page — SwiftShader composer frames cost 1-30 s each): it imports out/fireworks.js in
the live page (the import map resolves 'three'), creates the module on the real scene with the
real megacity anchors, drives setShow(program, showT) + update(camera, env.state), and returns the
module state.  shot10's own frame probe then renders and captures exactly that state, and
scripts/compare_shot.py diffs the PNG against the archived R10 base10_{view}.png offline.
Usage: python3 scripts/gen_eval.py <prog 0|1|2> <showT> <tag> [view=hub]
"""
import json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..'))

TPL = r'''
(async () => {
  const t0 = performance.now();
  const r = window.__RSB;
  try {
    const mod = await import('/.ultramath/smy3piz6g/m4/out/fireworks.js');
    const t1 = performance.now();
    const mega = r.megacity();
    const anchors = mega && Array.isArray(mega.anchors) ? mega.anchors : null;
    const pixelRatio = r.post().composer.renderer.getPixelRatio();
    const fw = mod.createFireworks(r.scene(), { pixelRatio, anchors });
    window.__FW = fw;
    const t2 = performance.now();
    fw.setShow(1, 0.75, __PROG__, 0, __TSHOW__);
    fw.update(1 / 30, 100 + __TSHOW__, r.camera(), r.env().state);
    const t3 = performance.now();
    const u = {};
    for (const k of Object.keys(fw.uniforms[0])) u[k] = +(+fw.uniforms[0][k].value).toFixed(4);
    return {
      ok: true, prog: __PROG__, tShow: __TSHOW__,
      ms: { importMs: Math.round(t1 - t0), createMs: Math.round(t2 - t1), updateMs: Math.round(t3 - t2) },
      anchors: anchors ? anchors.length : null, pixelRatio,
      counts: JSON.parse(JSON.stringify(fw.counts)),
      state: { active: +fw.state.active.toFixed(3), level: fw.state.level, phase: fw.state.phase,
        program: fw.state.program, t: fw.state.t, bursts: fw.state.bursts, fired: fw.state.fired, key: fw.state.key },
      program: fw.program, programKey: fw.programKey,
      visible: { group: fw.group.visible, mesh: fw.group.children[0].visible },
      uniforms: u,
      cam: { pos: r.camera().position.toArray().map(v => +v.toFixed(2)), fov: +r.camera().fov.toFixed(2) },
      gate: { bloomThreshold: r.post().bloom ? +r.post().bloom.threshold.toFixed(3) : null,
        bloomStrength: r.post().bloom ? +r.post().bloom.strength.toFixed(3) : null,
        exposure: +r.post().composer.renderer.toneMappingExposure.toFixed(3) },
      envState: { nightF: r.env().state.nightF, duskF: r.env().state.duskF, stormF: r.env().state.stormF },
    };
  } catch (e) {
    return { ok: false, error: String((e && e.stack) || e).slice(0, 1500) };
  }
})()
'''

def main():
    prog = int(sys.argv[1]); tshow = float(sys.argv[2]); tag = sys.argv[3]
    src = TPL.replace('__PROG__', str(prog)).replace('__TSHOW__', str(tshow))
    outp = os.path.join(ROOT, 'audits', f'eval_fw_{tag}.js')
    open(outp, 'w').write(src)
    print(outp)

if __name__ == '__main__':
    main()
