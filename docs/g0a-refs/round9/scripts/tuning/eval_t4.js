(() => {
  const R = window.__RSB;
  const env = R.env();
  env.tune.fogScale = 0.977;
  env.tune.fogColorMul = 0.85;
  env.sky.mat.uniforms.uGlowW.value = 0.80;
  const orig = env.update.bind(env);
  env.update = function (...a) {
    const s = orig(...a);
    env.sun.intensity *= 0.45;
    env.hemi.intensity *= 0.55;
    env.amb.intensity *= 0.70;
    env.fillMagenta.intensity *= 0.80;
    env.fillCyan.intensity *= 0.80;
    return s;
  };
  const wg = R.wetGround;
  if (wg) { wg.tune.wetness = 0.35; wg.tune.refl = 1.1; wg.tune.ripple = 0.2; }
  const nw = R.neonWeather;
  if (nw && nw.uniforms && nw.uniforms.splash) {
    const s = nw.uniforms.splash;
    s.uColCold.value.setRGB(0.10, 0.13, 0.15);
    s.uR0.value = 0.08; s.uR1.value = 0.30; s.uCycle.value = 0.28;
  }
  const r = R.post().composer.renderer;
  let v = r.toneMappingExposure;
  Object.defineProperty(r, 'toneMappingExposure', { get() { return v * 0.50; }, set(x) { v = x; }, configurable: true });
  return { exp: r.toneMappingExposure, fog: env.fog.density };
})()
