// Stream the two original scores (tools/sound/sol.py). Engine, weather and flight
// are synthesised alongside a small bank of Kenney CC0 radio notifications.
const SFX = {
  good: 'threeTone1', bad: 'lowDown', pep: 'pepSound2', warp: 'highUp',
};
const clamp = v => Number.isFinite(v) ? Math.max(0, Math.min(1, v)) : 0;
const pitch = note => 440 * 2 ** ((note - 69) / 12);
// MIDI note, offset, length, gain. Success and victory quote the score's motif.
const CHIMES = {
  sonar: [[81,0,.34,.125],[88,.085,.325,.075],[81,.37,.47,.044],[88,.46,.54,.032]],
  select: [[71, 0, .102, .073]],
  checkpoint: [[74, 0, .23, .18], [81, .068, .35, .144]],
  sync: [[66, 0, .39, .13], [69, .096, .41, .14], [74, .19, .54, .146]],
  miss: [[59, 0, .27, .17], [52, .119, .36, .164]],
  win: [[54, 0, 1.11, .14], [66, 0, .48, .128], [69, .183, .48, .14],
    [74, .28, .72, .14], [73, .57, .28, .104], [74, .75, 1.12, .168], [78, .75, .84, .084]],
};

function stage(ctx, out, level) {
  const g = ctx.createGain();
  g.gain.value = level;
  g.connect(out);
  return g;
}

function track(ctx, name, out, level) {
  const media = new Audio();
  media.loop = true;
  media.preload = 'auto';
  media.src = './assets/audio/sol-' + name + '.ogg';
  const gain = stage(ctx, out, level);
  ctx.createMediaElementSource(media).connect(gain);
  return { media, gain: gain.gain };
}

// The original radio samples have 85–146 ms of pre-roll. Keep 2 ms of lead
// before the transient so a confirmation lands on its frame without a click.
function trimLead(ctx, buffer) {
  let first = buffer.length;
  for (let i = 0; i < buffer.numberOfChannels; i++) {
    const index = buffer.getChannelData(i).findIndex(x => Math.abs(x) >= .01);
    if (index >= 0) first = Math.min(first, index);
  }
  const skip = first - Math.round(.002 * buffer.sampleRate);
  if (skip <= 0 || first === buffer.length) return buffer;
  const trimmed = ctx.createBuffer(buffer.numberOfChannels, buffer.length - skip, buffer.sampleRate);
  for (let i = 0; i < buffer.numberOfChannels; i++) {
    trimmed.copyToChannel(buffer.getChannelData(i).subarray(skip), i);
  }
  return trimmed;
}

export class GameAudio {
  constructor() {
    this.ready = false;
    this.music = .72;
    this.effects = .85;
    this.recent = new Map();
    this.racing = false;
    this.treadPhase = 0;
    try { this.muted = localStorage.getItem('rsb_muted') === '1'; } catch { this.muted = false; }
  }
  async init() {
    if (this.ready) return this.unlock();
    const AC = window.AudioContext || window.webkitAudioContext;
    const ctx = this.ctx = new AC();
    const comp = ctx.createDynamicsCompressor();
    comp.threshold.value = -11; comp.ratio.value = 4; comp.knee.value = 12;
    comp.attack.value = .006; comp.release.value = .18;
    const limiter = ctx.createDynamicsCompressor();
    limiter.threshold.value = -3; limiter.knee.value = 0; limiter.ratio.value = 20;
    limiter.attack.value = .001; limiter.release.value = .065;
    const output = this.output = ctx.createWaveShaper();
    output.curve = Float32Array.from({ length: 4097 }, (_, i) => {
      const x = i / 2048 - 1;
      return Math.abs(x) <= .57 ? x : Math.sign(x) * (.57 + .20 * Math.tanh((Math.abs(x) - .57) / .20));
    });
    output.oversample = '2x';
    this.master = ctx.createGain(); this.master.gain.value = this.muted ? 0 : .9;
    this.lowpass = ctx.createBiquadFilter(); this.lowpass.type = 'lowpass'; this.lowpass.frequency.value = 20000;
    this.master.connect(comp); comp.connect(limiter); limiter.connect(output); output.connect(ctx.destination);
    this.sfx = stage(ctx, this.master, this.effects);
    this.lowpass.connect(this.sfx);
    this.world = stage(ctx, this.lowpass, 1);
    this.musicBus = stage(ctx, this.master, this.music);
    this.bed = stage(ctx, this.musicBus, 1);
    this.duck = stage(ctx, this.bed, 1);
    this.explore = track(ctx, 'explore', this.duck, .73);
    this.rally = track(ctx, 'race', this.duck, 0);

    this.analyser = ctx.createAnalyser(); this.analyser.fftSize = 128;
    this.freq = new Uint8Array(this.analyser.frequencyBinCount);
    output.connect(this.analyser);

    // pink-ish noise — white noise through the ear is exactly what this project was hated for
    const nb = ctx.createBuffer(1, Math.floor(ctx.sampleRate * 9.71), ctx.sampleRate);
    const d = nb.getChannelData(0);
    let b0 = 0, b1 = 0, b2 = 0;
    for (let i = 0; i < d.length; i++) {
      const w = Math.random() * 2 - 1;
      b0 = 0.997 * b0 + 0.029 * w; b1 = 0.985 * b1 + 0.032 * w; b2 = 0.95 * b2 + 0.048 * w;
      const fade = Math.min(1, Math.min(i, d.length - i - 1) / 96);
      d[i] = (b0 + b1 + b2 + w * 0.05) * 0.22 * fade;
    }
    this.noiseBuf = nb;

    // An open fifth sustains the space if the stream is still buffering.
    this.padG = ctx.createGain(); this.padG.gain.value = 0.025;
    this.padF = ctx.createBiquadFilter(); this.padF.type = 'lowpass'; this.padF.frequency.value = 520; this.padF.Q.value = 0.7;
    this.padF.connect(this.padG); this.padG.connect(this.duck);
    const lfo = ctx.createOscillator(); lfo.frequency.value = 0.045;
    const lfoG = ctx.createGain(); lfoG.gain.value = 260;
    lfo.connect(lfoG); lfoG.connect(this.padF.frequency); lfo.start();
    for (const [fr, lv, det] of [[73.42, .5, 0], [110, .3, 4], [146.83, .24, -5], [220, .14, 3]]) {
      for (const side of [-1, 1]) {
        const o = ctx.createOscillator(); o.type = 'triangle';
        o.frequency.value = fr; o.detune.value = det + side * 5;
        const g = ctx.createGain(); g.gain.value = lv * 0.5;
        o.connect(g); g.connect(this.padF); o.start();
      }
    }

    // engine: two triangles under a soft lowpass — a hum, not a chainsaw
    const g = this.engineG = ctx.createGain(); g.gain.value = 0;
    const f = this.engineF = ctx.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = 260; f.Q.value = 1.2;
    this.o1 = ctx.createOscillator(); this.o1.type = 'triangle'; this.o1.frequency.value = 55;
    this.o2 = ctx.createOscillator(); this.o2.type = 'sine'; this.o2.frequency.value = 27.5;
    const og2 = ctx.createGain(); og2.gain.value = 0.5;
    this.o1.connect(f); this.o2.connect(og2); og2.connect(f); f.connect(g); g.connect(this.world);
    this.o1.start(); this.o2.start();
    // drivetrain layer, heavily tamed
    this.engNoise = ctx.createBufferSource(); this.engNoise.buffer = nb; this.engNoise.loop = true;
    const enf = this.engNoiseF = ctx.createBiquadFilter(); enf.type = 'bandpass'; enf.frequency.value = 300; enf.Q.value = .58;
    this.engNoiseG = ctx.createGain(); this.engNoiseG.gain.value = 0;
    this.engNoise.connect(enf); enf.connect(this.engNoiseG); this.engNoiseG.connect(this.world);
    this.engNoise.start();
    // Inverter whine follows road speed. A separate broad band follows tyre slip.
    this.inverter = ctx.createOscillator(); this.inverter.type = 'triangle';
    this.whine = stage(ctx, this.world, 0);
    this.inverter.connect(this.whine); this.inverter.start();
    this.slip = stage(ctx, this.world, 0);
    const grit = ctx.createBufferSource(); grit.buffer = nb; grit.loop = true; grit.playbackRate.value = 1.137;
    this.gritF = ctx.createBiquadFilter(); this.gritF.type = 'bandpass'; this.gritF.Q.value = .74;
    grit.connect(this.gritF); this.gritF.connect(this.slip); grit.start(0, 3.8);

    // wind / storm — low, hollow, distant
    this.wind = ctx.createBufferSource(); this.wind.buffer = nb; this.wind.loop = true;
    this.windF = ctx.createBiquadFilter(); this.windF.type = 'bandpass'; this.windF.frequency.value = 260; this.windF.Q.value = 0.4;
    this.windG = ctx.createGain(); this.windG.gain.value = 0.012;
    this.wind.connect(this.windF); this.windF.connect(this.windG); this.windG.connect(this.world);
    this.wind.playbackRate.value = .758;
    this.wind.start(0, 6.1);
    // Rail joint noise and the inverter pass overhead together. A single
    // panner follows the carriage, including during a reversing run.
    const pass=this.railP=ctx.createPanner();
    pass.panningModel='HRTF';pass.refDistance=9;pass.rolloffFactor=1.25;
    pass.connect(this.world);
    this.railG=stage(ctx,pass,0);
    this.railTone=ctx.createOscillator();this.railTone.type='triangle';
    this.railTone.connect(this.railG);this.railTone.start();
    const railNoise=ctx.createBufferSource();railNoise.buffer=nb;railNoise.loop=true;
    this.railF=ctx.createBiquadFilter();this.railF.type='bandpass';this.railF.Q.value=.86;
    this.railAir=stage(ctx,pass,0);
    railNoise.connect(this.railF);this.railF.connect(this.railAir);railNoise.start(0,4.47);

    // leak — a soft steam sigh, not a 3.8 kHz needle
    this.hiss = ctx.createBufferSource(); this.hiss.buffer = nb; this.hiss.loop = true;
    const hf = ctx.createBiquadFilter(); hf.type = 'bandpass'; hf.frequency.value = 900; hf.Q.value = 0.9;
    this.hissG = ctx.createGain(); this.hissG.gain.value = 0;
    this.hissP = ctx.createPanner(); this.hissP.panningModel = 'HRTF'; this.hissP.distanceModel = 'inverse'; this.hissP.refDistance = 20;
    this.hiss.connect(hf); hf.connect(this.hissG); this.hissG.connect(this.hissP); this.hissP.connect(this.world);
    this.hiss.playbackRate.value = 1.423;
    this.hiss.start(0, 1.3);

    // launch rumble (positional at pad)
    this.rumble = ctx.createBufferSource(); this.rumble.buffer = nb; this.rumble.loop = true;
    const rf = this.rumbleF = ctx.createBiquadFilter(); rf.type = 'lowpass'; rf.frequency.value = 120; rf.Q.value = 0.4;
    this.rumbleG = ctx.createGain(); this.rumbleG.gain.value = 0;
    this.rumbleP = ctx.createPanner(); this.rumbleP.panningModel = 'HRTF'; this.rumbleP.distanceModel = 'inverse'; this.rumbleP.refDistance = 60;
    this.rumble.connect(rf); rf.connect(this.rumbleG); this.rumbleG.connect(this.rumbleP); this.rumbleP.connect(this.world);
    this.rumble.start(0, 2.9);
    this.rumbleTone = ctx.createOscillator(); this.rumbleTone.type = 'sine'; this.rumbleTone.frequency.value = 38;
    this.rumbleToneG = ctx.createGain(); this.rumbleToneG.gain.value = 0;
    this.rumbleTone.connect(this.rumbleToneG); this.rumbleToneG.connect(this.rumbleP); this.rumbleTone.start();

    // Unlock both streams in the same input event. A denied start retries on
    // the next press. Never hold the start button waiting for sample decoding.
    this.buffers = {};
    this.ready = true;
    const resume = () => this.unlock();
    window.addEventListener('pointerdown', resume);
    window.addEventListener('keydown', resume);
    this.unlock();
    this.bank = Promise.allSettled(Object.entries(SFX).map(async ([key, file]) => {
      const res = await fetch(`./assets/audio/${file}.ogg`);
      if (res.ok) this.buffers[key] = trimLead(ctx, await ctx.decodeAudioData(await res.arrayBuffer()));
    }));
  }
  unlock() {
    if (!this.ready) return;
    if (this.ctx.state === 'suspended') this.ctx.resume().catch(() => {});
    for (const { media } of [this.explore, this.rally]) {
      if (media.paused && !media.error) media.play().catch(() => {});
    }
  }
  setMix(music, effects) {
    this.music = clamp(music); this.effects = clamp(effects);
    if (!this.ready) return;
    const time = this.ctx.currentTime;
    this.musicBus.gain.setTargetAtTime(this.music, time, .025);
    this.sfx.gain.setTargetAtTime(this.effects, time, .025);
  }
  syncFilm(f) {
    if (!this.ready) return false;
    if (f && !this.film) {
      const build=(part,out)=>{
        const media=new Audio('./audio/flight-'+part+'.ogg');
        media.preload='auto';
        const gain=stage(this.ctx,out,0);
        this.ctx.createMediaElementSource(media).connect(gain);
        return {media,gain:gain.gain};
      };
      this.film=[build('music',this.musicBus),build('effects',this.sfx)];
    }
    const on=!!f && !f.realtime && !f.fast && !f.done && !this.film.some(q=>q.media.error);
    const now=this.ctx.currentTime;
    const switched=on!==this.playFilm;
    if(switched){
      this.playFilm=on;
      this.bed.gain.setTargetAtTime(on?0:1,now,.05);
      this.world.gain.setTargetAtTime(on?0:1,now,.04);
      for(const {media,gain} of this.film||[]){
        gain.setTargetAtTime(on?.8:0,now,.036);
        if(!on)media.pause();
      }
    }
    if(on)for(const stem of this.film){
      const {media}=stem;
      const slip=Math.abs(media.currentTime-f.clock);
      // Seeking a compressed stream briefly puts it in HAVE_METADATA. Give
      // the decoder enough time to reach the requested keyframe before
      // applying a smaller clock correction.
      if(switched||slip>1||(!media.seeking&&media.readyState>=2&&slip>.10&&now-stem.seekAt>.4)){
        media.currentTime=f.clock;stem.seekAt=now;
      }
      if(media.paused&&!media.ended)media.play().catch(()=>{});
    }
    return on;
  }
  setPaused(paused) {
    if (!this.ready) return;
    const time = this.ctx.currentTime;
    if(this.playFilm){
      if(paused)for(const {media} of this.film)media.pause();
      return;
    }
    this.world.gain.setTargetAtTime(paused ? 0 : 1, time, .060);
    this.bed.gain.setTargetAtTime(paused ? .42 : 1, time, .12);
  }
  _score(race) {
    if (this.racing === race) return;
    this.racing = race;
    const t = this.ctx.currentTime;
    if (race && this.rally.media.readyState >= 1) this.rally.media.currentTime = 0;
    this.explore.gain.setTargetAtTime(race ? 0 : .73, t, race ? .16 : .44);
    this.rally.gain.setTargetAtTime(race ? .85 : 0, t, race ? .095 : .21);
  }
  _setP(p, x, y, z) {
    if (p.positionX) { const t = this.ctx.currentTime; p.positionX.setTargetAtTime(x, t, 0.05); p.positionY.setTargetAtTime(y, t, 0.05); p.positionZ.setTargetAtTime(z, t, 0.05); }
    else p.setPosition(x, y, z);
  }
  play(name, vol = 0.4, rate = 1) {
    if (!this.ready) return;
    const buf = this.buffers[name];
    if (!buf) {
      this._chime(name === 'bad' ? 57 : 74, 0, .28, clamp(vol) * .32);
      return;
    }
    const s = this.ctx.createBufferSource(); s.buffer = buf; s.playbackRate.value = rate;
    const g = this.ctx.createGain(); g.gain.value = clamp(vol);
    s.connect(g); g.connect(this.sfx); s.start();
  }
  update(dt, { speed01, rpm, power, stormF, windLoad, windGust, nightF, camPos, camFwd, roverPos,
    leakActive, launchIntensity, launchThrust, launchAlt, launchProx, padPos, blast, surfaceType,
    train, truck=false, boost = 0, brake = 0, race = false, drift = false, impact = 0 }) {
    if (!this.ready) return;
    const t = this.ctx.currentTime, L = this.ctx.listener;
    this._score(Boolean(race));
    speed01 = clamp(speed01); rpm = clamp(rpm); power = clamp(power);
    boost = clamp(Number(boost)); brake = clamp(Number(brake));
    nightF = clamp(nightF); stormF = clamp(stormF);
    if (L.positionX) {
      L.positionX.setTargetAtTime(camPos.x, t, 0.02); L.positionY.setTargetAtTime(camPos.y, t, 0.02); L.positionZ.setTargetAtTime(camPos.z, t, 0.02);
      L.forwardX.setTargetAtTime(camFwd.x, t, 0.03); L.forwardY.setTargetAtTime(camFwd.y, t, 0.03); L.forwardZ.setTargetAtTime(camFwd.z, t, 0.03);
      L.upX.setTargetAtTime(0, t, 0.03); L.upY.setTargetAtTime(1, t, 0.03); L.upZ.setTargetAtTime(0, t, 0.03);
    } else if (L.setPosition) {
      L.setPosition(camPos.x, camPos.y, camPos.z);
      L.setOrientation(camFwd.x, camFwd.y, camFwd.z, 0, 1, 0);
    }
    if(train){
      const dz=train.z-camPos.z;
      const range=Math.max(.01,Math.hypot(dz,train.x-camPos.x,train.y-camPos.y));
      const pitch=1-train.vz*dz/(245*range);
      const speed=clamp(Math.abs(train.vz)/14);
      const near=clamp((58-range)/36)*speed;
      this._setP(this.railP,train.x,train.y,train.z);
      this.railTone.frequency.setTargetAtTime((78+70*speed)*pitch,t,.07);
      this.railF.frequency.setTargetAtTime((177+255*near)*pitch,t,.09);
      this.railG.gain.setTargetAtTime(.051*near,t,.08);
      this.railAir.gain.setTargetAtTime(.65*near*(.91+.09*Math.cos(2.2*train.z)),t,.07);
    }else{
      this.railG.gain.setTargetAtTime(0,t,.06);
      this.railAir.gain.setTargetAtTime(0,t,.06);
    }
    const e = (truck?35:43) + 14 * rpm + (truck?60:76) * speed01 + 19 * boost;
    this.o1.frequency.setTargetAtTime(e, t, .073);
    this.o2.frequency.setTargetAtTime(.5 * e, t, .078);
    this.engineF.frequency.setTargetAtTime(150 + rpm * 320 + speed01 * 220 + boost * 120, t, .1);
    this.engineG.gain.setTargetAtTime(.019 + power * .071 + speed01 * .04 + boost * .039, t, .09);
    this.whine.gain.setTargetAtTime(.018 * power + .013 * speed01 + .031 * boost, t, .064);
    this.inverter.frequency.setTargetAtTime((truck?147:124) + (truck?336:266) * speed01 + 96 * boost + power * 11, t, .084);
    const slip = Math.min(speed01 * 3, 1) * (drift ? 1 : brake * .6);
    this.slip.gain.setTargetAtTime(.26 * slip + .17 * boost, t, .051);
    this.gritF.frequency.setTargetAtTime(620 + 780 * speed01 + 430 * boost, t, .08);
    const sand = surfaceType === 'sand', rock = surfaceType === 'rock';
    this.treadPhase = (this.treadPhase + dt * speed01 * 47) % (Math.PI * 2);
    const grit = .88 + .12 * Math.sin(this.treadPhase);
    this.engNoise.playbackRate.setTargetAtTime(.69 + .91 * speed01, t, .08);
    this.engNoiseF.frequency.setTargetAtTime((sand ? 188 : rock ? 498 : 270) + 370 * speed01, t, .14);
    this.engNoiseG.gain.setTargetAtTime(speed01 * (sand ? .41 : rock ? .49 : .32) * grit + boost * .24, t, .12);
    // The solver reports contact speed in m/s. Ignore resting contacts and
    // collapse consecutive substeps on one obstacle into a single response.
    if (impact > 2 && this._allow('impact', .16)) {
      const scale = .18 + .82 * clamp((impact - 2) / 14);
      const pitch = 134 + Math.random() * 30;
      this._sub({ f0: pitch, f1: 49, dur: .46, vol: .39 * scale, attack: .006 });
      this._burst({ f0: 2250, f1: 280, dur: .32, vol: 2.1 * scale, attack: .004 });
      this._burst({ at: .053, type: 'bandpass', f0: sand ? 480 : 1420, f1: 313, q: 1.72,
        dur: .37, vol: 1.16 * scale, attack: .007 });
    }
    const soundtrack = this.racing ? this.rally : this.explore;
    const fallback = soundtrack.media.readyState < 2 || soundtrack.media.paused;
    this.padG.gain.setTargetAtTime(fallback ? .095 : .008 + .01 * nightF, t, .43);
    this.duck.gain.setTargetAtTime(1 - .34 * stormF - .38 * clamp(launchIntensity) - .09 * boost, t, .29);
    // Wind pressure, not weather mood. `windLoad` arrives as the dynamic pressure of the air at the
    // rover — (v/26)² with up to +33 % when dust is standing on it — so the roar climbs through
    // `watch` (nine m/s of air, clean sky, zero dust), and that is the warning you hear before the
    // wall is on top of you. A dust-scaled driver could only ever say "dust is here", one second too
    // late; the reading that pinned the old one is tools/logs/storm-audio-2026-09-29-005906.raw A5.
    const wLoad = windLoad || 0, wGust = windGust || 0;
    const breathe = 0.72 + 0.28 * Math.sin(t * 1.31) + 0.16 * Math.sin(t * 0.53 + 1.7);
    this.windG.gain.setTargetAtTime(.062 + wLoad * (.37 + .45 * wGust) * breathe + nightF * .05 + speed01 * .16, t, .25);
    // Pressure sets the register (a deeper roar as the front arrives); the gust swings the band
    // up and down around it, which is the swoop a gust makes as it passes the mast.
    this.windF.frequency.setTargetAtTime(200 + wLoad * 190 + wGust * Math.sin(t * 0.83) * 150, t, 0.4);
    this.windF.Q.setTargetAtTime(0.4 + wLoad * 0.5, t, 0.5);
    this.lowpass.frequency.setTargetAtTime(20000 - stormF * 9000, t, 0.35);   // muffled during storm
    // The dust-off lance shares the leak's noise voice: both are gas under pressure through a
    // nozzle, and a second generator for a three-second action is not a cost this scene should
    // carry. The panner follows whichever of the two is actually sounding, so the hiss you hear
    // from the cab is the one coming off the vehicle and not from the tank farm.
    const b = blast || 0;
    this.hissG.gain.setTargetAtTime((leakActive ? .25 : 0) + b * .42, t, b ? .06 : .4);
    if (b && roverPos) this._setP(this.hissP, roverPos.x, roverPos.y + 0.5, roverPos.z);
    else if (leakActive && this.leakPos) this._setP(this.hissP, this.leakPos.x, this.leakPos.y, this.leakPos.z);
    if (padPos) this._setP(this.rumbleP, padPos.x, padPos.y + 6, padPos.z);
    // The rumble is not one drone turned up and down. Two separate things move it: how many bells
    // are actually burning, and how much air is left between the vehicle and the deck. Sixteen at
    // the pad and three on the upper stage are not the same sound, and by two kilometres up the
    // top of the band has been absorbed on the way down, so what reaches you is a lower, thinner
    // version of the same roar. Gain alone could only ever give the pad sound at another volume —
    // which is what the launch used to be, right up to the moment it went silent.
    const li = launchIntensity || 0;
    const thr = launchThrust === undefined ? 1 : launchThrust;
    // Mars' scale height is ~11 km, so a literal density ratio would still read 0.8 at SECO and buy
    // nothing the ear can follow. This is the same curve with the exponent the scene needs.
    const air = 1 / (1 + (launchAlt || 0) / 700);
    this._launchProx = launchProx === undefined ? 1 : launchProx;
    this._launchAlt = launchAlt || 0;
    // More dramatic launch rumble with deeper sub-bass
    this.rumbleG.gain.setTargetAtTime(li * 0.95 * (0.26 + 0.74 * air), t, 0.1);
    this.rumbleToneG.gain.setTargetAtTime(li * .29 * (.6 + .4 * air), t, .1);
    this.rumbleF.frequency.setTargetAtTime(58 + thr * 196 * (0.34 + 0.66 * air), t, 0.25);
    this.rumbleTone.frequency.setTargetAtTime(30 + thr * 17 * (0.5 + 0.5 * air), t, 0.4);
  }
  // One-shot shaped noise: pink buffer through a filter that travels, under a gain that attacks and
  // falls away. Every launch beat below is built from this and `_sub`, because a Kenney UI pip has
  // nothing to say about 16 engines lighting.
  _burst({ at = 0, dur = 0.5, f0 = 200, f1 = f0, q = 0.7, type = 'lowpass', vol = 0.3, attack = 0.012, rate = 1 }) {
    if (!this.ready) return;
    const ctx = this.ctx, t0 = ctx.currentTime + at;
    const s = ctx.createBufferSource(); s.buffer = this.noiseBuf; s.loop = true;
    s.playbackRate.value = rate * (0.86 + Math.random() * 0.28);
    const f = ctx.createBiquadFilter(); f.type = type; f.Q.value = q;
    f.frequency.setValueAtTime(Math.max(20, f0), t0);
    f.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t0 + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(vol, t0 + attack);
    g.gain.exponentialRampToValueAtTime(0.0005, t0 + dur);
    s.connect(f); f.connect(g); g.connect(this.world);
    s.start(t0); s.stop(t0 + dur + 0.05);
  }
  _sub({ at = 0, dur = 1.2, f0 = 26, f1 = f0, vol = 0.3, attack = 0.05 }) {
    if (!this.ready) return;
    const ctx = this.ctx, t0 = ctx.currentTime + at;
    const o = ctx.createOscillator(); o.type = 'sine';
    o.frequency.setValueAtTime(f0, t0);
    o.frequency.exponentialRampToValueAtTime(Math.max(8, f1), t0 + dur);
    const g = ctx.createGain();
    g.gain.setValueAtTime(0.0001, t0);
    g.gain.linearRampToValueAtTime(vol, t0 + attack);
    g.gain.exponentialRampToValueAtTime(0.0005, t0 + dur);
    o.connect(g); g.connect(this.world);
    o.start(t0); o.stop(t0 + dur + 0.05);
  }
  // The event sounds of a flight. Distance from the pad dims them, and so does the vehicle's own
  // altitude — the same air-thinning term the rumble uses, because a bang two kilometres up is not
  // the bang that happens at your feet. Neither ever gates the sound off: on Mars the ground carries
  // that far, and a silent staging would read as a missing feature, not as physics.
  // `alt` overrides the blended height for a beat that belongs to one specific vehicle; see the call
  // site, where SECO passes the ship's altitude because the blend is weighted by thrust.
  launchEvent(kind = 'ignition', alt) {
    if (!this.ready) return;
    this._lastEvent = kind;
    const prox = this._launchProx === undefined ? 1 : this._launchProx;
    const h = (alt === undefined ? this._launchAlt : alt) || 0;
    const air = 1 / (1 + h / 700);
    this._lastEventAlt = h;
    const vp = 0.28 + 0.72 * prox;
    const v = vp * (0.42 + 0.58 * air);
    if (kind === 'ignition') {
      // Chamber pressure coming up: the band opens from nothing over the hold-down, and the sub
      // climbs as the turbopumps get their breath. Deliberately no transient snap — the stack is
      // still clamped, so this is a swell, not a bang.
      this._burst({ dur: 2.4, f0: 70, f1: 430, q: 0.6, vol: 0.30 * v, attack: 0.5 });
      this._sub({ dur: 2.2, f0: 21, f1: 44, vol: 0.30 * v, attack: 0.55 });
    } else if (kind === 'liftoff') {
      // The boom is the stack clearing the tower and the trench letting go: energy falling away in
      // frequency while the level still rises, which is how a shock front reads at a distance.
      this._burst({ dur: 2.0, f0: 520, f1: 110, q: 0.5, vol: 0.34 * v, attack: 0.06 });
      this._sub({ dur: 2.6, f0: 46, f1: 24, vol: 0.34 * v, attack: 0.08 });
    } else if (kind === 'staging') {
      // Hot staging, so the upper stage is *already* burning — it lit 2.4 mission seconds ago and
      // `shipignition` said so. What the seam gives you is the pyro and the two vehicles pushing
      // apart, then the bottle of gas between them venting into the wake.
      this._burst({ dur: 0.13, f0: 2400, f1: 900, q: 2.6, type: 'bandpass', vol: 0.20 * v, attack: 0.003 });
      this._sub({ at: 0.05, dur: 0.7, f0: 88, f1: 30, vol: 0.26 * v, attack: 0.01 });
      this._burst({ at: 0.3, dur: 1.1, f0: 900, f1: 180, q: 0.9, vol: 0.11 * v, attack: 0.08 });
    } else if (kind === 'meco') {
      // Sixteen bells letting go at once. Same shape as SECO but twice the chamber still in the
      // drop, and it lands a beat and a half before the seam blows — the two must not be the same sound.
      this._sub({ dur: 1.1, f0: 52, f1: 17, vol: 0.30 * v, attack: 0.02 });
      this._burst({ dur: 0.9, f0: 420, f1: 70, q: 0.5, vol: 0.20 * v, attack: 0.02 });
    } else if (kind === 'relight') {
      // Three bells, not sixteen — and by the time the booster does this it is falling, so the
      // start-up has to be audibly smaller than the ignition it echoes.
      this._burst({ dur: 1.4, f0: 110, f1: 460, q: 0.7, vol: 0.20 * v, attack: 0.22 });
    } else if (kind === 'seco') {
      // The engine stops pushing, so the air stops being worked. A glide down in register under a
      // short decay — and then nothing, which is the point: above the weather there is no second
      // sound to arrive.
      this._sub({ dur: 1.5, f0: 42, f1: 15, vol: 0.24 * v, attack: 0.02 });
      this._burst({ dur: 1.2, f0: 300, f1: 60, q: 0.5, vol: 0.16 * v, attack: 0.02 });
    } else if (kind === 'landing') {
      // Deliberately scaled by proximity alone. The blended height reads the ship's at this moment —
      // the booster has flamed out, so nothing is left to weight it down, and the flight logged
      // `alt` 8671 m for a touchdown twenty metres from the listener. Thinning by that would mute the
      // one beat that happens at your feet.
      this._burst({ dur: 0.45, f0: 2600, f1: 420, q: 1.4, type: 'bandpass', vol: 0.12 * vp, attack: 0.008 });
      this._sub({ dur: 1.0, f0: 34, f1: 13, vol: 0.20 * vp, attack: 0.035 });
      this._burst({ at: 0.1, dur: 1.7, f0: 300, f1: 85, q: 0.5, vol: 0.09 * vp, attack: 0.1 });
    }
  }
  _allow(name, gap) {
    const t = this.ctx.currentTime;
    if (t - (this.recent.get(name) ?? -1) < gap) return false;
    this.recent.set(name, t);
    return true;
  }
  radio(kind = 'beep') {
    if (!this.ready || !this._allow('radio', .16)) return;
    this.play(kind === 'beep' ? 'pep' : kind, kind === 'beep' ? .18 : .245, .96 + .08 * Math.random());
  }
  level() {
    if (!this.ready) return 0;
    this.analyser.getByteFrequencyData(this.freq);
    let s = 0; for (let i = 0; i < 24; i++) s += this.freq[i];
    return s / (24 * 255);
  }
  _chime(note, delay, duration, level) {
    const ctx = this.ctx, start = ctx.currentTime + delay;
    for (const [ratio, vol, tail] of [[1, level, duration], [2.006, level * .2, duration * .46]]) {
      const o = ctx.createOscillator();
      o.frequency.value = pitch(note) * ratio;
      const g = stage(ctx, this.sfx, 0);
      g.gain.setValueAtTime(0, start);
      g.gain.linearRampToValueAtTime(vol, start + .005);
      g.gain.exponentialRampToValueAtTime(.0001, start + tail);
      o.connect(g); o.start(start); o.stop(start + tail + .01);
    }
  }
  cue(name = 0) {
    // The title's settings and field guide can be opened before starting a
    // drive. Build the graph in that click too, while user activation is live.
    if (!this.ready && name === 'select') this.init().catch(() => {});
    if (!this.ready) return;
    if (Number.isFinite(name)) {
      this._chime(78, Math.max(name, 0), .221, .13);
      return;
    }
    if (name === 'boost') {
      if (!this._allow('boost', .29)) return;
      this._burst({ type: 'bandpass', f0: 376, f1: 2340, q: .56, vol: 1.71, attack: .046, dur: .81 });
      this._sub({ f0: 71, f1: 227, dur: .49, vol: .193, attack: .046 });
      return;
    }
    if (!Object.hasOwn(CHIMES, name) || !this._allow(name, name === 'select' ? .048 : .115)) return;
    for (const voice of CHIMES[name]) this._chime(...voice);
    if (name !== 'select') this.recent.set('radio', this.ctx.currentTime);
    if (name === 'sync' || name === 'win') {
      this._burst({ type: 'bandpass', f0: 887, f1: 218, vol: .77, attack: .02, dur: .57 });
      this._sub({ f0: 139, f1: 73.42, vol: .133, attack: .012, dur: .76 });
    }
  }
  setMuted(m) {
    this.muted = m;
    if (this.master) this.master.gain.setTargetAtTime(m ? 0 : 0.9, this.ctx.currentTime, 0.05);
    try { localStorage.setItem('rsb_muted', m ? '1' : '0'); } catch { /* private mode */ }
  }
}
