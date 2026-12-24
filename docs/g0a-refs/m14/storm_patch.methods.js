// B3 · S-02 P-STORM — proposed methods for src/world/storm.js (1.4.0 candidate fe0115e)
// Anchors are line numbers in the unmodified file; see storm_patch.diff for exact edits.

// storm.js:95-104  ── arm(lead, heading): deterministic bearing for slice/QA ──
  arm(lead = 100, heading = null) {
    this.enabled = true; this.pinned = false; this.scheduled = true;
    // P-STORM: a finite heading pins the wind axis for slice/QA; null keeps the 1.4 dice.
    this.pendingHeading = Number.isFinite(heading) ? heading : null;
    if (Number.isFinite(this.pendingHeading) && this.phase === 'calm') {
      this.heading = this.targetHeading = this.h0 = this.pendingHeading; this.veer = 0;
      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    }
    // A beat that lands while a slab is still crossing queues behind that slab.
    if (this.phase !== 'calm') { this.pendingLead = lead; return this; }
    this.pendingLead = 0;
    this.phase = 'calm'; this.t = 0;
    this.hold = Math.max(4, lead - HOLD.watch);
    return this;
  }

// storm.js:219-224  ── _startEvent consumes the pending bearing where the dice roll was ──
  _startEvent() {
    const fixed = this.pendingHeading; this.pendingHeading = null;
    this.targetHeading = this.heading = Number.isFinite(fixed) ? fixed : Math.random() * Math.PI * 2;
    this.h0 = this.heading; this.veer = 0;
    this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    this.edge = -SPAWN; this.trail = -SPAWN - SLAB_TAIL;
  }

// storm.js:305-308  ── advance(): calm veer freeze while a finite heading is pending ──
    if (!(this.phase === 'calm' && Number.isFinite(this.pendingHeading))) {
      this.veer += dt;
      this.targetHeading = this.h0 + Math.sin(this.veer * 0.045) * 0.35 + Math.sin(this.veer * 0.013) * 0.2;
      this.heading = damp(this.heading, this.targetHeading, 0.4, dt);
      this.wx = Math.cos(this.heading); this.wz = Math.sin(this.heading);
    }

// storm.js:289  ── aftermath: queued beat keeps its heading across the re-arm ──
          if (this.pendingLead) { const lead = this.pendingLead, hd = this.pendingHeading; this.pendingLead = 0; this.arm(lead, hd); }

// storm.js:108-118, 209-212  ── hygiene: holdSky/freeSky/force clear pendingHeading ──
  holdSky() { ... this.pendingLead = 0; this.pendingHeading = null; ... }
  freeSky() { ... this.scheduled = false; this.pendingLead = 0; this.pendingHeading = null; ... }
  force(phase) { this.pendingHeading = null; this.phase = phase; this.t = 0; ... }

// storm.js:363 (before `get state`)  ── veer-aware impactIn ──
  _headingAt(v) {
    const k = 0.4; let h = this.h0;
    for (const [A, w] of [[0.35, 0.045], [0.2, 0.013]]) {
      const den = k * k + w * w;
      h += A * (k * k * Math.sin(w * v) - k * w * Math.cos(w * v) + k * w * Math.exp(-k * v)) / den;
    }
    return h;
  }
  _alongAt(x, z, v) { const h = this._headingAt(v); return x * Math.cos(h) + z * Math.sin(h); }
  impactIn(x, z) {
    if (this.phase === 'calm') {
      if (!this.scheduled || !Number.isFinite(this.hold)) return -1;
      const toWatch = Math.max(0, this.hold - this.t);
      let tw = HOLD.watch + Math.max(0, this._alongAt(x, z, HOLD.watch) + FACE_AT_LAUNCH) / LEAD_SPEED;
      for (let i = 0; i < 6; i++) {
        const v = Math.min(tw, HOLD.watch);
        const a = this._alongAt(x, z, v);
        tw = a <= -SPAWN + WATCH_CREEP * v + BAND
          ? Math.max(0, (a - (-SPAWN + BAND)) / WATCH_CREEP)
          : HOLD.watch + (this._alongAt(x, z, tw) + FACE_AT_LAUNCH) / LEAD_SPEED;
      }
      return toWatch + Math.max(0, tw);
    }
    if (this.phase === 'watch' || this.phase === 'front' || this.phase === 'peak') {
      const rem = this.phase === 'watch' ? Math.max(0, HOLD.watch - this.t) : 0;
      const edgeNow = this.edge, v0 = this.veer, eL = -FACE_AT_LAUNCH - BAND;
      let tau = Math.max(0, (this.along(x, z) - (edgeNow + BAND)) / LEAD_SPEED);
      for (let i = 0; i < 6; i++) {
        const a = this._alongAt(x, z, v0 + tau);
        if (rem > 0 && tau <= rem) tau = Math.max(0, (a - (edgeNow + BAND)) / WATCH_CREEP);
        else if (rem > 0) tau = rem + Math.max(0, (a - (eL + BAND)) / LEAD_SPEED);
        else tau = Math.max(0, (a - (edgeNow + BAND)) / LEAD_SPEED);
      }
      return Math.max(0, tau);
    }
    return 0;
  }

// OPTIONAL separate fix (S-02b, not part of the A/B-equivalent patch):
// storm.js:45/116/203/211/290  lerp(...HOLD.calm) → NaN because lerp(a,b,t) gets t=undefined.
// Fix: lerp(HOLD.calm[0], HOLD.calm[1], Math.random())  → uniform [140,230] s.
