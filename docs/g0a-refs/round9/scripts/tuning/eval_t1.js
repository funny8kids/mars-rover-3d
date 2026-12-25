(() => {
  const R = window.__RSB;
  const env = R.env();
  env.tune.fogScale = 0.977;
  env.sky.mat.uniforms.uGlowW.value = 0.9;
  const wg = R.wetGround;
  if (wg) { wg.tune.wetness = 0.75; wg.tune.refl = 1.0; wg.tune.ripple = 0.9; }
  const nw = R.neonWeather;
  if (nw && nw.uniforms && nw.uniforms.splash) {
    const s = nw.uniforms.splash;
    s.uColCold.value.setRGB(0.17, 0.23, 0.27);
    s.uR0.value = 0.11; s.uR1.value = 0.46;
  }
  const r = R.post().composer.renderer;
  let v = r.toneMappingExposure;
  Object.defineProperty(r, 'toneMappingExposure', { get() { return v * 0.5; }, set(x) { v = x; }, configurable: true });
  return { exp: r.toneMappingExposure, fog: env.fog.density, glow: env.sky.mat.uniforms.uGlowW.value };
})()
