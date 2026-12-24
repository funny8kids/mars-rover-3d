#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""rigspec.py — B4 · RigSpec reference implementation (pure Python, stdlib only).

Source of truth (read-only):
  * docs/GDD-refs/m4/riglab-data.json   (vehicles / slots / parts / sets / gates / statBars)
  * docs/GDD/08-rig-lab.md §5.2         (the computeRigSpec formula table)
  * src/vehicle/physics.js              (1.4.0 constants, for parity)

Public API
  load_riglab()                      -> dict
  compute_rig_spec(vid, equip, wear, perks) -> RigSpec dict (frozen / pure)
  stat_bars(spec)                    -> 6-bar dict (m4 §9.2 display formulas)
  meets_gate(req, spec, vid, equip)  -> bool   (m4 §7.5 / m10 rigMeets)
  build_catalog()                    -> RigCatalog dict (m10 §4.4 + m4 aliases + slice block)
  validate_catalog(cat)              -> list[str] errors (empty = valid)

Everything is a pure function of its arguments: no clocks, no I/O beyond the
read-only JSON table at import time (load_riglab is explicit).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]  # .ultramath/<swarm>/<member> -> repo root
DATA_PATH = REPO / "docs/GDD-refs/m4/riglab-data.json"

SLOT_ORDER = ["tyre", "susp", "batt", "light", "winch", "cargo", "cabin", "arm", "dock"]
# m4 §9.5 / m10 §4.4: d1 save key (m4 canonical) -> m10 UI key
SLOT_ALIAS = {
    "tyre": "tire",
    "susp": "suspension",
    "batt": "battery",
    "light": "lamp",
    "winch": "winch",
    "cargo": "cargo",
    "cabin": "cabin",
    "arm": "arm",
    "dock": "droneDock",
}
SLOT_ALIAS_INV = {v: k for k, v in SLOT_ALIAS.items()}

# m4 §5.5 invariants (hard bounds asserted by selftest on sampled combos)
SPEC_BOUNDS = {
    "topSpeed": (0.0, 44.0),
    "gripFactor": (0.35, 1.8),
    "capMul": (1.0, 2.2),
    "springK": (20.0, 80.0),
    "springC": (5.0, 16.0),
    "impactMul": (0.25, 2.0),
    "cargoArmor": (0.2, 2.0),
    "repairMul": (1.0, 2.2),
    "unloadMul": (1.0, 1.5),
    "softPenalty": (0.1, 0.6),
}

_CACHE = None


def load_riglab() -> dict:
    global _CACHE
    if _CACHE is None:
        _CACHE = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    return _CACHE


def parts_by_id(data: dict | None = None) -> dict:
    d = data or load_riglab()
    return {p["id"]: p for p in d["parts"]}


def _clamp01(x) -> float:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return 0.0
    if not math.isfinite(v):
        return 0.0
    return max(0.0, min(1.0, v))


def normalize_equip(vid: str, equip: dict | None, data: dict | None = None) -> dict:
    """Return {slot: None|part_id} for single slots and {slot: [part_id|None, ...]} for cargo."""
    d = data or load_riglab()
    caps = d["vehicles"][vid]["slotCaps"]
    eq = equip or {}
    out = {}
    for slot in SLOT_ORDER:
        cap = int(caps.get(slot, 0))
        raw = eq.get(slot)
        if slot == "cargo":
            if raw is None:
                arr = []
            elif isinstance(raw, (list, tuple)):
                arr = list(raw)
            else:
                arr = [raw]
            arr = arr[:cap] + [None] * max(0, cap - len(arr))
            out[slot] = [a if a else None for a in arr]
        else:
            if cap == 0:
                out[slot] = None
            else:
                out[slot] = raw if raw else None
    return out


def normalize_wear(wear: dict | None) -> dict:
    w = wear or {}
    return {slot: _clamp01(w.get(slot, 0.0)) for slot in SLOT_ORDER}


def _fx(part_id: str | None, pbi: dict) -> dict | None:
    if not part_id:
        return None
    return pbi[part_id]["fx"]


def compute_rig_spec(vid: str, equip: dict | None = None, wear: dict | None = None,
                     perks=()) -> dict:
    """The m4 §5.2 formula table, one field at a time. Pure and deterministic."""
    d = load_riglab()
    v = d["vehicles"][vid]
    base = v["spec"]
    pbi = parts_by_id(d)
    eq = normalize_equip(vid, equip, d)
    w = normalize_wear(wear)
    perks = set(perks or ())

    tyre = _fx(eq["tyre"], pbi)
    susp = _fx(eq["susp"], pbi)
    batt = _fx(eq["batt"], pbi)
    light = _fx(eq["light"], pbi)
    winch = _fx(eq["winch"], pbi)
    cargo_list = [_fx(p, pbi) for p in eq["cargo"] if p]
    cabin = _fx(eq["cabin"], pbi)
    arm = _fx(eq["arm"], pbi)
    dock = _fx(eq["dock"], pbi)

    def g(fx, key, default):
        return fx[key] if (fx is not None and key in fx) else default

    # ── storm set: one tyre3 + one batt3 + one cargo3 on the same vehicle ──
    equipped_cargo = [p for p in eq["cargo"] if p]
    storm_set = ("tyre3" == eq["tyre"] and "batt3" == eq["batt"]
                 and "cargo3" in equipped_cargo)

    out = {}
    out["vehicle"] = vid
    out["topSpeed"] = base["topSpeed"] * g(tyre, "speedMul", 1.0) * (1 - 0.10 * w["tyre"])
    out["accel"] = base["accel"] * (1 - 0.12 * w["susp"])
    out["boostAccel"] = base["boostAccel"]
    out["yawRate"] = base["yawRate"]
    out["slideRate"] = base["slideRate"]
    out["gripFactor"] = (base["gripFactor"] * g(tyre, "gripMul", 1.0) * (1 - 0.25 * w["tyre"]))
    soft = g(tyre, "softPenalty", 0.30)
    if storm_set:
        soft *= 0.80
    out["softPenalty"] = soft
    out["offroadMul"] = g(tyre, "offroadMul", 1.0)
    out["dragMul"] = g(tyre, "dragMul", 1.0)
    out["bodyR"] = base["bodyR"]
    out["spineHalf"] = base["spineHalf"]
    out["mass"] = base["mass"]
    out["curbMass"] = base["curbMass"]
    out["cdA"] = base["cdA"]
    out["springK"] = base["springK"] * g(susp, "springK", 1.0)
    out["springC"] = base["springC"] * g(susp, "springC", 1.0) * (1 - 0.35 * w["susp"])
    out["travelMul"] = g(susp, "travelMul", 1.0)
    out["impactMul"] = g(susp, "impactMul", 1.0) * (1 + 0.35 * w["susp"])
    out["traumaMul"] = g(susp, "traumaMul", 1.0)
    out["landMin"] = g(susp, "landMin", -4.0)
    out["capMul"] = g(batt, "capMul", 1.0) * (1 - 0.25 * w["batt"])
    night = g(batt, "nightMul", 1.0)
    if storm_set:
        night *= 0.85
    out["nightMul"] = night
    out["regenMul"] = g(batt, "regenMul", 1.0) * (1 - 0.20 * w["batt"])
    drain = g(batt, "boostDrainMul", 1.0)
    if "motor" in perks:
        drain *= 2.0 / 3.0
    out["boostDrainMul"] = drain
    out["driftRegen"] = 0.6 if "habitat" in perks else 0.3
    out["batteryDrainMul"] = 1.0 / out["capMul"]
    out["lights"] = {
        "distance": 90.0 * g(light, "rangeMul", 1.0),
        "intensity": g(light, "intensityMul", 1.0),
        "angle": 0.36 * g(light, "angleMul", 1.0),
    }
    out["navDecayMul"] = g(light, "navDecayMul", 1.0)
    if winch is not None:
        out["winch"] = {
            "len": winch["len"] * (1 - 0.40 * w["winch"]),
            "pull": winch["pull"] * (1 - 0.30 * w["winch"]),
            "tmaxKN": winch["tmaxKN"] * (1 - 0.25 * w["winch"]),
            "power": winch["power"],
            "towKg": winch.get("towKg", 0),
        }
    else:
        out["winch"] = {"len": 0.0, "pull": 0.0, "tmaxKN": 0.0, "power": 0.0, "towKg": 0}
    out["cargoCap"] = v["cargoBase"] + sum(c["capAdd"] for c in cargo_list)
    armor = 1.0
    storm_armor = 1.0
    unload = 1.0
    for c in cargo_list:
        armor *= c["armor"]
        storm_armor *= c["stormArmor"]
        unload = max(unload, c["unloadMul"])
    out["cargoArmor"] = armor * (1 + 0.40 * w["cargo"])
    out["stormArmor"] = storm_armor * (0.85 if storm_set else 1.0)
    out["unloadMul"] = unload
    out["repairMul"] = g(arm, "repairMul", 1.0) * (1 - 0.30 * w["arm"])
    out["lanceMul"] = g(arm, "lanceMul", 1.0) * (1 - 0.30 * w["arm"])
    out["patch"] = g(arm, "patch", 0)
    out["radiusMul"] = g(arm, "radiusMul", 1.0)
    out["seats"] = g(cabin, "seats", 0)
    out["comfort"] = g(cabin, "comfort", 0.0) * (1 - 0.30 * w["cabin"])
    out["scrubber"] = g(cabin, "scrubber", 0.0) * (1 - 0.50 * w["cabin"])
    out["droneSpeed"] = g(dock, "droneSpeed", 1.0) * (1 - 0.15 * w["dock"])
    out["tether"] = g(dock, "tether", 0) * (1 - 0.20 * w["dock"])
    out["scanMul"] = g(dock, "scanMul", 1.0)
    out["autoTag"] = g(dock, "autoTag", 0)
    out["relay"] = g(dock, "relay", 0)
    out["stormSet"] = storm_set
    return out


def stat_bars(spec: dict) -> dict:
    """m4 §9.2 display bars, 0..100 ints."""
    def r(x):
        # JS Math.round: half away from zero (values here are positive)
        return int(math.floor(x + 0.5))
    return {
        "speed": min(100, r(100 * spec["topSpeed"] / 46)),
        "accel": min(100, r(100 * spec["accel"] / 18.5)),
        "grip": min(100, r(100 * spec["gripFactor"] / 1.32)),
        "range": min(100, r(100 * spec["capMul"] / 1.8)),
        "cargo": min(100, r(100 * spec["cargoCap"] / 680)),
        "armor": max(0, min(100, r(100 * (1 - spec["impactMul"] * spec["cargoArmor"]) / 0.75))),
    }


def _tier_of(part_id: str | None, pbi: dict) -> int:
    return int(pbi[part_id]["tier"]) if part_id else 0


def _min_tier_ok(spec_equip: dict, req: dict, pbi: dict, vid: str) -> bool:
    caps = load_riglab()["vehicles"][vid]["slotCaps"]
    for slot, tier in req.items():
        if slot == "cargo":
            have = 0
            for p in spec_equip.get("cargo", []):
                if p:
                    have = max(have, _tier_of(p, pbi))
            if have < int(tier):
                return False
        else:
            if int(caps.get(slot, 0)) == 0:
                return False
            if _tier_of(spec_equip.get(slot), pbi) < int(tier):
                return False
    return True


def _branch_ok(b: dict, spec: dict, vid: str, eq: dict, pbi: dict) -> bool:
    if "anyVehicle" in b and vid not in b["anyVehicle"]:
        return False
    if "cargoCap" in b and spec["cargoCap"] < b["cargoCap"]:
        return False
    if "minTier" in b and not _min_tier_ok(eq, b["minTier"], pbi, vid):
        return False
    if "anyTier" in b and not any(_min_tier_ok(eq, {s: t}, pbi, vid)
                                  for s, t in b["anyTier"].items()):
        return False
    return True


def meets_gate(req: dict, spec: dict, vid: str, equip: dict | None = None) -> bool:
    """m4 §7.5 gate predicate == m10 rigMeets(requires, rig).

    Shape: top-level fields are AND-ed; `anyVehicle` is itself an alternative when
    `or` is present; every `or` branch is an alternative; inside `anyTier` the slots
    are OR-ed; inside `minTier` the slots are AND-ed.
    """
    d = load_riglab()
    pbi = parts_by_id(d)
    eq = normalize_equip(vid, equip, d)
    branches = req.get("or")
    if branches is not None:
        main = {k: v for k, v in req.items() if k != "or"}
        alts = ([main] if main else []) + list(branches)
        return any(_branch_ok(b, spec, vid, eq, pbi) for b in alts)
    return _branch_ok(req, spec, vid, eq, pbi)


# ─────────────────────────────────────────────────────────────────────────────
# RigCatalog contract (m10 §4.4 shape + m4 slot aliases + G0-b slice block)
# ─────────────────────────────────────────────────────────────────────────────
SLICE_BLOCK = {
    "rig": "rd06",
    "wallet0": 400,
    "litSlots": ["tyre", "batt", "light", "cargo"],
    "lockedSlots": ["susp", "winch", "cabin", "arm", "dock"],
    "freePart": "tyre1",
    "buyChoices": ["light1", "cargo1", "batt1"],
    "shopLocked": ["tyre2", "tyre3", "light2", "light3", "cargo2", "cargo3", "batt2", "batt3"],
    "tierGate": {"1": 1, "2": 2, "3": 3},
    "repairFormula": "ceil(price*0.25*wear/10)*10",
    "wearInit": {"tyre": 0.0, "batt": 0.0},
}

MODULE_BLURB = {  # short zh/en blurbs derived from m4 §4.2 tables
    "tyre": ["砂地抓地", "sand grip"],
    "susp": ["悬挂行程", "suspension travel"],
    "batt": ["电池容量", "battery capacity"],
    "light": ["灯光距离", "lamp reach"],
    "winch": ["绞盘拉力", "winch pull"],
    "cargo": ["货舱容量", "cargo capacity"],
    "cabin": ["载客座舱", "passenger cabin"],
    "arm": ["维修机械臂", "repair arm"],
    "dock": ["无人机坞", "drone dock"],
}


def _module_delta(p: dict) -> dict:
    """Human-facing delta summary: only the headline numbers, unit-tagged."""
    f = p["fx"]
    s = p["slot"]
    if s == "tyre":
        return {"gripPct": round((f["gripMul"] - 1) * 100), "speedPct": round((f["speedMul"] - 1) * 100),
                "offroadPct": round((f["offroadMul"] - 1) * 100), "dragPct": round((f["dragMul"] - 1) * 100),
                "softPenalty": f["softPenalty"]}
    if s == "susp":
        return {"springK": f["springK"], "springC": f["springC"], "travelMul": f["travelMul"],
                "impactMul": f["impactMul"], "landMin": f["landMin"]}
    if s == "batt":
        return {"capMul": f["capMul"], "nightMul": f["nightMul"], "regenMul": f["regenMul"],
                "boostDrainMul": f["boostDrainMul"]}
    if s == "light":
        return {"rangeM": round(90 * f["rangeMul"], 1), "intensityMul": f["intensityMul"],
                "angleRad": round(0.36 * f["angleMul"], 3), "navDecayMul": f["navDecayMul"]}
    if s == "winch":
        return {"lenM": f["len"], "pullMs": f["pull"], "tmaxKN": f["tmaxKN"], "towKg": f["towKg"]}
    if s == "cargo":
        return {"capAddKg": f["capAdd"], "armor": f["armor"], "unloadMul": f["unloadMul"],
                "stormArmor": f["stormArmor"]}
    if s == "cabin":
        return {"seats": f["seats"], "comfort": f["comfort"], "scrubber": f["scrubber"]}
    if s == "arm":
        return {"repairMul": f["repairMul"], "lanceMul": f["lanceMul"], "patch": f["patch"]}
    if s == "dock":
        return {"droneSpeed": f["droneSpeed"], "tetherM": f["tether"], "scanMul": f["scanMul"]}
    return {}


def build_catalog() -> dict:
    """G0-b RigCatalog contract: m10 §4.4 `{vehicles, modules, tree}` + m4 canonical ids,
    slot aliases, and the slice-preview block."""
    d = load_riglab()
    V = d["vehicles"]
    P = d["parts"]

    slots = []
    for s in SLOT_ORDER:
        parts = sorted([p for p in P if p["slot"] == s], key=lambda x: x["tier"])
        slots.append({
            "id": s,
            "uiId": SLOT_ALIAS[s],
            "name": [d["slots"][s]["zh"], d["slots"][s]["en"]],
            "stack": bool(d["slots"][s]["stack"]),
            "tiers": [p["id"] for p in parts],
            "prices": [p["price"] for p in parts],
            "wearRate": d["slots"][s]["wearRate"],
            "hook": d["slots"][s]["hook"],
        })

    vehicles = []
    for vid in ["rd06", "t8", "ks2", "m2", "b7"]:
        v = V[vid]
        spec = compute_rig_spec(vid, {})
        caps = v["slotCaps"]
        slots_default = {}
        for s in SLOT_ORDER:
            u = SLOT_ALIAS[s]
            cap = int(caps.get(s, 0))
            if s == "cargo":
                slots_default[u] = [None] * cap if cap else None
            else:
                slots_default[u] = None if cap else None
        vehicles.append({
            "id": vid,
            "code": v["code"],
            "name": [v["zh"], v["en"]],
            "class": "rover" if vid in ("rd06", "ks2") else "truck" if vid == "t8" else "heavy",
            "price": v["price"],
            "unlock": v["unlock"],
            "minAct": v["minAct"],
            "wheels": v["wheels"],
            "dims": v["dims"],
            "wheelbase": v["wheelbase"],
            "track": v["track"],
            "cargoBase": v["cargoBase"],
            "model": v["model"],
            "slotCaps": {SLOT_ALIAS[s]: int(caps.get(s, 0)) for s in SLOT_ORDER},
            "slots": slots_default,
            "stats": stat_bars(spec),
            "spec": spec,
        })

    modules = []
    for p in P:
        modules.append({
            "id": p["id"],
            "slot": p["slot"],
            "uiSlot": SLOT_ALIAS[p["slot"]],
            "tier": p["tier"],
            "price": p["price"],
            "name": [p["zh"], p["en"]],
            "blurb": [f"{p['zh']} · {MODULE_BLURB[p['slot']][0]}", f"{p['en']} · {MODULE_BLURB[p['slot']][1]}"],
            "fx": p["fx"],
            "delta": _module_delta(p),
            "act": p["tier"],          # m4 §4.4: tier N unlocks on Act N
        })

    tree = []
    for s in SLOT_ORDER:
        parts = sorted([p for p in P if p["slot"] == s], key=lambda x: x["tier"])
        for i, p in enumerate(parts):
            tree.append({
                "id": p["id"],
                "slot": s,
                "uiSlot": SLOT_ALIAS[s],
                "tier": p["tier"],
                "cost": p["price"],
                "requires": ([parts[i - 1]["id"]] if i > 0 else []) + [f"act{p['tier']}"],
                "next": [parts[i + 1]["id"]] if i + 1 < len(parts) else [],
            })

    slice_block = dict(SLICE_BLOCK)
    slice_block["cards"] = []
    for s in SLOT_ORDER:
        parts = sorted([p for p in P if p["slot"] == s], key=lambda x: x["tier"])
        slice_block["cards"].append({
            "order": SLOT_ORDER.index(s),
            "slot": s,
            "uiSlot": SLOT_ALIAS[s],
            "name": [d["slots"][s]["zh"], d["slots"][s]["en"]],
            "state": "lit" if s in SLICE_BLOCK["litSlots"] else "locked",
            "lockedText": "" if s in SLICE_BLOCK["litSlots"] else "ACT",
            "t1Part": parts[0]["id"],
            "t1Price": parts[0]["price"],
            "t2Part": parts[1]["id"],
            "t2Price": parts[1]["price"],
            "t3Part": parts[2]["id"],
            "t3Price": parts[2]["price"],
            "freeTrial": parts[0]["id"] if parts[0]["id"] == SLICE_BLOCK["freePart"] else None,
            "buyChoice": parts[0]["id"] in SLICE_BLOCK["buyChoices"],
        })
    slice_block["domIds"] = {
        "wallet": "#rig-wallet", "slots": "#rig-slots", "parts": "#rig-parts",
        "buy": "#rig-buy", "repair": "#rig-repair", "set": "#rig-set", "wear": "#rig-wear",
    }
    slice_block["keepIds"] = ["#fleet", "#rd06", "#t8", "#showroom", "#handling",
                              "#swatches", "#badge", "#equip"]
    slice_block["debugApi"] = ["__RSB.rig()", "__RSB.buy(id)", "__RSB.grant(rigId)",
                               "__RSB.give(partId)", "__RSB.wallet(n)"]
    slice_block["repairButtonRule"] = "disabled iff wear[slot] < 0.05; text = '维修 ' + repairCost + ' PT'"
    slice_block["buyButtonRule"] = "disabled iff credits < price || owned || slice-locked"

    # gate matrix over stock vehicles (rigMeets smoke table for G0-b)
    gate_matrix = {}
    for g in d["gates"]:
        row = {}
        for vid in ["rd06", "t8", "ks2", "m2", "b7"]:
            sp = compute_rig_spec(vid, {})
            row[vid] = meets_gate(g["req"], sp, vid, {})
        gate_matrix[g["id"]] = row

    return {
        "schema": "rsb.rigcatalog.v1",
        "source": "docs/GDD-refs/m4/riglab-data.json + m10 §4.4 + m4 §9.5 aliases",
        "slotOrder": list(SLOT_ORDER),
        "slotAliases": dict(SLOT_ALIAS),
        "slots": slots,
        "vehicles": vehicles,
        "modules": modules,
        "tree": tree,
        "sets": d["sets"],
        "gates": d["gates"],
        "gateMatrix": gate_matrix,
        "statBars": d["statBars"],
        "wear": d["wear"],
        "economy": d["economy"],
        "slice": slice_block,
        "debugApi": ["__RSB.rig()", "__RSB.buy(id)", "__RSB.grant(rigId)", "__RSB.give(partId)", "__RSB.wallet(n)"],
    }


def validate_catalog(cat: dict) -> list:
    """Structural contract checks. Returns a list of error strings (empty = valid)."""
    errs = []
    d = load_riglab()
    if cat.get("schema") != "rsb.rigcatalog.v1":
        errs.append("schema")
    if len(cat.get("slots", [])) != 9:
        errs.append("slot count != 9")
    ids = [s["id"] for s in cat.get("slots", [])]
    if ids != SLOT_ORDER:
        errs.append(f"slot order {ids}")
    if set(cat.get("slotAliases", {}).values()) != set(SLOT_ALIAS.values()):
        errs.append("slot aliases")
    if len(cat.get("vehicles", [])) != 5:
        errs.append("vehicle count != 5")
    if [v["id"] for v in cat.get("vehicles", [])] != ["rd06", "t8", "ks2", "m2", "b7"]:
        errs.append("vehicle ids/order")
    if len(cat.get("modules", [])) != 27:
        errs.append("module count != 27")
    mid = [m["id"] for m in cat.get("modules", [])]
    if len(set(mid)) != 27:
        errs.append("module ids not unique")
    if set(mid) != {p["id"] for p in d["parts"]}:
        errs.append("module ids != riglab-data parts")
    if len(cat.get("tree", [])) != 27:
        errs.append("tree count != 27")
    # every module's uiSlot must be in slotAliases values and match slot
    for m in cat.get("modules", []):
        if cat["slotAliases"].get(m["slot"]) != m["uiSlot"]:
            errs.append(f"uiSlot mismatch {m['id']}")
    # every vehicle's slotCaps / slots keys must be the ui aliases
    alias_vals = set(SLOT_ALIAS.values())
    for v in cat.get("vehicles", []):
        if set(v["slotCaps"].keys()) != alias_vals:
            errs.append(f"slotCaps keys {v['id']}")
        if set(v["slots"].keys()) != alias_vals:
            errs.append(f"slots keys {v['id']}")
        caps = d["vehicles"][v["id"]]["slotCaps"]
        for s in SLOT_ORDER:
            u = SLOT_ALIAS[s]
            if v["slotCaps"][u] != int(caps.get(s, 0)):
                errs.append(f"cap mismatch {v['id']}.{u}")
            if s == "cargo":
                cap = int(caps.get(s, 0))
                if cap and (not isinstance(v["slots"][u], list) or len(v["slots"][u]) != cap):
                    errs.append(f"cargo slots len {v['id']}")
            else:
                if int(caps.get(s, 0)) == 0 and v["slots"][u] is not None:
                    errs.append(f"zero-cap slot not null {v['id']}.{u}")
        if set(v["stats"].keys()) != {"speed", "accel", "grip", "range", "cargo", "armor"}:
            errs.append(f"stats keys {v['id']}")
    # tree linear chain rules
    byslot = {}
    for t in cat.get("tree", []):
        byslot.setdefault(t["slot"], []).append(t)
    for s, rows in byslot.items():
        rows = sorted(rows, key=lambda x: x["tier"])
        if [r["tier"] for r in rows] != [1, 2, 3]:
            errs.append(f"tree tiers {s}")
        if rows[0]["requires"] != ["act1"]:
            errs.append(f"tree root requires {s}")
        if rows[1]["requires"] != [rows[0]["id"], "act2"]:
            errs.append(f"tree t2 requires {s}")
        if rows[2]["requires"] != [rows[1]["id"], "act3"]:
            errs.append(f"tree t3 requires {s}")
    sl = cat.get("slice", {})
    if sl.get("litSlots") != ["tyre", "batt", "light", "cargo"]:
        errs.append("slice litSlots")
    if sl.get("lockedSlots") != ["susp", "winch", "cabin", "arm", "dock"]:
        errs.append("slice lockedSlots")
    if len(sl.get("litSlots", [])) + len(sl.get("lockedSlots", [])) != 9:
        errs.append("slice 9 slots")
    if sl.get("freePart") != "tyre1":
        errs.append("slice freePart")
    if sl.get("buyChoices") != ["light1", "cargo1", "batt1"]:
        errs.append("slice buyChoices")
    if sl.get("wallet0") != 400:
        errs.append("slice wallet0")
    # all slice part ids exist and are T1
    for pid in [sl.get("freePart")] + list(sl.get("buyChoices", [])):
        if pid not in mid:
            errs.append(f"slice part missing {pid}")
    cards = sl.get("cards", [])
    if len(cards) != 9:
        errs.append("slice cards != 9")
    else:
        if [c["slot"] for c in cards] != SLOT_ORDER:
            errs.append("slice cards order")
        if [c["slot"] for c in cards if c["state"] == "lit"] != sl.get("litSlots"):
            errs.append("slice cards lit mismatch")
        if [c["slot"] for c in cards if c["state"] == "locked"] != sl.get("lockedSlots"):
            errs.append("slice cards locked mismatch")
        if [c["freeTrial"] for c in cards if c["freeTrial"]] != [sl.get("freePart")]:
            errs.append("slice cards freeTrial")
        if sorted(c["t1Part"] for c in cards if c["buyChoice"]) != sorted(sl.get("buyChoices", [])):
            errs.append("slice cards buyChoice")
    if set(sl.get("domIds", {}).keys()) != {"wallet", "slots", "parts", "buy", "repair", "set", "wear"}:
        errs.append("slice domIds")
    if set(sl.get("keepIds", [])) != {"#fleet", "#rd06", "#t8", "#showroom", "#handling",
                                      "#swatches", "#badge", "#equip"}:
        errs.append("slice keepIds")
    # gate matrix rows match gate ids
    if set(cat.get("gateMatrix", {}).keys()) != {g["id"] for g in d["gates"]}:
        errs.append("gateMatrix ids")
    for gid, row in cat.get("gateMatrix", {}).items():
        if set(row.keys()) != {"rd06", "t8", "ks2", "m2", "b7"}:
            errs.append(f"gateMatrix row {gid}")
    # T-8 stock must pass G1 (truck or 140), B-7 stock must pass G8
    if not cat.get("gateMatrix", {}).get("G1", {}).get("t8"):
        errs.append("gateMatrix G1 t8 expected true")
    if not cat.get("gateMatrix", {}).get("G8", {}).get("b7"):
        errs.append("gateMatrix G8 b7 expected true")
    if cat.get("gateMatrix", {}).get("G5", {}).get("t8"):
        errs.append("gateMatrix G5 t8 expected false")
    return errs
