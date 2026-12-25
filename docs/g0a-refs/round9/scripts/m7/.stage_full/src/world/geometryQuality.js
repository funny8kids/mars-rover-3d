// Scene-quality gate. Hero silhouettes must come from authored GLBs or an explicitly named runtime
// surface. A proxy is allowed during construction only when it carries rsbProxy and a replacement
// id. The gate removes those proxies before the first playable frame and reports any anonymous
// primitive that still needs an art pass.
const PRIMITIVES = new Set(['BoxGeometry', 'SphereGeometry', 'CylinderGeometry', 'ConeGeometry', 'DodecahedronGeometry', 'IcosahedronGeometry', 'OctahedronGeometry']);

export function enforceGeometryQuality(scene) {
  const culled = [], warnings = [];
  scene.traverse(o => {
    if (!o.isMesh || !o.geometry) return;
    const explicit = o.userData?.rsbProxy;
    if (explicit) {
      o.visible = false;
      culled.push({ name: o.name || 'unnamed proxy', replacement: explicit === true ? 'none' : explicit });
      return;
    }
    const n = `${o.name || ''} ${(o.userData?.rsbPurpose || '')}`.toLowerCase();
    if (/proxy|placeholder|stand[- ]?in|fuzzy|rough/.test(n)) {
      o.visible = false;
      culled.push({ name: o.name || 'unnamed', replacement: o.userData?.rsbReplacement || 'none' });
      return;
    }
    if (PRIMITIVES.has(o.geometry.type) && !o.userData?.rsbPurpose && !o.userData?.rsbAuthored) {
      warnings.push({ name: o.name || 'unnamed', geometry: o.geometry.type });
    }
  });
  return { culled, warnings, ok: culled.length === 0 && warnings.length === 0 };
}

export function tagAuthored(root, purpose) {
  root?.traverse(o => { if (o.isMesh) o.userData.rsbAuthored = purpose || 'authored asset'; });
  return root;
}
