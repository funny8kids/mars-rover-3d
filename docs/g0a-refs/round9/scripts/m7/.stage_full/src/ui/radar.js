// Minimap radar — a small circular display showing nearby points of interest.
// Renders to a canvas element positioned in the HUD. The plate (terrain, streets)
// is baked once; only the live layer (rover, pads, samples) updates per frame.

import { ZONES, ISLAND } from '../config.js';
import { heightAt } from '../world/height.js';
import { STREETS, STREET_HW } from '../world/plan.js';

const RADAR_R = 70;
const SIZE = 150;
const HALF = SIZE / 2;
const SCALE = HALF / RADAR_R;

export function createRadar() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = SIZE;
  canvas.id = 'radar';
  canvas.style.cssText = `position:fixed;left:18px;bottom:18px;z-index:31;
    width:${SIZE}px;height:${SIZE}px;border-radius:50%;
    border:1px solid rgba(255,150,60,.28);background:rgba(8,10,16,.62);
    backdrop-filter:blur(6px);pointer-events:none`;

  const ctx = canvas.getContext('2d');

  // Bake the plate: terrain hillshade + streets
  const plate = document.createElement('canvas');
  plate.width = plate.height = SIZE;
  const pctx = plate.getContext('2d');
  bakePlate(pctx);

  let visible = false;

  function draw(state) {
    if (!visible) return;
    const { px, pz, yaw, pads, samples, objective } = state;

    ctx.clearRect(0, 0, SIZE, SIZE);

    // Clip to circle
    ctx.save();
    ctx.beginPath();
    ctx.arc(HALF, HALF, HALF - 1, 0, Math.PI * 2);
    ctx.clip();

    // Draw plate centered on rover
    const ox = HALF - px * SCALE;
    const oz = HALF - pz * SCALE;
    ctx.drawImage(plate, ox, oz);

    // Draw pads
    for (const pad of pads) {
      const dx = (pad.x - px) * SCALE;
      const dz = (pad.z - pz) * SCALE;
      if (dx * dx + dz * dz > (HALF - 8) * (HALF - 8)) continue;
      const sx = HALF + dx, sz = HALF + dz;
      ctx.fillStyle = pad.online !== false ? '#5fd4e8' : '#7a6a58';
      ctx.beginPath();
      ctx.arc(sx, sz, 3, 0, Math.PI * 2);
      ctx.fill();
    }

    // Draw samples
    for (const s of samples) {
      if (s.taken) continue;
      const dx = (s.x - px) * SCALE;
      const dz = (s.z - pz) * SCALE;
      if (dx * dx + dz * dz > (HALF - 8) * (HALF - 8)) continue;
      const sx = HALF + dx, sz = HALF + dz;
      ctx.fillStyle = '#8ee06a';
      ctx.beginPath();
      ctx.arc(sx, sz, 2.5, 0, Math.PI * 2);
      ctx.fill();
    }

    // Draw objective
    if (objective) {
      const dx = (objective.x - px) * SCALE;
      const dz = (objective.z - pz) * SCALE;
      const dist2 = dx * dx + dz * dz;
      if (dist2 > (HALF - 8) * (HALF - 8)) {
        // Clamp to edge
        const d = Math.sqrt(dist2);
        const f = (HALF - 8) / d;
        ctx.fillStyle = '#ffbe5c';
        ctx.beginPath();
        ctx.arc(HALF + dx * f, HALF + dz * f, 4, 0, Math.PI * 2);
        ctx.fill();
      } else {
        ctx.fillStyle = '#ffbe5c';
        ctx.beginPath();
        ctx.arc(HALF + dx, HALF + dz, 4, 0, Math.PI * 2);
        ctx.fill();
      }
    }

    // Draw rover (centre triangle pointing in heading direction)
    ctx.save();
    ctx.translate(HALF, HALF);
    ctx.rotate(-yaw);
    ctx.fillStyle = '#fff';
    ctx.beginPath();
    ctx.moveTo(0, -5);
    ctx.lineTo(-3, 3);
    ctx.lineTo(3, 3);
    ctx.closePath();
    ctx.fill();
    ctx.restore();

    // Range rings
    ctx.strokeStyle = 'rgba(255,150,60,.15)';
    ctx.lineWidth = 0.5;
    for (const r of [30, 60]) {
      ctx.beginPath();
      ctx.arc(HALF, HALF, r * SCALE, 0, Math.PI * 2);
      ctx.stroke();
    }

    ctx.restore();
  }

  function show(v) {
    visible = v;
    canvas.style.display = v ? 'block' : 'none';
  }

  show(false);
  return { canvas, draw, show };
}

function bakePlate(ctx) {
  // Simple terrain hillshade
  const gs = SIZE;
  const cell = (RADAR_R * 2) / (gs - 1);
  for (let j = 0; j < gs; j++) {
    const z = -RADAR_R + j * cell;
    for (let i = 0; i < gs; i++) {
      const x = -RADAR_R + i * cell;
      const h = heightAt(x, z);
      // Simple brightness from height
      const b = Math.max(20, Math.min(80, 30 + h * 4));
      ctx.fillStyle = `rgb(${b * 1.2},${b * 0.9},${b * 0.7})`;
      ctx.fillRect(i, j, 1, 1);
    }
  }

  // Draw streets
  ctx.strokeStyle = 'rgba(200,180,150,.3)';
  ctx.lineWidth = 2;
  for (const st of STREETS) {
    ctx.beginPath();
    ctx.moveTo((st.ax + RADAR_R) * SCALE, (st.az + RADAR_R) * SCALE);
    ctx.lineTo((st.bx + RADAR_R) * SCALE, (st.bz + RADAR_R) * SCALE);
    ctx.stroke();
  }

  // District labels (very small)
  ctx.font = '7px sans-serif';
  ctx.fillStyle = 'rgba(200,180,150,.4)';
  ctx.textAlign = 'center';
  for (const [key, z] of Object.entries(ZONES)) {
    if (key === 'wild' || key === 'roadster') continue;
    const x = (z.pos[0] + RADAR_R) * SCALE;
    const z2 = (z.pos[1] + RADAR_R) * SCALE;
    if (x > 10 && x < SIZE - 10 && z2 > 10 && z2 < SIZE - 10) {
      ctx.fillText(key.slice(0, 4), x, z2);
    }
  }
}
