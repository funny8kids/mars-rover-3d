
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
    fw.setShow(1, 0.75, 1, 0, 23.0);
    fw.update(1 / 30, 100 + 23.0, r.camera(), r.env().state);
    const t3 = performance.now();
    const u = {};
    for (const k of Object.keys(fw.uniforms[0])) u[k] = +(+fw.uniforms[0][k].value).toFixed(4);
    return {
      ok: true, prog: 1, tShow: 23.0,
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
