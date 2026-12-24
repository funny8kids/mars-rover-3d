// maxPixels caps the *framebuffer* area, not the device ratio: a 1.5 ratio on a small window and
// on a 4K display differ by four times in cost, and it is the area that decides the frame time.
// Two tiers, because that is the only question a player can actually answer about their machine:
// "make it run" or "make it look like Mars". The four-way ladder was a guess between four options
// nobody could tell apart, and the auto-degrade below still works inside either tier — it solves
// for pixels via renderCap, so it never needs a third button.
// `shadowBig`/`shadowTall`/`shadowNear` are the shadow-caster budget (src/world/shadow_budget.js):
// a prop is only worth a depth-map draw if it is fat (world radius ≥ `big` m) or TALL (world height
// ≥ `shadowTall` m), and otherwise only within `shadowNear` m of the lens. Height is in there because
// shadow length comes from height, not girth: a street lamp measures 6.3 m tall but only 3.65 m of
// bounding sphere, so a radius-only rule cut the one prop whose 18 m dawn shadow is the most legible
// stripe on the pavement. The hi numbers are measured with `node tools/cdp-frame-cost.mjs <url> 9334
// shadow -94 -34 90` (pinned sun el=18°, 1920×1080, live frame loop): 47.1 fps / 2 265 draws with no
// budget → 53.4 / 1 673 with it, against a 62.6 fps shadow-off ceiling. The height clause itself costs
// 194 depth draws and reads as −1.1 fps, which is inside that arm's own round-to-round spread.
// std cuts harder because its 1 024² map makes each surviving draw cheaper already — measured on the
// same ruler: 47.2 fps / 1 235 depth draws with no budget → 55.2 / 286 with std's own numbers, against
// a 62.2 fps shadow-off ceiling. Its tall=6 is not a rounding of hi's 3.5: the lamp post bodies are
// 6.32 m, so 6 keeps exactly those stripes for 51 extra casters and 53 depth draws (−0.7 fps).
export const QUALITIES = {
  std: { label:'标准',  pixelRatio:1.0,  maxPixels:1.6e6, shadow:1024, shadowBig:6, shadowTall:6, shadowNear:25, particles:0.70, ssao:true, bloom:true, bloomStrength:0.4, godrays:true, envUpdateHz:2.0, stormParticles:2400 },
  hi:  { label:'高质量', pixelRatio:1.5, maxPixels:3.0e6, shadow:2048, shadowBig:4, shadowTall:3.0, shadowNear:40, particles:1.20, ssao:true, bloom:true, bloomStrength:0.48, godrays:true, envUpdateHz:1.5, stormParticles:5000 },
  ultra: { label:'极致', pixelRatio:1.75, maxPixels:4.5e6, shadow:4096, shadowBig:2, shadowTall:2.0, shadowNear:50, particles:1.60, ssao:true, bloom:true, bloomStrength:0.55, godrays:true, envUpdateHz:1.0, stormParticles:8000 },
};

// Compact art-diorama layout (metres). +X east, +Z south.
// The districts no longer sit where each one looked good on its own: every district owns a cell of
// a 3x3 lattice of 60 m blocks, with two avenues and two streets crossing between them (the rules
// live in src/world/plan.js). Cell centres are x,z ∈ {-60, 0, 60} and the street centrelines sit at
// ±30, so two districts can no longer grow into each other the way the old five spokes radiating
// from one hub did — industry and habitat used to lean on the same ground and their props merged
// into one pile of overlapping collision discs.
export const ISLAND = { radius: 246, rim: 260 };   // flat playfield, then a raised crater-rim wall

// The playfield's edge. One circle, three consumers: the collider ring props.js lays down, the dust
// veil rim_veil.js draws on it, and the line the rescue refuses to park a rover past.
//
// `discR` is where the barrier's discs are strung and `disc` how far each reaches; `face` is the
// radius a rover's *skin* meets, since physics.js pads every collider by the body's own half-width
// (1.6 m) — the padded body centre therefore stops at face − 1.6. The veil is drawn on `face`
// rather than on `discR` so that what a player sees is exactly where they stop.
const RIM_DISC_R = 243.6, RIM_DISC = 3.6;
export const RIM = {
  discR: RIM_DISC_R, disc: RIM_DISC,
  face: RIM_DISC_R - RIM_DISC,      // 240.0
  arc: 5.4,                         // metres of ring between two barrier discs
  // Metres of dust veil the boundary shows above its own ground line. Measured down from 19: a sheet
  // that tall covers the dunes and the crater wall behind it, and a boundary that hides the horizon is
  // a wall no matter what texture it wears. The visible crest is lower again — rim_veil.js fades its
  // alpha out at about three quarters of this.
  tall: 8.5,
};

export const ZONES = {
  // the core is a pedestrian plaza: the street grid rings it at ±30 and no road crosses it
  hub:       { name:'中央广场',   pos:[   0,   0],  radius:22, padHeight:0.6, teleport:true },
  // launch takes the south-west corner — the only district that needs real standoff from people
  launch:    { name:'星舰发射台', pos:[ -60, -60],  radius:26, padHeight:0.6, teleport:true },
  habitat:   { name:'生活舱区',   pos:[ -60,  60],  radius:22, padHeight:0.5, teleport:true },
  industry:  { name:'工厂储罐区', pos:[  60,  60],  radius:22, padHeight:0.5, teleport:true },
  comms:     { name:'通讯阵列',   pos:[  60, -60],  radius:20, padHeight:0.5, teleport:true },
  science:   { name:'晶体科研区', pos:[   0,  60],  radius:20, padHeight:0.4, teleport:true },
  // motor pool: the crew rover and the walker, straight ahead of the spawn point
  motor:     { name:'车辆整备场', pos:[   0, -60],  radius:20, padHeight:0.5, teleport:true },
  // single-purpose sites, each set back off a frontage rather than dropped in a gap
  watch:     { name:'发射观礼台', pos:[ -16, -17],  radius:11, padHeight:0.5 },
  night:     { name:'夜空观赏丘', pos:[  60,   0],  radius:18, padHeight:0.4 },
  storm:     { name:'残骸场',     pos:[ -60,   0],  radius:22 },
  roadster:  { name:'隐藏彩蛋',   pos:[ 100,  -8],  radius:12 },
  wild:      { name:'野外',       pos:[   0,   0],  radius:246 },
};

export const START = { pos:[-22, -33.6, 0.6], heading: -Math.PI/2 };   // south of the gate, facing the plaza
export const SHIP_POS = [-60, -60];
export const LEAK_POS = [86, 44];
// A 210 m central patch at the original pitch with a 180 m apron on each side.
export const TERRAIN = { size: 570, seg: 364, core: 98, step: 15/14 };
