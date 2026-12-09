// Starbase buildings - Blender-modeled high-quality assets
// All structures are now detailed GLB models, not simple geometry primitives

import * as THREE from 'three';
import { loadModel } from './assets.js';

// ── Materials ───────────────────────────────────────────────────────────────────
const MATS = {
  steel: new THREE.MeshStandardMaterial({ color: 0x8a8580, roughness: 0.50, metalness: 0.75 }),
  dark: new THREE.MeshStandardMaterial({ color: 0x2a2825, roughness: 0.70, metalness: 0.60 }),
  concrete: new THREE.MeshStandardMaterial({ color: 0x7a7570, roughness: 0.90, metalness: 0.05 }),
  rust: new THREE.MeshStandardMaterial({ color: 0x8a4a20, roughness: 0.85, metalness: 0.40 }),
  accent: new THREE.MeshStandardMaterial({ color: 0xd95a1a, roughness: 0.40, metalness: 0.30 }),
  tank: new THREE.MeshStandardMaterial({ color: 0xbfc0c2, roughness: 0.25, metalness: 0.85 }),
  tankDark: new THREE.MeshStandardMaterial({ color: 0x9a9b9d, roughness: 0.30, metalness: 0.80 }),
  tent: new THREE.MeshStandardMaterial({ color: 0xbfbab5, roughness: 0.60, metalness: 0.20 }),
  light: new THREE.MeshStandardMaterial({ color: 0xfff0e0, roughness: 0.30, emissive: 0x665540, emissiveIntensity: 0.6 }),
};

// ── Build all Starbase structures ───────────────────────────────────────────────
export async function createStarbase(scene) {
  const structures = {};

  // Load Blender-modeled assets
  const [productionTent, highBay] = await Promise.all([
    loadModel('production_tent'),
    loadModel('high_bay'),
  ]);

  // Production Tent (Starfactory)
  structures.production = productionTent.clone();
  structures.production.position.set(0, 0, 40);
  structures.production.scale.setScalar(1.0);
  scene.add(structures.production);

  // Integration High Bay
  structures.highBay = highBay.clone();
  structures.highBay.position.set(45, 0, 30);
  structures.highBay.scale.setScalar(1.0);
  scene.add(structures.highBay);

  // Roads
  const roadMat = new THREE.MeshStandardMaterial({ color: 0x403830, roughness: 0.95, metalness: 0.05 });

  // Main north-south road
  const road1 = new THREE.Mesh(
    new THREE.BoxGeometry(10, 0.3, 180),
    roadMat
  );
  road1.position.set(0, 0.15, -10);
  road1.receiveShadow = true;
  scene.add(road1);

  // East-west roads
  for (const z of [-60, 20]) {
    const road = new THREE.Mesh(
      new THREE.BoxGeometry(140, 0.3, 8),
      roadMat
    );
    road.position.set(0, 0.15, z);
    road.receiveShadow = true;
    scene.add(road);
  }

  return structures;
}
