// Shared staging: symlink repo/src into a private stage with our megacity copy (if any).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
export const REPO = path.resolve(process.cwd(), '..', '..', '..');
export function stageSrc(stageDir, overrideRel = null, overrideFile = null) {
  fs.rmSync(stageDir, { recursive: true, force: true });
  const src = path.join(REPO, 'src');
  const walk = (dir, rel) => {
    const d = path.join(stageDir, 'src', rel);
    fs.mkdirSync(d, { recursive: true });
    for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
      const sp = path.join(dir, e.name);
      const dp = path.join(d, e.name);
      if (e.isDirectory()) walk(sp, rel ? path.join(rel, e.name) : e.name);
      else fs.symlinkSync(sp, dp);
    }
  };
  walk(src, '');
  let target = path.join(stageDir, 'src', overrideRel || 'world/megacity.js');
  if (overrideFile) {
    fs.rmSync(target, { force: true });
    fs.copyFileSync(overrideFile, target);
  }
  return target;
}
