(() => {
  const R = window.__RSB;
  const env = R.env();
  env.tune.fogScale = 0.977;
  env.sky.mat.uniforms.uGlowW.value = 0.85;
  const orig = env.update.bind(env);
  env.update = function (...a) {
    const s = orig(...a);
    env.sun.intensity *= 0.60;      // moon key
    env.hemi.intensity *= 0.75;
    env.amb.intensity *= 0.85;
    return s;
  };
  const wg = R.wetGround;
  if (wg) { wg.tune.wetness = 0.45; wg.tune.refl = 1.0; wg.tune.ripple = 0.25; }
  const nw = R.neonWeather;
  if (nw && nw.uniforms && nw.uniforms.splash) {
    const s = nw.uniforms.splash;
    s.uColCold.value.setRGB(0.12, 0.16, 0.19);
    s.uR0.value = 0.09; s.uR1.value = 0.34; s.uCycle.value = 0.30;
  }
  const r = R.post().composer.renderer;
  let v = r.toneMappingExposure;
  Object.defineProperty(r, 'toneMappingExposure', { get() { return v * 0.60; }, set(x) { v = x; }, configurable: true });
  return { exp: r.toneMappingExposure, fog: env.fog.density };
})()
