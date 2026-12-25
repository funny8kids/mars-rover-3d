(() => {
  const R = window.__RSB;
  const env = R.env();
  env.tune.fogScale = 0.977;
  env.tune.fogColorMul = 0.85;
  env.sky.mat.uniforms.uGlowW.value = 0.85;
  const orig = env.update.bind(env);
  env.update = function (...a) {
    const s = orig(...a);
    const n = s.nightF;
    env.sun.intensity *= 1 - n * 0.45;
    env.hemi.intensity *= 1 - n * 0.40;
    env.amb.intensity *= 1 - n * 0.25;
    env.fillMagenta.intensity *= 1 - n * 0.15;
    env.fillCyan.intensity *= 1 - n * 0.15;
    env.sun.color.b *= 1 - n * 0.30;
    env.hemi.color.b *= 1 - n * 0.22;
    return s;
  };
  const wg = R.wetGround;
  if (wg) { wg.tune.wetness = 0.40; wg.tune.refl = 1.25; wg.tune.ripple = 0.30; }
  const nw = R.neonWeather;
  if (nw && nw.uniforms && nw.uniforms.splash) {
    const s = nw.uniforms.splash;
    s.uColCold.value.setRGB(0.11, 0.145, 0.17);
    s.uR0.value = 0.085; s.uR1.value = 0.32; s.uCycle.value = 0.29;
  }
  const r = R.post().composer.renderer;
  let v = r.toneMappingExposure;
  Object.defineProperty(r, 'toneMappingExposure', { get() { return v * (1 - 0.50 * (window.__RSB.env().state.nightF || 0)); }, set(x) { v = x; }, configurable: true });
  return { exp: r.toneMappingExposure, fog: env.fog.density };
})()
