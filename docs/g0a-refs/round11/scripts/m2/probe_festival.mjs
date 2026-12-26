#!/usr/bin/env node
// Pure computeFestivalMounts probe on the default plan (no GLB needed).
import { loadCandidate, OUT } from './_glb.mjs';
import path from 'node:path';
const M = await loadCandidate(process.argv[2] || path.join(OUT, 'out', 'megacity.js'));
const lay = M.computeRound8Layout(M.DEFAULT_PLAN);
const mounts = M.computeFestivalMounts(M.DEFAULT_PLAN, lay);
const byNode = {}; const byHost = {};
for (const m of mounts) { byNode[m.node] = (byNode[m.node]||0)+1; byHost[m.host] = (byHost[m.host]||0)+1; }
console.log('count', mounts.length, 'byNode', JSON.stringify(byNode));
console.log('byHost', JSON.stringify(byHost));
for (const m of mounts) console.log(m.name.padEnd(42), m.node.padEnd(12), 'host', String(m.host).padEnd(14), 'world', [m.x,m.y,m.z].map(v=>v.toFixed(1)).join(', '));
// std tier
const planStd = JSON.parse(JSON.stringify(M.DEFAULT_PLAN));
const layStd = (() => { const p = { ...M.DEFAULT_PLAN }; return lay; })();
const mountsStd = M.computeFestivalMounts(M.DEFAULT_PLAN, lay);
console.log('plan.festivalKit', JSON.stringify(M.DEFAULT_PLAN.festivalKit), 'nightGlow', JSON.stringify(M.DEFAULT_PLAN.nightGlow));
console.log('exports', ['computeFestivalMounts','FESTIVAL_ASSET','FESTIVAL_NODE_NAMES','FESTIVAL_ANCHORS','FESTIVAL_MOUNT_TABLE','GLOW_GROUPS','GLOW_TUNE_KEYS','GLOW_TUNE_DEFAULT','GLOW_DUSK','NIGHT_GLOW_DEFAULT','glowClamp','nightGlowWeight'].map(k => k + ':' + (typeof M[k])));
