// src/core/constants.js — pure tuning tables extracted unchanged from main.js.
// Both objects are plain numeric ledgers with no live bindings; main.js imports them back under
// the same names it used before. The comments are the measured rationale, kept verbatim.

export const FILM = {
  // Was 0.050: measured 2026-09-22, one natural front carried every array from 6 % to 100 % and left
  // them there, so the ledger could only ever read 0 or 100 — it could not say which taps had been
  // under the wall longest, and the whole grid at 15 % output is a bigger chore than a storm is worth.
  // The first retune to 0.022 still overshot: one pass ended at 78-92 %, the same dead grid wearing a
  // different number. At this rate the worst tap finishes a storm at two thirds, so one storm is a bill
  // you may defer and the second one is the visit you cannot.
  DEPOSIT: 0.016,
  RIDE: 0.075,        // 1/s onto the rover's own paint while it stands in the dust
  SCOUR: 0.0075,      // per m/s·s the airflow over the bodywork takes back off
  LANCE_R: 9,         // m — the lance's reach; deliberately a tap's own link ring, one idiom
  LANCE_TAP: 0.30,    // 1/s of film blown off an array inside the reach
  LANCE_SELF: 0.55,   // 1/s off the rover's own panels
  LANCE_DRAIN: 0.011, // battery/s — the act of cleaning spends the resource cleaning protects
  LANCE_MIN: 0.02,
  YIELD: 0.85,        // how much of a fully coated array's output the film takes away
  WARN: 0.35,         // below this an array's losses are noise; above it, say so once
};

export const SAND = {
  DEFLATE: 0.015, // per (unit of airborne load · s) on ground taking the wind
  AGGRADE: 0.019, // per (unit of airborne load · s) in the island's lee — sand is quicker to drop than
                  // to lift, which is why drifts win over ripples on a calm afternoon
  WAKE: 100,      // m from the centreline of the island for the sheltering to be total. The dome radius
                  // is 118, and the sample sites sit at 95–110: at this scale the commitment spreads
                  // over the sites instead of saturating all of them, so one front buries a couple,
                  // scours a couple, and leaves the crosswind pair roughly where they were.
  DRIVE: 0.10,    // per (m/s of rover · s) of wheels passing, scaled by proximity
  R: 9,           // m — the same reach as the dust lance; one idiom for "the rover works on this"
  DEAD: 0.5,      // burial past this and the crystal is under the drift: no sample, and no map pin glow
  SHOW: 0.05,     // below this a lens is thinner than the ripples it sits on, so it is not drawn
};
