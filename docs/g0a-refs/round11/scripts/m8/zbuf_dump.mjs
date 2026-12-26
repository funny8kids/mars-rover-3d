// zbuf_dump.mjs — dump exact megacity (std) depth buffers at 1280×720 for the CPU composite
// preview (scripts/preview_composite.py). Buffers: audits/zbuf_<view>_<mode>.f32 (NDC z, float32).
import path from 'node:path'; import fs from 'node:fs';
import { buildWorldTris, rasterize, cameraFromPose } from './raster_lib.mjs';
const OUT = path.dirname(path.dirname(new URL(import.meta.url).pathname));
const W = 1280, H = 720;
const { positions, indices, triCount } = await buildWorldTris('std');
const poses = JSON.parse(fs.readFileSync(path.join(OUT, 'audits', 'cam_poses_r9.json'), 'utf8'));
const targets = [['start', 'photo', 55], ['hub', 'photo', 55], ['site_n', 'photo', 55], ['site_s', 'photo', 55], ['site_e', 'photo', 55], ['site_w', 'photo', 55], ['start', 'chase', 56], ['hub', 'chase', 56]];
const meta = { W, H, tris: triCount, buffers: [] };
for (const [v, mode, fov] of targets) {
  const rec = poses[v][mode];
  const cam = cameraFromPose(rec, mode === 'photo' ? 55 : rec.fov);
  const t0 = Date.now();
  const zb = rasterize(cam, positions, indices, W, H);
  const file = `zbuf_${v}_${mode}.f32`;
  fs.writeFileSync(path.join(OUT, 'audits', file), Buffer.from(zb.buffer));
  meta.buffers.push({ view: v, mode, file, fov: cam.fov, aspect: cam.aspect, near: cam.near, far: cam.far, pos: rec.pos, quat: rec.quat, ms: Date.now() - t0 });
  console.error('raster', v, mode, Date.now() - t0, 'ms');
}
fs.writeFileSync(path.join(OUT, 'audits', 'zbuf_meta.json'), JSON.stringify(meta, null, 1));
console.log(JSON.stringify(meta.buffers.map(b => [b.view, b.mode, b.file, b.ms])));
