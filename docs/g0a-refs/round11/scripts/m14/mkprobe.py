#!/usr/bin/env python3
"""mkprobe.py — generate the m14 R11 shot10 probe (setup + chunk files) from a spec JSON.

Usage: python3 scripts/mkprobe.py audits/specs/<name>.json audits/evals/<name>

Emits:
  audits/evals/<name>_setup.js       shot10 --eval-file: freezes the rAF loop, runs the 90-frame
                                     photo snap, installs the readback + lever harness on
                                     window.__m14, returns a small meta object.
  audits/evals/<name>_c<k>.js        shot10 --eval-after-file chunks: window.__m14.run([names])
  audits/evals/<name>_finish.js      shot10 --eval-after-file: window.__m14.finish()
  audits/evals/<name>.argv.json      the shot10 argument list (relative to repo root)

Why the chunking: in SwiftShader every rendered frame is expensive (0.3-12 s under swarm load)
and shot10 runs each --eval-after as one Runtime.evaluate with a 120 s timeout, so a sweep is
split into chunks of <= chunkSize variants, each chunk its own evaluate.  Rendering goes through
`composer.renderToScreen = false` -> a quad copy into an RGBA8 render target ->
renderer.readRenderTargetPixels (the default-framebuffer readback / canvas drawImage path hangs
for >65 s in headless SwiftShader; an RGBA8 FBO readPixels is ~1 ms after the frame drains).

The lever semantics mirror the R11 modules exactly:
  * m2 megacity night glow: materialGroups[g].emissiveIntensity *= eff at nightF=1 (equivalent to
    m2 v6's emissive-colour scale k = 1 - w*(1-eff) at w=1).  megAll / meg{group}.
  * m3 post top-band rolloff: the exact R11-TOP block from m3 out/post.js (uTopAmt = 0.60 clear
    night, tuner uTopW, uTopHiW) injected into the R10 FINAL fragment shader at the m3 location.
  * m1 env: R10 tune keys (fogScale/fogColorMul/nightHemi/nightAmb/fillScale/nightKeyWarm/
    nightFillWarm) + fogDensityMul direct diagnostic + m1proxy (global fog density/colour proxy,
    an upper bound for m1 v5 nightHeightFog/nightTopDark since m1 leaves street level untouched).
  * m10 sky uniforms uGlowW/uCloud/uDomeH/uHaloW; wet_ground tune; exposure; post tuners.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

M3_TOP_BLOCK = r"""  // R11-TOP-BEGIN (m3 out/post.js block, injected for the m14 sweep)
  float topAmt = 0.60 * clamp(uTopW, 0.0, 2.5) * (1.0 - smoothstep(0.25, 0.75, clamp(uStorm, 0.0, 1.0)));
  if (topAmt > 0.0001){
    float topV = smoothstep(0.50, 0.98, uv.y);
    vec2 topC2 = vec2((uv.x - 0.5) * 1.10, uv.y - 0.38);
    float topCv = smoothstep(0.56, 0.92, length(topC2));
    float topMask = topV * (1.0 + 0.22 * topCv);
    float topPeak = max(col.r, max(col.g, col.b));
    float topKeep = clamp(smoothstep(0.35, 1.30, topPeak) * clamp(uTopHiW, 0.0, 2.0), 0.0, 1.0);
    float topRoll = clamp(topAmt * topMask, 0.0, 0.90) * (1.0 - 0.85 * topKeep);
    col = col * (1.0 - topRoll) + vec3(0.0180, 0.0162, 0.0117) * topRoll;
  }
  // R11-TOP-END
"""

TEMPLATE = r"""
(async () => {
  const r = window.__RSB;
  const post = r.post();
  const R = post.composer.renderer;
  const THREE = r.THREE;
  // ── freeze the rAF loop first (no background renders queued behind the probe) ────────────
  R.setAnimationLoop(null);
  // block nightShow's 3 s pre-window staging during the snap (elapsed may pass 5 s on re-snap)
  const nsEarly = r.nightShow;
  if (nsEarly && nsEarly.setEnabled) nsEarly.setEnabled(false);
  if (r.photo) r.photo(true);
  const SNAP = __SNAP__;
  if (SNAP > 0) for (let i = 0; i < SNAP; i++) r.frame(1 / 30);
  const cv = R.domElement;
  const W = cv.width, H = cv.height;
  const N = W * H;
/*__STATS_CORE__*/
  const reuse = {};
  // ── handles / baseline snapshot ───────────────────────────────────────────────────────────
  const mg = r.megacity().materialGroups;
  const MGN = ['cyan', 'magenta', 'amber', 'white', 'red', 'windows', 'ads'];
  const mgBase = {}; const mgInfo = {};
  for (const g of MGN) {
    mgBase[g] = mg[g].map(m => m.emissiveIntensity);
    mgInfo[g] = mg[g].map(m => ({ n: m.name, ei: +(+m.emissiveIntensity).toFixed(3),
      e: '#' + m.emissive.getHexString(), map: !!m.emissiveMap }));
  }
  const nl = r.neonLife;
  const holo = nl && nl.holo ? nl.holo : [];
  const holoBase = holo.map(h => ({ base: h.base, em: h.mat.emissiveIntensity }));
  const env = r.env();
  const skyU = env.sky.mat.uniforms;
  const fu = post.final.uniforms;
  const wetM = r.wetGround;
  const nsMod = r.nightShow;
  const showEnabled0 = nsMod && nsMod.counts ? nsMod.counts.enabled : 1;
  if (nsMod && nsMod.setEnabled) nsMod.setEnabled(false);
  const baseObj = r.filmBase ? r.filmBase() : null;
  const crystal = baseObj ? baseObj.crystalMat : null;
  const megGroup = r.scene().getObjectByName('Megacity ring');
  const terrainObj = r.scene().getObjectByName('terrain');
  const baseGroup = (baseObj && baseObj.group) ? baseObj.group : null;
  const sceneEnv0 = r.scene().environment;
  const nav0 = r.sol ? r.sol().elapsed : null;
  const orig = {
    exposure: R.toneMappingExposure,
    sunI: env.sun.intensity, hemiI: env.hemi.intensity, ambI: env.amb.intensity,
    fillI: env.fill.intensity, fillMagI: env.fillMagenta.intensity, fillCyanI: env.fillCyan.intensity,
    bloomS: post.bloom.strength, bloomT: post.bloom.threshold, bloomR: post.bloom.radius,
    vignette: fu.uVignette.value,
    toneW: fu.uToneW.value, warmW: fu.uWarmW.value, toeW: fu.uToeW.value,
    anaW: fu.uAnaW.value, starW: fu.uStarW.value, rainW: fu.uRainLensW.value,
    tune: Object.assign({}, env.tune),
    sky: { uGlowW: skyU.uGlowW.value, uCloud: skyU.uCloud.value, uDomeH: skyU.uDomeH.value, uHaloW: skyU.uHaloW.value },
    wet: Object.assign({}, wetM.tune),
    crystalEm: crystal ? crystal.emissiveIntensity : null,
    fogDensity: env.fog.density, fogColor: env.fog.color.clone(),
    vis: { meg: megGroup ? megGroup.visible : true, neon: nl ? nl.group.visible : true,
           holo: r.skyHolo ? r.skyHolo.group.visible : true,
           beams: r.showBeams ? r.showBeams.group.visible : true,
           thunder: r.thunder && r.thunder.group ? r.thunder.group.visible : true,
           wet: wetM.mesh ? wetM.mesh.visible : true, sky: env.sky.mesh.visible,
           base: baseGroup ? baseGroup.visible : true, terrain: terrainObj ? terrainObj.visible : true },
  };
  // ── m3 top-band rolloff injection (exact R11-TOP block, parameterised by uTopW/uTopHiW) ───
  const finalMat = post.final.material;
  const shader0 = finalMat.fragmentShader;
  let patched = false;
  const VIGN = '  col *= clamp(1.0 - r2 * uVignette * mix(1.45, 0.85, uNight), 0.0, 1.5);';
  function ensurePatch() {
    if (patched) return true;
    if (shader0.indexOf(VIGN) < 0) return false;
    let src = shader0.replace('precision highp float;', 'precision highp float;\nuniform float uTopW, uTopHiW;');
    src = src.replace(VIGN, __M3_BLOCK__ + '\n' + VIGN);
    finalMat.fragmentShader = src;
    finalMat.needsUpdate = true;
    fu.uTopW = { value: 1.0 }; fu.uTopHiW = { value: 1.0 };
    patched = true;
    return true;
  }
  // ── reset / apply ──────────────────────────────────────────────────────────────────────────
  function resetAll() {
    for (const g of MGN) { const arr = mg[g], b = mgBase[g]; for (let i = 0; i < arr.length; i++) arr[i].emissiveIntensity = b[i]; }
    for (let i = 0; i < holo.length; i++) { holo[i].base = holoBase[i].base; holo[i].mat.emissiveIntensity = holoBase[i].em; }
    R.toneMappingExposure = orig.exposure;
    env.sun.intensity = orig.sunI; env.hemi.intensity = orig.hemiI; env.amb.intensity = orig.ambI;
    env.fill.intensity = orig.fillI; env.fillMagenta.intensity = orig.fillMagI; env.fillCyan.intensity = orig.fillCyanI;
    post.bloom.strength = orig.bloomS; post.bloom.threshold = orig.bloomT; post.bloom.radius = orig.bloomR;
    fu.uVignette.value = orig.vignette;
    fu.uToneW.value = orig.toneW; fu.uWarmW.value = orig.warmW; fu.uToeW.value = orig.toeW;
    fu.uAnaW.value = orig.anaW; fu.uStarW.value = orig.starW; fu.uRainLensW.value = orig.rainW;
    for (const k in orig.tune) env.tune[k] = orig.tune[k];
    skyU.uGlowW.value = orig.sky.uGlowW; skyU.uCloud.value = orig.sky.uCloud;
    skyU.uDomeH.value = orig.sky.uDomeH; skyU.uHaloW.value = orig.sky.uHaloW;
    for (const k in orig.wet) wetM.tune[k] = orig.wet[k];
    if (crystal) crystal.emissiveIntensity = orig.crystalEm;
    env.fog.density = orig.fogDensity; env.fog.color.copy(orig.fogColor);
    if (megGroup) megGroup.visible = orig.vis.meg;
    if (nl) nl.group.visible = orig.vis.neon;
    if (r.skyHolo) r.skyHolo.group.visible = orig.vis.holo;
    if (r.showBeams) r.showBeams.group.visible = orig.vis.beams;
    if (r.thunder && r.thunder.group) r.thunder.group.visible = orig.vis.thunder;
    if (wetM.mesh) wetM.mesh.visible = orig.vis.wet;
    env.sky.mesh.visible = orig.vis.sky;
    if (baseGroup) baseGroup.visible = orig.vis.base;
    if (terrainObj) terrainObj.visible = orig.vis.terrain;
    r.scene().environment = sceneEnv0;
    if (patched) { fu.uTopW.value = 0; }
  }
  function reapplyPost(v) {
    // main.js update() re-writes these every frame; re-apply after any r.frame() step
    if (v.megAll !== undefined) {
      for (const g of MGN) { const arr = mg[g]; for (let i = 0; i < arr.length; i++) arr[i].emissiveIntensity = mgBase[g][i] * v.megAll; }
      for (let i = 0; i < holo.length; i++) { holo[i].base = holoBase[i].base * v.megAll; holo[i].mat.emissiveIntensity = holoBase[i].em * v.megAll; }
    }
    if (v.meg) for (const g in v.meg) {
      if (!mg[g]) continue;
      const arr = mg[g], f = v.meg[g];
      for (let i = 0; i < arr.length; i++) arr[i].emissiveIntensity = mgBase[g][i] * f;
      if (g === 'ads') for (let i = 0; i < holo.length; i++) { holo[i].base = holoBase[i].base * f; holo[i].mat.emissiveIntensity = holoBase[i].em * f; }
    }
    if (v.keyMul !== undefined) env.sun.intensity *= v.keyMul;
    if (v.hemiMul !== undefined) env.hemi.intensity *= v.hemiMul;
    if (v.keyMul !== undefined) env.sun.intensity = orig.sunI * v.keyMul;
    if (v.hemiMul !== undefined) env.hemi.intensity = orig.hemiI * v.hemiMul;
    if (v.exp !== undefined) R.toneMappingExposure = orig.exposure * v.exp;
    if (v.bloomS !== undefined) post.bloom.strength = orig.bloomS * v.bloomS;
    if (v.bloomT !== undefined) post.bloom.threshold = orig.bloomT * v.bloomT;
    if (v.bloomR !== undefined) post.bloom.radius = v.bloomR;
    if (v.vignette !== undefined) fu.uVignette.value = v.vignette;
    if (v.toeW !== undefined) fu.uToeW.value = orig.toeW * v.toeW;
    if (v.m3top) {
      ensurePatch();
      fu.uTopW.value = v.m3top.w !== undefined ? v.m3top.w : 1.0;
      fu.uTopHiW.value = v.m3top.hi !== undefined ? v.m3top.hi : 1.0;
    }
  }
  function apply(v) {
    let step = false;
    if (v.megAll !== undefined) {
      for (const g of MGN) { const arr = mg[g]; for (let i = 0; i < arr.length; i++) arr[i].emissiveIntensity = mgBase[g][i] * v.megAll; }
      for (let i = 0; i < holo.length; i++) { holo[i].base = holoBase[i].base * v.megAll; holo[i].mat.emissiveIntensity = holoBase[i].em * v.megAll; }
    }
    if (v.meg) for (const g in v.meg) {
      if (!mg[g]) continue;
      const arr = mg[g], f = v.meg[g];
      for (let i = 0; i < arr.length; i++) arr[i].emissiveIntensity = mgBase[g][i] * f;
      if (g === 'ads') for (let i = 0; i < holo.length; i++) { holo[i].base = holoBase[i].base * f; holo[i].mat.emissiveIntensity = holoBase[i].em * f; }
    }
    if (v.keyMul !== undefined) env.sun.intensity = orig.sunI * v.keyMul;
    if (v.hemiMul !== undefined) env.hemi.intensity = orig.hemiI * v.hemiMul;
    if (v.exp !== undefined) R.toneMappingExposure = orig.exposure * v.exp;
    if (v.bloomS !== undefined) post.bloom.strength = orig.bloomS * v.bloomS;
    if (v.bloomT !== undefined) post.bloom.threshold = orig.bloomT * v.bloomT;
    if (v.bloomR !== undefined) post.bloom.radius = v.bloomR;
    if (v.vignette !== undefined) fu.uVignette.value = v.vignette;
    if (v.toneW !== undefined) fu.uToneW.value = orig.toneW * v.toneW;
    if (v.warmW !== undefined) fu.uWarmW.value = orig.warmW * v.warmW;
    if (v.toeW !== undefined) fu.uToeW.value = orig.toeW * v.toeW;
    if (v.anaW !== undefined) fu.uAnaW.value = orig.anaW * v.anaW;
    if (v.starW !== undefined) fu.uStarW.value = orig.starW * v.starW;
    if (v.rainW !== undefined) fu.uRainLensW.value = orig.rainW * v.rainW;
    if (v.sky) for (const k in v.sky) { if (skyU[k]) skyU[k].value = v.sky[k]; }
    if (v.envTune) { for (const k in v.envTune) env.tune[k] = v.envTune[k]; step = true; }
    if (v.wet) { for (const k in v.wet) wetM.tune[k] = v.wet[k]; step = true; }
    if (v.crystal !== undefined && crystal) crystal.emissiveIntensity = orig.crystalEm * v.crystal;
    if (v.fogDensityMul !== undefined) env.fog.density = orig.fogDensity * v.fogDensityMul;
    if (v.hide) for (const k in v.hide) {
      const hide = !!v.hide[k];
      if (k === 'meg' && megGroup) megGroup.visible = !hide;
      else if (k === 'neon' && nl) nl.group.visible = !hide;
      else if (k === 'holo' && r.skyHolo) r.skyHolo.group.visible = !hide;
      else if (k === 'beams' && r.showBeams) r.showBeams.group.visible = !hide;
      else if (k === 'thunder' && r.thunder && r.thunder.group) r.thunder.group.visible = !hide;
      else if (k === 'wet' && wetM.mesh) wetM.mesh.visible = !hide;
      else if (k === 'sky') env.sky.mesh.visible = !hide;
      else if (k === 'base' && baseGroup) baseGroup.visible = !hide;
      else if (k === 'terrain' && terrainObj) terrainObj.visible = !hide;
    }
    if (v.ibl0) r.scene().environment = null;
    if (v.m3top) {
      ensurePatch();
      fu.uTopW.value = v.m3top.w !== undefined ? v.m3top.w : 1.0;
      fu.uTopHiW.value = v.m3top.hi !== undefined ? v.m3top.hi : 1.0;
    }
    if (v.m1proxy) {
      if (v.m1proxy.fog !== undefined) env.tune.fogScale = orig.tune.fogScale * v.m1proxy.fog;
      if (v.m1proxy.col !== undefined) env.tune.fogColorMul = orig.tune.fogColorMul * v.m1proxy.col;
      step = true;
    }
    return step;
  }
  // ── readback pipeline (RGBA8 FBO + quad copy; see mkprobe.py header) ──────────────────────
  const probeRT = new THREE.WebGLRenderTarget(W, H, { type: THREE.UnsignedByteType, depthBuffer: false });
  const quadScene = new THREE.Scene();
  const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quadMat = new THREE.ShaderMaterial({
    uniforms: { tSrc: { value: null } },
    vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }',
    fragmentShader: 'precision highp float; varying vec2 vUv; uniform sampler2D tSrc; void main(){ gl_FragColor = vec4(texture2D(tSrc, vUv).rgb, 1.0); }',
    depthTest: false, depthWrite: false,
  });
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), quadMat);
  quad.frustumCulled = false; quadScene.add(quad);
  const raw = new Uint8Array(N * 4);
  const rgba = new Uint8Array(N * 4);
  const READBACK = __READBACK__;   // 'fbo' (quad copy into RGBA8 RT) or 'screen' (canvas readPixels)
  const glCtx = R.getContext();
  function queueProbe() {
    const comp = post.composer;
    if (READBACK === 'screen') { comp.renderToScreen = true; comp.render(); return; }
    comp.renderToScreen = false;
    comp.render();
    comp.renderToScreen = true;
    quadMat.uniforms.tSrc.value = comp.readBuffer.texture;
    R.setRenderTarget(probeRT);
    R.render(quadScene, quadCam);
    R.setRenderTarget(null);
  }
  function readProbeStats() {
    if (READBACK === 'screen') {
      const comp = post.composer;
      comp.renderToScreen = true;
      comp.render();
      glCtx.bindFramebuffer(glCtx.FRAMEBUFFER, null);
      glCtx.readPixels(0, 0, W, H, glCtx.RGBA, glCtx.UNSIGNED_BYTE, raw);
    } else {
      R.readRenderTargetPixels(probeRT, 0, 0, W, H, raw);
    }
    for (let y = 0; y < H; y++) {
      const s = (H - 1 - y) * W * 4;
      rgba.set(raw.subarray(s, s + W * 4), y * W * 4);
    }
    return computeStats(rgba, W, H, reuse);
  }
  function renderProbe() { queueProbe(); return readProbeStats(); }
  function readFrameStats() {          // read the canvas WITHOUT re-rendering (screen mode)
    glCtx.bindFramebuffer(glCtx.FRAMEBUFFER, null);
    glCtx.readPixels(0, 0, W, H, glCtx.RGBA, glCtx.UNSIGNED_BYTE, raw);
    for (let y = 0; y < H; y++) {
      const s = (H - 1 - y) * W * 4;
      rgba.set(raw.subarray(s, s + W * 4), y * W * 4);
    }
    return computeStats(rgba, W, H, reuse);
  }
  let baseLum = null;
  function diffLum(a, b) {
    let sum = 0, n8 = 0, n24 = 0, maxd = 0, sx = 0, sy = 0, cnt = 0;
    for (let i = 0; i < N; i++) {
      const d = b[i] - a[i]; const ad = d < 0 ? -d : d;
      sum += ad; if (ad >= 8) { n8++; sx += i % W; sy += (i / W) | 0; cnt++; } if (ad >= 24) n24++;
      if (ad > maxd) maxd = ad;
    }
    return { meanAbs: +(sum / N).toFixed(3), pct8: +(100 * n8 / N).toFixed(3), pct24: +(100 * n24 / N).toFixed(3),
      maxAbs: +maxd.toFixed(2), cx: cnt ? +(sx / cnt).toFixed(0) : null, cy: cnt ? +(sy / cnt).toFixed(0) : null };
  }
  // ── fireworks (m4) live injection ─────────────────────────────────────────────────────────
  const FW = __FIREWORKS__;
  let fw = null, fwErr = null, fwTune0 = null;
  const showHooks = __SHOW__;
  // ── variant table / run ───────────────────────────────────────────────────────────────────
  const VAR = __VARIANTS__;
  const VARMAP = {}; for (const v of VAR) VARMAP[v.name] = v;
  const meta = {
    W, H, mgInfo,
    holo: holo.map((h, i) => ({ base: +(+holoBase[i].base).toFixed(3), em: +(+holoBase[i].em).toFixed(3) })),
    orig: { exposure: +(+orig.exposure).toFixed(5), bloomS: +(+orig.bloomS).toFixed(4), bloomT: +(+orig.bloomT).toFixed(4),
      bloomR: +(+orig.bloomR).toFixed(4), vignette: orig.vignette, tune: orig.tune, sky: orig.sky,
      wet: orig.wet, crystalEm: orig.crystalEm, fogDensity: +(+orig.fogDensity).toFixed(6) },
    vis: orig.vis, elapsed0: nav0, showEnabled0, stormF: +(+env.state.stormF).toFixed(4), nightF: +(+env.state.nightF).toFixed(4), duskF: +(+env.state.duskF).toFixed(4),
    fwCounts: null, fwErr: null,
  };
  function mkFwArgs() {
    const live = (r.nightShow && r.nightShow.state) ? r.nightShow.state : null;
    const s = (live && (live.level > 0 || live.t > 0)) ? live : (M14.showState || { level: 1, phase: 3, program: 0, pre: 0, t: 0 });
    return [s.level || 0, s.phase >= 0 ? s.phase / 4 : 0, s.program || 0, 0, s.t || 0];
  }
  const M14 = {
    meta, results: [], nRenders: 0, showState: null,
    get fw() { return fw; },
    rawRender() { queueProbe(); return readProbeStats(); },
    fwProbe() {
      if (!fw) return null;
      return { groupVisible: !!(fw.group && fw.group.visible), meshVisible: !!(fw.mesh && fw.mesh.visible),
        counts: JSON.parse(JSON.stringify(fw.counts || {})),
        probe: (typeof fw.probe === 'function') ? JSON.parse(JSON.stringify(fw.probe())) : null,
        tune: fw.tune ? Object.assign({}, fw.tune) : null,
        children: (fw.group && fw.group.children ? fw.group.children : []).map(c => ({ name: c.name, visible: c.visible,
          tris: c.geometry && c.geometry.index ? c.geometry.index.count / 3 : -1, mat: c.material && c.material.type })),
        show: (r.nightShow && r.nightShow.state) ? Object.assign({}, r.nightShow.state) : null,
        elapsed: r.sol().elapsed };
    },
    async setupShow() {
      if (!showHooks || !showHooks.trigger) return { skipped: true };
      if (FW && FW.enable) {
        try {
          const mod = await import(FW.url);
          const fn = mod.createFireworks || (mod.default && mod.default.createFireworks) || mod.default;
          fw = fn(r.scene(), { pixelRatio: R.getPixelRatio(), anchors: r.megacity().anchors });
          fwTune0 = fw.tune ? Object.assign({}, fw.tune) : null;
          meta.fwCounts = JSON.parse(JSON.stringify(fw.counts || {}));
        } catch (e) { fwErr = String(e && e.message || e); meta.fwErr = fwErr; }
      }
      const ns = r.nightShow;
      if (nsMod && nsMod.setEnabled) nsMod.setEnabled(true);
      ns.trigger(showHooks.program || 'A');
      const dt = 1 / 30;
      const target = showHooks.t !== undefined ? showHooks.t : 23;
      let steps = 0;
      while (steps < Math.ceil((target + 3) / dt) + 60) {
        r.frame(dt); steps++;
        const s = ns.state;
        if (fw) {
          try { fw.setShow(s.level || 0, s.phase >= 0 ? s.phase / 4 : 0, s.program || 0, s.pre > 0 ? Math.max(0, 1 - s.pre / 3) : 0, s.t || 0); } catch (e) { meta.fwErr = String(e && e.message || e); }
          try { fw.update(dt, r.sol().elapsed, r.camera(), env.state); } catch (e) { meta.fwErr = String(e && e.message || e); }
        }
        if (s && typeof s.t === 'number' && s.t >= target - 1e-6) break;
      }
      if (nsMod && nsMod.setEnabled && showHooks.keepEnabled !== false) nsMod.setEnabled(true);
      const stt = ns.state;
      M14.showState = { level: stt.level, phase: stt.phase, program: stt.program, pre: stt.pre, t: stt.t };
      meta.showState = M14.showState;
      if (showHooks.finalLevers) {
        const FL = showHooks.finalLevers;
        const stp = apply(FL);
        if (stp) { r.frame(1 / 30); reapplyPost(FL); }
        if (fw) {
          const fa = mkFwArgs();
          try { fw.setShow(fa[0], fa[1], fa[2], fa[3], fa[4]); } catch (e) {}
          try { fw.update(1 / 30, r.sol().elapsed, r.camera(), env.state); } catch (e) { meta.fwErr = String(e && e.message || e); }
        }
        M14.showState = Object.assign({}, ns.state);
        meta.showState = M14.showState;
      }
      const preWait = showHooks.preWait !== undefined ? showHooks.preWait : 45000;
      if (preWait > 0) {
        try { queueProbe(); } catch (e) { meta.preErr = String(e && e.message || e); }
        await new Promise((res) => setTimeout(res, preWait));
      }
      return { steps, state: ns.state, fw: !!fw, fwErr: meta.fwErr };
    },
    run(names) {
      const out = [];
      for (const nm of names) {
        const v = VARMAP[nm];
        if (!v) { out.push({ name: nm, error: 'unknown variant' }); continue; }
        const t0 = performance.now();
        if (fw && fw.tune && fwTune0) Object.assign(fw.tune, fwTune0);
        const step = apply(v);
        if (step) { r.frame(1 / 30); reapplyPost(v); }
        if (v.fw === false && fw) fw.group.visible = false;
        if (v.fw && fw && (v.fw === 'show' || v.fw.length)) {
          const fa = v.fw === 'show' ? mkFwArgs() : v.fw;
          try { fw.setShow(fa[0], fa[1], fa[2], fa[3], fa[4]); } catch (e) { meta.fwErr = String(e && e.message || e); }
          try { fw.update(1 / 30, r.sol().elapsed, r.camera(), env.state); } catch (e) { meta.fwErr = String(e && e.message || e); }
        }
        if (v.fwTune && fw && fw.tune) { for (const k in v.fwTune) fw.tune[k] = v.fwTune[k]; try { fw.update(1 / 30, r.sol().elapsed, r.camera(), env.state); } catch (e) {} }
        const s = v.readOnly ? readFrameStats() : (v.pre ? readProbeStats() : renderProbe());
        this.nRenders++;
        const row = Object.assign({ name: nm, ms: +(performance.now() - t0).toFixed(0) }, s);
        if (nm === '__base__') { baseLum = new Float32Array(N); baseLum.set(reuse.lum); }
        else if (v.diffBase && baseLum) row.diffVsBase = diffLum(baseLum, reuse.lum);
        if (v.keepBase) { baseLum = new Float32Array(N); baseLum.set(reuse.lum); }
        out.push(row); this.results.push(row);
        resetAll();
        if (v.fw === false && fw) fw.group.visible = true;
        if (step) r.frame(1 / 30);
      }
      return out;
    },
    finish() {
      const FV = __FINAL__;
      const isShow = !!(showHooks && showHooks.trigger);
      if (isShow && showHooks.finalLevers) return { meta, nRenders: this.nRenders, results: this.results, final: null, isShow, kept: true };
      if (!isShow) {
        resetAll();
        if (FV) {
          const step = apply(FV);
          if (step) { r.frame(1 / 30); reapplyPost(FV); }
        } else if (nsMod && nsMod.setEnabled && showEnabled0) nsMod.setEnabled(true);
      } else if (FV) {
        if (fw && fw.tune && fwTune0) Object.assign(fw.tune, fwTune0);
        const step = apply(FV);
        if (step) { r.frame(1 / 30); reapplyPost(FV); }
        if (FV.fw === false && fw) fw.group.visible = false;
        if (FV.fw && fw && (FV.fw === 'show' || FV.fw.length)) {
          const fa = FV.fw === 'show' ? mkFwArgs() : FV.fw;
          try { fw.setShow(fa[0], fa[1], fa[2], fa[3], fa[4]); } catch (e) {}
          try { fw.update(1 / 30, r.sol().elapsed, r.camera(), env.state); } catch (e) {}
        }
        if (FV.fwTune && fw && fw.tune) { for (const k in FV.fwTune) fw.tune[k] = FV.fwTune[k]; try { fw.update(1 / 30, r.sol().elapsed, r.camera(), env.state); } catch (e) {} }
      }
      return { meta, nRenders: this.nRenders, results: this.results, final: FV || null, isShow };
    },
  };
  window.__m14 = M14;
  // Pre-render the baseline frame BEFORE returning: the GPU crunches it while shot10 sleeps
  // --wait=<ms>, so chunk 0 only does the (already finished) readback -> no 120 s eval timeout.
  if (__PRERENDER__ && !(showHooks && showHooks.trigger)) {
    try { queueProbe(); } catch (e) { meta.preErr = String(e && e.message || e); }
  }
  return { ok: true, W, H, elapsed0: nav0, showEnabled0, variants: VAR.length };
})()
"""


def main(argv):
    if len(argv) != 3:
        print(__doc__)
        return 64
    spec_path, out_base = argv[1], argv[2]
    spec = json.load(open(spec_path, encoding="utf-8"))
    core = open(os.path.join(HERE, "stats_core.js"), encoding="utf-8").read()
    core = core.replace("export function computeStats", "function computeStats", 1)
    js = TEMPLATE.replace("/*__STATS_CORE__*/", core)
    js = js.replace("__VARIANTS__", json.dumps(spec.get("variants", []), ensure_ascii=False))
    js = js.replace("__SHOW__", json.dumps(spec.get("show"), ensure_ascii=False))
    js = js.replace("__FIREWORKS__", json.dumps(spec.get("fireworks"), ensure_ascii=False))
    js = js.replace("__M3_BLOCK__", json.dumps(M3_TOP_BLOCK))
    js = js.replace("__SNAP__", str(int(spec.get("snap", 90))))
    js = js.replace("__PRERENDER__", 'true' if spec.get("preRender", True) else 'false')
    js = js.replace("__FINAL__", json.dumps(spec.get("final"), ensure_ascii=False))
    js = js.replace("__READBACK__", json.dumps(spec.get("readback", "fbo")))
    os.makedirs(os.path.dirname(os.path.abspath(out_base)), exist_ok=True)
    setup_path = out_base + "_setup.js"
    open(setup_path, "w", encoding="utf-8").write(js)
    names = [v["name"] for v in spec.get("variants", [])]
    if isinstance(spec.get("chunk"), list):
        by = {v["name"]: v for v in spec["variants"]}
        chunks = [[n for n in grp] for grp in spec["chunk"]]
        covered = set(n for grp in chunks for n in grp)
        assert covered == set(names), ("chunk list mismatch", set(names) - covered)
    else:
        chunk = int(spec.get("chunk", 5))
        first = int(spec.get("chunkFirst", 0))
        chunks = []
        if first > 0:
            chunks.append(names[:first]); rest = names[first:]
        else:
            rest = names
        chunks += [rest[i:i + chunk] for i in range(0, len(rest), chunk)] or [[]]
    argv_files = ["--eval-file=" + os.path.relpath(setup_path, ROOT)]
    if spec.get("show"):
        setup_call = out_base + "_show.js"
        open(setup_call, "w", encoding="utf-8").write("window.__m14.setupShow()")
        argv_files.append("--eval-after-file=" + os.path.relpath(setup_call, ROOT))
    for i, c in enumerate(chunks):
        p = out_base + "_c%d.js" % i
        open(p, "w", encoding="utf-8").write("window.__m14.run(" + json.dumps(c) + ")")
        argv_files.append("--eval-after-file=" + os.path.relpath(p, ROOT))
    fin = out_base + "_finish.js"
    open(fin, "w", encoding="utf-8").write("window.__m14.finish()")
    argv_files.append("--eval-after-file=" + os.path.relpath(fin, ROOT))
    argv = ["<prefix>"] + spec.get("shot_args", []) + argv_files
    json.dump({"spec": os.path.basename(spec_path), "variants": len(names), "chunks": [len(c) for c in chunks],
               "argv": argv}, open(out_base + ".argv.json", "w", encoding="utf-8"), indent=1)
    print(json.dumps({"ok": True, "setup": setup_path, "chunks": [len(c) for c in chunks],
                      "files": len(argv_files), "variants": len(names)}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
