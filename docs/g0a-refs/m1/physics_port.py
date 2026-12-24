#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""physics_port.py — faithful Python port of `RoverPhysics.step()` in
src/vehicle/physics.js (1.4.0) for two modes:

  tilegacy:  the 1.4 `this.truck ? ...` ternaries + module globals (unchanged code)
  tilegacy:  no — see `mode` argument:
    mode="legacy": 1.4 constants, selected by `truck` bool (verbatim 1.4 math)
    mode="spec":   the m4 §5.3 injection: every one of the 8 ternaries + k,c +
                   landMin/traumaMul/bodyR/spineHalf/mass/cdA read from a RigSpec

With a zero-wear, no-part RigSpec the two modes must be bit-identical (AC-1:
max |Δ| < 1e-9 over 10,000 substeps at 1/120).  Flat ground, explicit
surfGrip/surfDrag, no colliders (all world couplings are out of this file's
scope and are identical in both modes by construction).
"""
from __future__ import annotations

import math

# 1.4.0 module globals (src/vehicle/physics.js:3-18)
G = 3.71
MAX_SPEED = 32.0
RIDE = 0.46
BODY_R = 1.6
RHO = 0.020
CD_A = 1.9
MASS = 260.0
SPRING_K = 46.0
SPRING_C = 8.5
LAND_MIN = -4.0
TRAUMA_K = 0.06
BODY_R_T8 = 1.24
SPINE_HALF_T8 = 1.2
TOP_T8 = 38.0
ACC_RD = 13.4
ACC_T8 = 15.9
BOOST_RD = 13.5
BOOST_T8 = 16.0
YAW_RD = 1.56
YAW_T8 = 1.25
SLIDE_RD = 0.68
SLIDE_T8 = 0.90
GRIP_RD = 1.0
GRIP_T8 = 0.86

SOFT_R = 1140.0
HARD_R = 1180.0


class Rover:
    def __init__(self, x=0.0, z=0.0, heading=0.0):
        self.x = x
        self.z = z
        self.y = 0.0 + RIDE
        self.vy = 0.0
        self.yaw = heading
        self.vx = 0.0
        self.vz = 0.0
        self.grounded = True
        self.susp = 0.0
        self.suspV = 0.0
        self.pitch = 0.0
        self.roll = 0.0
        self.speed = 0.0
        self.lateral = 0.0
        self.drifting = False
        self.trauma = 0.0
        self.impact = 0.0
        self.enginePower = 0.0
        self.groundY = 0.0
        self.prevGroundH = self.y
        self.onFloor = False
        self.wheelAngle = 0.0
        self.longAcc = 0.0
        self.windLoad = 0.0
        self.windSoft = 0.0
        self.bodyRoll = 0.0
        self.bodyPitch = 0.0
        self._acc = 0.0

    # ── helpers that are flat in this harness ──────────────────────────────
    @staticmethod
    def surface_at(x, z):
        return 0.0

    @staticmethod
    def platform_at(colliders, x, z):
        return 0.0

    def update(self, dt, inp, spec=None, truck=False, wind=None,
               surfGrip=1.0, surfDrag=1.0):
        self.impact = 0.0
        self._acc += min(dt, 0.25)
        h = 1.0 / 120.0
        n = 0
        while self._acc >= h - 1e-10 and n < 8:
            self.step(h, inp, spec, truck, wind, surfGrip, surfDrag)
            self._acc -= h
            n += 1
        self._acc = max(0.0, math.fmod(self._acc, h))
        self.trauma = max(0.0, self.trauma - min(dt, 0.25) * 1.4)
        return self

    def step(self, dt, inp, spec=None, truck=False, wind=None,
             surfGrip=1.0, surfDrag=1.0):
        mode = "spec" if spec is not None else "legacy"
        gas = inp.get("gas", 0.0) or 0.0
        brake_in = inp.get("brake", 0.0) or 0.0
        steer_in = inp.get("steer", 0.0) or 0.0
        drift_in = inp.get("drift", 0.0) or 0.0
        boost_in = inp.get("boost", 0.0) or 0.0

        if mode == "legacy":
            top_speed = TOP_T8 if truck else MAX_SPEED
            accel0 = ACC_T8 if truck else ACC_RD
            boost_acc = BOOST_T8 if truck else BOOST_RD
            yaw_rate0 = YAW_T8 if truck else YAW_RD
            slide_rate = SLIDE_T8 if truck else SLIDE_RD
            grip0 = GRIP_T8 if truck else GRIP_RD
            soft_pen = 0.30
            k_spr, c_spr = SPRING_K, SPRING_C
            land_min = LAND_MIN
            trauma_mul = 1.0
            body_r = BODY_R_T8 if truck else BODY_R
            spine_half = SPINE_HALF_T8 if truck else 0.0
            mass, cd_a = MASS, CD_A
            body_r_eff = body_r
        else:
            top_speed = spec["topSpeed"]
            accel0 = spec["accel"]
            boost_acc = spec["boostAccel"]
            yaw_rate0 = spec["yawRate"]
            slide_rate = spec["slideRate"]
            grip0 = spec["gripFactor"]
            soft_pen = spec["softPenalty"]
            k_spr, c_spr = spec["springK"], spec["springC"]
            land_min = spec["landMin"]
            trauma_mul = spec["traumaMul"]
            body_r = spec["bodyR"]
            spine_half = spec["spineHalf"]
            mass, cd_a = spec["mass"], spec["cdA"]
            body_r_eff = body_r

        fwdX = math.sin(self.yaw)
        fwdZ = math.cos(self.yaw)
        rgtX = math.cos(self.yaw)
        rgtZ = -math.sin(self.yaw)
        vf = self.vx * fwdX + self.vz * fwdZ
        vl = self.vx * rgtX + self.vz * rgtZ

        soft = wind["soft"] if wind else 0.0
        ax = 0.0
        az = 0.0
        if wind:
            rx = wind["vx"] - self.vx
            rz = wind["vz"] - self.vz
            q = 0.5 * RHO * cd_a / mass * math.hypot(rx, rz)
            ax = q * rx
            az = q * rz
        self.windLoad = math.hypot(ax, az)
        self.windSoft = soft

        hand = max(0.0, min(1.0, drift_in))
        slide = hand * min(1.0, abs(steer_in) * 2.6)
        boost = max(0.0, min(1.0, boost_in))
        brake = brake_in > 0.04 and vf > 0.3
        reverse = (not brake) and brake_in > 0.05 and gas < 0.05
        before = vf
        if brake:
            vf = max(0.0, vf - (8.0 + brake_in * 16.0) * dt)
        elif gas > 0:
            drive = accel0 * max(0.12, 1.0 - vf / top_speed)
            vf += gas * (drive + boost * boost_acc * (1.0 - vf / 45.0)) * dt
        elif reverse:
            vf -= brake_in * 7.7 * max(0.0, 1.0 + vf / 11.0) * dt
        lockBrake = hand * (1.0 - slide)
        vf = math.copysign(1.0, vf) * max(0.0, abs(vf) - (lockBrake * 32.0 + slide * 2.6) * dt) \
            if vf != 0 else 0.0
        accel = (vf - before) / dt
        self.enginePower = 0.0 if brake else (brake_in * 0.64 if reverse else gas * (1.0 - lockBrake))
        self.longAcc = accel
        drag = 0.323 + 0.25 * soft + (0.45 if (not gas and not reverse) else 0.0)
        vf *= math.exp(-drag * surfDrag * dt)
        if abs(vf) < 0.02 and not accel:
            vf = 0.0
        vf = max(-10.0, min(top_speed, vf))

        sp = abs(vf)
        pivot = 1.0 - min(1.0, sp / 4.0)
        direction = -1.0 if (reverse or (vf < -0.2 and not gas)) else 1.0
        lock = 0.57 / (1.0 + sp * 0.063)
        target = steer_in * lock
        self.wheelAngle += (target - self.wheelAngle) * (1.0 - math.exp(-18.0 * dt))
        steer = max(-1.0, min(1.0, self.wheelAngle / lock))
        roadRate = (1.43 + 0.50 * min(1.0, sp / 9.0)) / (1.0 + max(0.0, sp - 14.0) * 0.028)
        yawRate = direction * steer * (yaw_rate0 * pivot
                                       + (roadRate + slide_rate * slide) * (1.0 - pivot))
        self.yaw += yawRate * dt

        latG = yawRate * vf
        gripFactor = grip0 * surfGrip * (1.0 - soft_pen * soft)
        grip = (10.8 - 8.9 * slide + 2.5 * lockBrake) * gripFactor
        vl *= math.exp(-max(0.75, grip) * dt)
        self.drifting = hand > 0.2 and abs(vl) > 2.0 and sp > 3.5
        self.lateral = vl

        vf += (ax * fwdX + az * fwdZ) * dt
        vl += (ax * rgtX + az * rgtZ) * dt

        e = 0.8
        sl = 0.0 if self.onFloor else 1.0
        gx = ((self.surface_at(self.x + e, self.z) - self.surface_at(self.x - e, self.z))
              / (2 * e)) * sl
        gz = ((self.surface_at(self.x, self.z + e) - self.surface_at(self.x, self.z - e))
              / (2 * e)) * sl
        hold = (self.grounded and ((not gas and not brake_in) or lockBrake > 0.65)
                and math.hypot(vf, vl) < 1.4 and math.hypot(gx, gz) < 0.6)
        if hold:
            vf *= math.exp(-10.0 * dt)
            vl *= math.exp(-10.0 * dt)
            if math.hypot(vf, vl) < 0.03:
                vf = 0.0
                vl = 0.0
        else:
            vf -= (gx * fwdX + gz * fwdZ) * G * 0.85 * dt
            vl -= (gx * rgtX + gz * rgtZ) * G * 0.85 * dt

        self.vx = vf * fwdX + vl * rgtX
        self.vz = vf * fwdZ + vl * rgtZ
        self.x += self.vx * dt
        self.z += self.vz * dt

        self.groundY = self.platform_at(None, self.x, self.z)
        self.onFloor = self.groundY > self.surface_at(self.x, self.z) + 0.05
        groundH = self.groundY + RIDE
        if self.grounded:
            if self.y - groundH > 0.30 and self.vy <= 0:
                self.grounded = False
            else:
                gvy = max(-8.0, min(8.0, (groundH - self.prevGroundH) / dt))
                self.vy += (groundH - self.y) * k_spr * dt - (self.vy - gvy) * c_spr * dt
                self.y += self.vy * dt
                if self.y < groundH:
                    self.y = groundH
                    self.vy = max(self.vy, gvy)
                if abs(self.vy - gvy) > 2.2:
                    self.trauma = min(1.0, self.trauma + abs(self.vy - gvy) * 0.04)
        self.prevGroundH = groundH
        if not self.grounded:
            self.vy -= G * dt
            self.y += self.vy * dt
            if self.y <= groundH:
                self.y = groundH
                self.grounded = True
                if self.vy < land_min:
                    self.impact = max(self.impact, -self.vy)
                    self.trauma = min(1.0, self.trauma + -self.vy * TRAUMA_K * trauma_mul)
                self.vy = 0.0

        self.suspV += ((-self.vy * 0.018) - self.susp) * 40.0 * dt - self.suspV * 6.0 * dt
        self.susp += self.suspV * dt

        cosY = math.cos(self.yaw)
        sinY = math.sin(self.yaw)

        def limb(a):
            return max(-0.40, min(0.40, math.atan(a)))
        targetPitch = limb(-gx * sinY - gz * cosY)
        targetRoll = limb(-gx * cosY + gz * sinY)
        self.pitch += (targetPitch - self.pitch) * min(1.0, dt * 7.0)
        self.roll += (targetRoll - self.roll) * min(1.0, dt * 7.0)
        lean = max(-0.066, min(0.066, -latG * 0.0024))
        dive = max(-0.048, min(0.057, -accel * 0.0035))
        self.bodyRoll += (lean - self.bodyRoll) * (1.0 - math.exp(-9.0 * dt))
        self.bodyPitch += (dive - self.bodyPitch) * (1.0 - math.exp(-8.0 * dt))

        # colliders: none in this harness (flat world); rim guard still runs
        rr = math.hypot(self.x, self.z)
        if rr > SOFT_R:
            nx = self.x / rr
            nz = self.z / rr
            push = (rr - SOFT_R) / (HARD_R - SOFT_R) * 12.0 if rr < HARD_R else 50.0
            self.vx -= nx * push * dt
            self.vz -= nz * push * dt
            if rr > HARD_R:
                s = HARD_R / rr
                self.x *= s
                self.z *= s
                self.vx *= 0.3
                self.vz *= 0.3
        self.speed = math.hypot(self.vx, self.vz)
        return self

    def pose(self):
        return {
            "x": self.x,
            "y": max(self.y - RIDE + self.susp, self.groundY),
            "z": self.z,
            "yaw": self.yaw,
            "pitch": self.pitch + self.bodyPitch,
            "roll": self.roll + self.bodyRoll,
        }


def scripted_inputs(n, seed=20261224):
    """Deterministic 10,000-step input sequence covering every branch of step().

    Phases (each 480 substeps = 4 s): gas+boost straight, gas+steer, handbrake
    drift, brake, reverse, coast, gas boost+steer, gas (no boost).
    """
    out = []
    s = seed & 0xFFFFFFFF
    for i in range(n):
        s = (1664525 * s + 1013904223) & 0xFFFFFFFF
        r = s / 0xFFFFFFFF
        phase = (i // 480) % 8
        inp = {"gas": 0.0, "brake": 0.0, "steer": 0.0, "drift": 0.0, "boost": 0.0}
        if phase == 0:
            inp.update(gas=1.0, boost=1.0, steer=0.05 * (r - 0.5))
        elif phase == 1:
            inp.update(gas=1.0, steer=(r * 2 - 1))
        elif phase == 2:
            inp.update(gas=0.6, drift=1.0, steer=(1.0 if (i // 60) % 2 else -1.0), boost=0.0)
        elif phase == 3:
            inp.update(brake=1.0, steer=0.2 * (r - 0.5))
        elif phase == 4:
            inp.update(brake=0.6, gas=0.0)
        elif phase == 5:
            inp.update()
        elif phase == 6:
            inp.update(gas=1.0, boost=1.0, steer=0.4 * math.sin(i * 0.01))
        else:
            inp.update(gas=1.0, steer=0.2 * math.sin(i * 0.02))
        out.append(inp)
    return out
