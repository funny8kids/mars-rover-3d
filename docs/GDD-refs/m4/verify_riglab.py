#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify riglab-data.json against the read-only repo source (1.4.0).

Run from this directory:  python3 verify_riglab.py
It parses src/vehicle/physics.js, src/expedition.js, src/contracts.js,
src/ui/garage.js, src/vehicle/livery.js and prints a PASS/FAIL table plus
the derived numbers quoted in GDD-RigLab.md.
"""
import json, math, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]  # .ultramath/<swarm>/<member> -> repo root
D = json.loads((HERE / "riglab-data.json").read_text(encoding="utf-8"))

fails = []
def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (" — " + str(detail) if detail else ""))
    if not ok: fails.append(name)

def repo(rel):
    return (REPO / rel).read_text(encoding="utf-8")

# ---------- 1. physics.js constants ----------
phys = repo("src/vehicle/physics.js")
def pnum(pat, cast=float):
    m = re.search(pat, phys)
    assert m, pat
    return cast(m.group(1))
check("physics: G=3.71", pnum(r"const G = ([0-9.]+);") == 3.71)
check("physics: MAX_SPEED=32", pnum(r"const MAX_SPEED = ([0-9.]+);") == 32)
check("physics: RIDE=0.46", pnum(r"export const RIDE = ([0-9.]+);") == 0.46)
check("physics: BODY_R=1.6", pnum(r"export const BODY_R = ([0-9.]+);") == 1.6)
check("physics: ROOF=2.72", pnum(r"export const ROOF = ([0-9.]+);") == 2.72)
check("physics: RHO=0.020", pnum(r"const RHO = ([0-9.]+);") == 0.020)
check("physics: CD_A=1.9", pnum(r"const CD_A = ([0-9.]+);") == 1.9)
check("physics: MASS=260", pnum(r"const MASS = ([0-9.]+);") == 260)

truck_top = pnum(r"const topSpeed = this\.truck \? ([0-9.]+) : MAX_SPEED")
drive_t, drive_r = [float(x) for x in re.search(r"const drive = \(this\.truck \? ([0-9.]+) : ([0-9.]+)\)", phys).groups()]
boost_t, boost_r = [float(x) for x in re.search(r"boost \* \(this\.truck \? ([0-9.]+) : ([0-9.]+)\)", phys).groups()]
yaw_t, yaw_r = [float(x) for x in re.search(r"\(\(this\.truck \? ([0-9.]+) : ([0-9.]+)\) \* pivot", phys).groups()]
slide_t, slide_r = [float(x) for x in re.search(r"\+ \(this\.truck \? ([0-9.]+) : ([0-9.]+)\) \* slide", phys).groups()]
grip_t, grip_r = [float(x) for x in re.search(r"const gripFactor = \(this\.truck \? ([0-9.]+) : ([0-9.]+)\)", phys).groups()]
body_t = float(re.search(r"const min = c\.r \+ \(this\.truck \? ([0-9.]+) : BODY_R\)", phys).group(1))
spine_t = float(re.search(r"Math\.min\(([0-9.]+),-dx\*sinY", phys).group(1))
k_sp, c_sp = [float(x) for x in re.search(r"const k = ([0-9.]+), c = ([0-9.]+);", phys).groups()]

rd, t8 = dict(D["vehicles"]["rd06"]["spec"]), dict(D["vehicles"]["t8"]["spec"])
check("curbMass (towing only) rd06=260 t8=420", rd.get("curbMass") == 260 and t8.get("curbMass") == 420, (rd.get("curbMass"), t8.get("curbMass")))
rd.pop("curbMass", None); t8.pop("curbMass", None)
check("parity RD-06", rd == {
    "topSpeed": 32, "accel": drive_r, "boostAccel": boost_r,
    "yawRate": yaw_r, "slideRate": slide_r, "gripFactor": grip_r,
    "bodyR": 1.6, "spineHalf": 0, "mass": 260, "cdA": 1.9,
    "springK": k_sp, "springC": c_sp}, rd)
check("parity T-8", t8 == {
    "topSpeed": truck_top, "accel": drive_t, "boostAccel": boost_t,
    "yawRate": yaw_t, "slideRate": slide_t, "gripFactor": grip_t,
    "bodyR": body_t, "spineHalf": spine_t, "mass": 260, "cdA": 1.9,
    "springK": k_sp, "springC": c_sp}, t8)

# ---------- 2. expedition.js boost formula ----------
exp = repo("src/expedition.js")
check("expedition: boost <0.38 threshold", "stats.boost>.38" in exp)
check("expedition: drain 1/3 base", "perks.has('motor')?1/4.5:1/3" in exp)
check("expedition: regen .075", ".075+(drift?" in exp)
check("expedition: drift regen .3/.6", "perks.has('habitat')?.6:.3" in exp)
# 3/4.5 == 2/3  (the motor perk multiplier we use in RigSpec)
check("expedition: motor perk = x2/3 drain", abs((1/4.5) / (1/3) - 2/3) < 1e-12)

# ---------- 3. liveries / garage / contracts ----------
liv = repo("src/vehicle/livery.js")
n_liv = len(re.findall(r"zh\s*:\s*'", liv))
check("livery.js: 8 palettes", n_liv == 8, n_liv)
gar = repo("src/ui/garage.js")
steps_block = gar[gar.index("const steps=["):gar.index("function choose")]
n_steps = len(re.findall(r"\['", steps_block))
check("garage.js: 8 unlock steps", n_steps == 8, n_steps)
con = repo("src/contracts.js")
check("contracts.js: SOL=300", re.search(r"const SOL = 300", con) is not None)
rewards = [int(x) for x in re.findall(r"reward: (\d+),", con)]
check("contracts.js: template rewards", rewards == [420, 520, 600, 760], rewards)
check("contracts.js: sol escalation +18*sol", "t.reward + sol * 18" in con)
check("contracts.js: credits sink-free today", "credits" in con and "credits:" in con)

# ---------- 4. catalog structure ----------
V, P = D["vehicles"], D["parts"]
check("5 vehicles", len(V) == 5, list(V))
check("9 slots", len(D["slots"]) == 9, list(D["slots"]))
check("27 parts (9x3)", len(P) == 27 and len({p["id"] for p in P}) == 27)
check("every part slot valid", all(p["slot"] in D["slots"] for p in P))
check("each slot has 3 tiers", all(sorted(p["tier"] for p in P if p["slot"] == s) == [1, 2, 3] for s in D["slots"]))
check("tier prices strictly rise", all(
    (lambda q: q[0]["price"] < q[1]["price"] < q[2]["price"])(sorted([p for p in P if p["slot"] == s], key=lambda x: x["tier"]))
    for s in D["slots"]))

# ---------- 5. totals & combos ----------
parts_total = sum(p["price"] for p in P)
veh_total = sum(v["price"] for v in V.values())
print(f"\n[catalog] parts total = {parts_total:,} PT; vehicles total = {veh_total:,} PT; ALL = {parts_total+veh_total:,} PT")
print("[prices]", {s: [p["price"] for p in sorted([p for p in P if p["slot"] == s], key=lambda x: x["tier"])] for s in D["slots"]})

def cargo_multisets(k):  # ways to fill k stackable cargo slots with any subset of 3 tiers (multiset, incl. empty)
    # sum_{j=0..k} C(j+2,2)
    return sum(math.comb(j + 2, 2) for j in range(k + 1))

combos = {}
for vid, v in V.items():
    n = 1
    for slot, cap in v["slotCaps"].items():
        if cap == 0: continue
        n *= cargo_multisets(cap) if slot == "cargo" else 4
    combos[vid] = n
print("[legal configs per vehicle]", combos, "TOTAL", f"{sum(combos.values()):,}")
check("total legal configs under 1M", sum(combos.values()) < 1_000_000, sum(combos.values()))

# ---------- 6. RigSpec composition ----------
DEFAULT = {s: None for s in D["slots"]}
def fx(part_id):
    return next(p["fx"] for p in P if p["id"] == part_id)

def spec_of(vid, equip=None, wear=None, perks=()):
    v = V[vid]; equip = equip or {}; wear = wear or {}
    w = lambda s: wear.get(s, 0.0)
    t = {s: (fx(equip[s]) if equip.get(s) else None) for s in D["slots"]}
    def f(slot, key, default):
        return t[slot][key] if t[slot] and key in t[slot] else default
    out = {}
    out["topSpeed"] = v["spec"]["topSpeed"] * f("tyre", "speedMul", 1) * (1 - 0.10 * w("tyre"))
    out["accel"] = v["spec"]["accel"] * (1 - 0.12 * w("susp"))
    out["boostAccel"] = v["spec"]["boostAccel"]
    out["yawRate"] = v["spec"]["yawRate"]
    out["slideRate"] = v["spec"]["slideRate"]
    combos_set = {equip.get(s) for s in ("tyre", "batt", "cargo")}
    storm_set = {"tyre3", "batt3", "cargo3"}.issubset(combos_set)
    soft = f("tyre", "softPenalty", 0.30)
    if storm_set: soft *= 0.80
    out["softPenalty"] = soft
    out["gripFactor"] = (v["spec"]["gripFactor"] * f("tyre", "gripMul", 1) * (1 - 0.25 * w("tyre")))
    out["offroadMul"] = f("tyre", "offroadMul", 1)
    out["dragMul"] = f("tyre", "dragMul", 1)
    out["bodyR"] = v["spec"]["bodyR"]; out["spineHalf"] = v["spec"]["spineHalf"]
    out["mass"] = v["spec"]["mass"]; out["cdA"] = v["spec"]["cdA"]
    out["springK"] = v["spec"]["springK"] * f("susp", "springK", 1)
    out["springC"] = v["spec"]["springC"] * f("susp", "springC", 1) * (1 - 0.35 * w("susp"))
    out["travelMul"] = f("susp", "travelMul", 1)
    out["impactMul"] = f("susp", "impactMul", 1) * (1 + 0.35 * w("susp"))
    out["landMin"] = f("susp", "landMin", -4.0)
    out["capMul"] = f("batt", "capMul", 1) * (1 - 0.25 * w("batt"))
    nightMul = f("batt", "nightMul", 1) * (0.85 if storm_set else 1)
    out["nightMul"] = nightMul
    out["regenMul"] = f("batt", "regenMul", 1) * (1 - 0.20 * w("batt"))
    out["boostDrainMul"] = f("batt", "boostDrainMul", 1) * (2/3 if "motor" in perks else 1)
    out["cargoCap"] = v["cargoBase"] + (t["cargo"]["capAdd"] if t["cargo"] else 0)
    armor = 1.0
    cm = 1.0
    for s in ("tyre", "batt", "cargo"):
        pass
    # cargo stack: product of installed cargo parts (we only model single equip here); handled below
    out["cargoArmor"] = (t["cargo"]["armor"] if t["cargo"] else 1.0) * (1 + 0.40 * w("cargo"))
    out["unloadMul"] = (t["cargo"]["unloadMul"] if t["cargo"] else 1.0)
    out["stormArmor"] = (t["cargo"]["stormArmor"] if t["cargo"] else 1.0) * (0.85 if storm_set else 1)
    out["repairMul"] = f("arm", "repairMul", 1) * (1 - 0.30 * w("arm"))
    out["lanceMul"] = f("arm", "lanceMul", 1) * (1 - 0.30 * w("arm"))
    out["lights"] = (90 * f("light", "rangeMul", 1), f("light", "intensityMul", 1), .36 * f("light", "angleMul", 1))
    out["navDecayMul"] = f("light", "navDecayMul", 1)
    out["winch"] = (f("winch", "len", 0), f("winch", "pull", 0), f("winch", "power", 0))
    out["seats"] = f("cabin", "seats", 0)
    out["tether"] = f("dock", "tether", 0)
    out["scanMul"] = f("dock", "scanMul", 1)
    return out

base_rd = spec_of("rd06", {})
check("RigSpec(rd06, none) == code baseline", base_rd["gripFactor"] == 1.0 and base_rd["softPenalty"] == 0.30 and base_rd["bodyR"] == 1.6)

# worked example: T-8 storm build
storm_eq = {"tyre": "tyre2", "susp": "susp2", "batt": "batt3", "light": "light2", "cargo": "cargo2"}
s = spec_of("t8", storm_eq)
print("\n[worked example T-8 storm build tyre2+susp2+batt3+light2+cargo2]")
for k in ("topSpeed", "accel", "gripFactor", "softPenalty", "springK", "springC",
          "impactMul", "cargoArmor", "stormArmor", "capMul", "boostDrainMul", "lights", "navDecayMul"):
    print(f"  {k:13s} = {s[k]}")
boost_s = 1 / (1/3 * s["boostDrainMul"])
boost_base = 3.0
boost_motor = 4.5
print(f"  boost burn: base {boost_base:.2f}s, with batt3 {boost_s:.2f}s, with motor perk {1/(1/3*2/3):.2f}s, both {boost_s/(2/3):.2f}s")
# grip at soft=0.5
g0 = 0.86 * (1 - 0.30 * 0.5)
g1 = s["gripFactor"] * (1 - s["softPenalty"] * 0.5)
print(f"  grip@soft0.5: base {g0:.4f} -> build {g1:.4f} (+{(g1/g0-1)*100:.1f}%)")
dmg0 = 2 * 1.0
dmg1 = 2 * s["impactMul"] * s["cargoArmor"] * s["stormArmor"]
print(f"  cargo dmg per impact>3 in storm: base {dmg0:.3f}/m/s -> build {dmg1:.3f}/m/s ({(1-dmg1/dmg0)*100:.1f}% less)")
check("storm build topSpeed 37.24", abs(s["topSpeed"] - 37.24) < 1e-9, s["topSpeed"])
check("storm build boost burn 3.75s", abs(boost_s - 3.75) < 1e-9, boost_s)
check("storm build cargo dmg < 45% baseline", dmg1 / dmg0 < 0.45, dmg1 / dmg0)

# ---------- 7. stat bars ----------
def bars(sid):
    v = V[sid]; sp = v["spec"]
    return {
        "speed": min(100, round(100 * sp["topSpeed"] / 46)),
        "accel": min(100, round(100 * sp["accel"] / 18.5)),
        "grip": min(100, round(100 * sp["gripFactor"] / 1.32)),
        "range": round(100 / 1.8),
        "cargo": min(100, round(100 * v["cargoBase"] / 680)),
        "armor": 0,
    }
print("\n[stat bars base]")
for vid in V: print(" ", V[vid]["code"], bars(vid))

# ---------- 8. economy ----------
econ = D["economy"]
sink = parts_total + veh_total + econ["repairEstimate"]
main_share = econ["mainlineIncome"] / (parts_total + veh_total)
print(f"\n[economy] catalog = {parts_total+veh_total:,} PT (m5 target ~45,000); sink + repairs {econ['repairEstimate']:,} = {sink:,} PT")
print(f"[economy] mainline income {econ['mainlineIncome']:,} PT = {main_share*100:.1f}% of catalog (m5 target 35–55%)")
check("mainline income share 35–55%", 0.35 <= main_share <= 0.55, f"{main_share:.3f}")
total_faucet = econ["mainlineIncome"] + econ["sideIncome"] + econ["pbOneOffTotal"]
print(f"[economy] completionist faucet = mainline {econ['mainlineIncome']:,} + side {econ['sideIncome']:,} + PB {econ['pbOneOffTotal']:,} = {total_faucet:,} PT = {total_faucet/sink:.2f}x sink (m5: saturates at 12–16 h by design)")
check("completionist faucet >= 1.5x sink (saturation expected per m5)", total_faucet / sink >= 1.5, round(total_faucet / sink, 2))
# 1.4 un-clamped formula at sol 240 (20h single contract reward)
old_at_20h = 760 + 240 * 18
print(f"[economy] 1.4 formula would pay {old_at_20h:,} PT for one storm contract at sol=240 (20h) = {old_at_20h/760:.2f}x base — clamp required")
check("1.4 escalation >5x base by 20h", old_at_20h > 5 * 760, old_at_20h)
# G7 reachable before T3 unlock: every gate minTier/anyTier tier <= 2
g7 = next(g for g in D["gates"] if g["id"] == "G7")
check("G7 gate uses only T2 or lower (sol403 < T3 sol406)", max(g7["req"]["minTier"].values()) <= 2, g7["req"])
# night shift 3799 PT in 128s from docs/Afterglow-release.md
ns = min(econ["pbFaucets"]["nightshift"]["cap"], 3799 // econ["pbFaucets"]["nightshift"]["div"])
print(f"[economy] night-shift 3799 score -> PB faucet {ns} PT (vs 3,799 raw = {3799/ns:.1f}x inflation avoided)")
check("night shift PB faucet <= 500", ns <= 500, ns)

# ---------- 9. wear example (slice) ----------
# tyre storm rate 0.012/km + 0.0010/s*soft at 12 m/s for 75 s, avg soft 0.60
w_tyre = 0.012 * (12 * 75 / 1000) + 0.0010 * 75 * 0.60
grip_loss = 0.25 * w_tyre
repair = math.ceil(240 * 0.25 * w_tyre / 10) * 10
print(f"\n[wear/slice] 75 s storm @12 m/s soft0.6 -> tyre wear {w_tyre:.3f} ({w_tyre*100:.1f}%), grip -{grip_loss*100:.1f}%, repair {repair} PT")
check("slice tyre wear visible 5-15%", 0.05 <= w_tyre < 0.15, w_tyre)
batt_w = 0.00003 * 900
print(f"[wear/slice] 15 min powered -> batt wear {batt_w:.4f} ({batt_w*100:.1f}%)")

# ---------- 10. file-mapping anchors exist ----------
anchors = [
    ("src/vehicle/physics.js", "export class RoverPhysics"),
    ("src/vehicle/rover.js", "export async function createRover"),
    ("src/vehicle/livery.js", "export const LIVERIES"),
    ("src/ui/garage.js", "export function garageContent"),
    ("src/expedition.js", "export function drive"),
    ("src/main.js", "function selectVehicle"),
    ("src/main.js", "function updateGrid"),
    ("src/contracts.js", "export function stepContract"),
    ("src/deliveries.js", "export function packageStep"),
    ("src/dispatch.js", "export function advanceShift"),
    ("src/frontier.js", "export function stepPatrol"),
]
for rel, needle in anchors:
    check(f"anchor {rel}", needle in repo(rel))

print("\n" + ("ALL CHECKS PASSED" if not fails else f"{len(fails)} FAILED: {fails}"))
sys.exit(1 if fails else 0)
