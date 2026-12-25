#!/usr/bin/env python3
"""m14 R10 sweep job table (<=22 real-machine shots on the R9 faf9383 tree, 1280x720 std)."""
JOBS = [
    # controls
    {"name": "s_base", "view": "start", "cfg": {}, "tag": "control",
     "desc": "R9 baseline control (same command as final_start)"},
    # exposure multiplier sweep (main.js (1 - nightF*M); R9 M=0.50 -> uExposure = M/0.50)
    {"name": "s_exp044", "view": "start", "cfg": {"exposure_mul": 0.44}, "tag": "exposure"},
    {"name": "s_exp054", "view": "start", "cfg": {"exposure_mul": 0.54}, "tag": "exposure"},
    # uGlowW sweep 0.70..1.00 (R9 0.85)
    {"name": "s_glow070", "view": "start", "cfg": {"glowW": 0.70}, "tag": "glow"},
    {"name": "s_glow100", "view": "start", "cfg": {"glowW": 1.00}, "tag": "glow"},
    {"name": "h_glow070", "view": "hub", "cfg": {"glowW": 0.70}, "tag": "glow"},
    # fogScale sweep (R9 0.977)
    {"name": "s_fogS090", "view": "start", "cfg": {"fogScale": 0.90}, "tag": "fogScale"},
    {"name": "s_fogS110", "view": "start", "cfg": {"fogScale": 1.10}, "tag": "fogScale"},
    # fogColorMul (R9 0.85)
    {"name": "s_fogC065", "view": "start", "cfg": {"fogColorMul": 0.65}, "tag": "fogColor"},
    # warm key (sun/hemi blue channel)
    {"name": "s_warm1", "view": "start", "cfg": {"keyB": 0.78, "hemiB": 0.85}, "tag": "warmKey"},
    {"name": "s_warm2", "view": "start", "cfg": {"keyB": 0.60, "hemiB": 0.72}, "tag": "warmKey"},
    # fill magenta/cyan ratio
    {"name": "s_fillRatio", "view": "start", "cfg": {"fillCyan": 0.60, "fillMag": 1.30}, "tag": "fillRatio"},
    # wetGround wetness / refl
    {"name": "s_wet020", "view": "start", "cfg": {"wetWetness": 0.20}, "tag": "wet"},
    {"name": "s_wetRefl19", "view": "start", "cfg": {"wetRefl": 1.90}, "tag": "wet"},
    # post separation (cyber split-tone) strength
    {"name": "s_postS060", "view": "start", "cfg": {"postSplit": 0.60}, "tag": "postSplit"},
    {"name": "s_postS035", "view": "start", "cfg": {"postSplit": 0.35}, "tag": "postSplit"},
    # storm night lift (R9 storm pinned front -80: median 30.4)
    {"name": "storm_lift080", "view": "start", "storm": True, "cfg": {"stormLift": 0.80}, "tag": "storm"},
    # diagnostic: sky dome hidden (clear colour = night fog) -> how much of top band is sky
    {"name": "diag_nosky", "view": "start", "cfg": {}, "tag": "diag",
     "raw": ["(() => { const R = window.__RSB; const e = R.env(); e.sky.mesh.visible = false; return { skyVisible: e.sky.mesh.visible, clear: R.post().composer.renderer.getClearColor(new R.THREE.Color()).getHexString() }; })()"]},
    # combined R10 candidate (filled after the single-lever analysis)
    {"name": "final_start", "view": "start", "cfg": "FINAL", "tag": "final"},
    {"name": "final_hub", "view": "hub", "cfg": "FINAL", "tag": "final"},
    {"name": "final_site_e", "view": "site_e", "cfg": "FINAL", "tag": "final"},
    {"name": "final_storm", "view": "start", "storm": True, "cfg": "FINAL", "tag": "final"},
]
