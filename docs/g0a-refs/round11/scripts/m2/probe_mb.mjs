import { loadCandidate, OUT } from './_glb.mjs';
import path from 'node:path';
const M = await loadCandidate(path.join(OUT, 'out', 'megacity.js'));
const lay = M.computeRound8Layout(M.DEFAULT_PLAN);
for (const b of lay.megablocks) console.log(b.name, b.node, 'r', Math.hypot(b.x, b.z).toFixed(0), 'az', (Math.atan2(b.z, b.x) * 180 / Math.PI).toFixed(0), 'y', b.y);
