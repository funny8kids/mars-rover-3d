import { ISLAND } from '../config.js';
import {tr} from '../expedition.js';
import {surfaceAt} from '../world/height.js';
// Advanced Drone flight system with independent controls
// Separate physics, camera, and input handling from rover
import * as THREE from 'three';
import { loadModel, cloneModel } from '../world/assets.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

export class Drone {
  constructor(scene, camera) {
    this.scene = scene;
    this.camera = camera;
    this.active = false;
    
    // Position and physics
    this.position = new THREE.Vector3(0, 50, 0);
    this.velocity = new THREE.Vector3();
    this.acceleration = new THREE.Vector3();
    
    // Rotation (yaw, pitch, roll)
    this.yaw = 0;      // Horizontal rotation
    this.pitch = 0;    // Vertical tilt
    this.roll = 0;     // Side tilt
    
    // Flight parameters
    this.speed = 0;
    this.maxSpeed = 80;
    this.accelForce = 50; // Increased from 35 for more responsive flight
    this.drag = 0.90; // Reduced from 0.92 for less resistance
    this.liftForce = 20; // Increased from 15 for better climb
    this.gravity = 9.8;
    
    // Camera control
    this.cameraYaw = 0;
    this.cameraPitch = 0.3;
    this.cameraDistance = 12;
    this.cameraSensitivity = 0.003;
    
    // Input state
    this.inputState = {
      forward: 0,
      backward: 0,
      left: 0,
      right: 0,
      up: 0,
      down: 0,
      rollLeft: 0,
      rollRight: 0
    };
    
    // Drone model (will be loaded asynchronously)
    this.mesh = null;
    this.rotors = [];
    this.leds = [];
    
    // Mouse control
    this.mouseEnabled = false;
    this.setupMouseControl();
    document.addEventListener('pointerlockchange',()=>this.mouseEnabled=!!document.pointerLockElement);
    
    // Load the detailed drone model
    this.loadDroneModel();
  }
  
  async loadDroneModel() {
    try {
      const model = await loadModel('drone');
      this.mesh = cloneModel(model);
      this.mesh.visible = false;
      this.scene.add(this.mesh);
      
      // Find rotors and LEDs for animation - use material names since object names may be empty
      this.mesh.traverse((child) => {
        if (child.isMesh) {
          const matName = child.material?.name || '';
          if (matName.includes('rotor')) {
            this.rotors.push(child);
          } else if (matName.includes('led')) {
            this.leds.push(child);
          }
        }
      });
      
      console.log('Drone model loaded:', this.rotors.length, 'rotors,', this.leds.length, 'LEDs');
    } catch (e) {
      console.error('Failed to load drone model:', e);
      // Fallback to simple geometry
      this.mesh = this.createFallbackDroneMesh();
      this.mesh.visible = false;
      this.scene.add(this.mesh);
    }
  }
  
  createFallbackDroneMesh() {
    const group = new THREE.Group();

    // RETAINED RUNTIME PRIMITIVE — emergency fallback when the authored GLB cannot load.
    const body = new THREE.Mesh(new RoundedBoxGeometry(1.5, .34, 1.5, .16, 3),
      new THREE.MeshStandardMaterial({color:0x17242d,roughness:.28,metalness:.86}));
    group.add(body);
    // RETAINED RUNTIME PRIMITIVE — the fallback still needs a readable sensor canopy.
    const canopy = new THREE.Mesh(new RoundedBoxGeometry(.76, .22, .76, .12, 3),
      new THREE.MeshStandardMaterial({color:0x6bd8e8,roughness:.12,metalness:.45,emissive:0x0b5160,emissiveIntensity:1.2}));
    canopy.position.y=.22; group.add(canopy);
    const armMat=new THREE.MeshStandardMaterial({color:0x30434c,roughness:.38,metalness:.74});
    const rotorMat=new THREE.MeshStandardMaterial({color:0x0b1217,roughness:.22,metalness:.82});
    for(const [x,z] of [[-.95,-.95],[.95,-.95],[-.95,.95],[.95,.95]]){
      // RETAINED RUNTIME PRIMITIVE — four compact arms keep the fallback silhouette stable.
      const arm=new THREE.Mesh(new RoundedBoxGeometry(.54,.16,.16,.07,2),armMat);
      arm.position.set(x*.55,.02,z*.55); arm.rotation.y=Math.atan2(z,x); group.add(arm);
      // RETAINED RUNTIME PRIMITIVE — torus marks the rotor guard and reads at flight distance.
      const rotor=new THREE.Mesh(new THREE.TorusGeometry(.25,.035,6,16),rotorMat);
      rotor.name='fallback_rotor'; rotor.position.set(x,.13,z); rotor.rotation.x=Math.PI/2; group.add(rotor); this.rotors.push(rotor);
      // RETAINED RUNTIME PRIMITIVE — emissive position lamps communicate orientation.
      const led=new THREE.Mesh(new THREE.SphereGeometry(.055,8,6),new THREE.MeshStandardMaterial({color:0x79f7d4,emissive:0x2ee8b3,emissiveIntensity:2.4}));
      led.name='fallback_led'; led.position.set(x*.93,.16,z*.93); group.add(led); this.leds.push(led);
    }
    
    return group;
  }
  
  setupMouseControl() {
    // Mouse look when drone is active
    document.addEventListener('mousemove', (e) => {
      if (!this.active || !this.mouseEnabled) return;
      
      this.cameraYaw -= e.movementX * this.cameraSensitivity;
      this.cameraPitch -= e.movementY * this.cameraSensitivity;
      this.cameraPitch = Math.max(-Math.PI/2 + 0.1, Math.min(Math.PI/2 - 0.1, this.cameraPitch));
    });
    
    // Right click to toggle mouse look
    document.addEventListener('mousedown', (e) => {
      if (e.button === 2 && this.active && !document.body.classList.contains('covered')) {
        this.mouseEnabled = !this.mouseEnabled;
        if (this.mouseEnabled) {
          document.body.requestPointerLock()?.catch(()=>{this.mouseEnabled=false;});
        } else {
          document.exitPointerLock();
        }
      }
    });
  }
  
  activate(startPos) {
    this.active = true;
    this.mesh.visible = true;
    
    if (startPos) {
      this.position.copy(startPos);
      this.position.y += 10;
    }
    
    this.velocity.set(0, 0, 0);
    this.acceleration.set(0, 0, 0);
    this.yaw = 0;
    this.pitch = 0;
    this.roll = 0;
    
    // Reset camera angles
    this.cameraYaw = 0;
    this.cameraPitch = 0.3;
    
    this.showHUD();
    this.showControls();
  }
  
  deactivate() {
    this.active = false;
    this.mesh.visible = false;
    this.mouseEnabled = false;
    document.exitPointerLock();
    this.hideHUD();
    this.hideControls();
  }
  
  update(dt, input) {
    if (!this.active) return;
    
    // Process input
    this.processInput(input);
    
    // Calculate movement direction based on camera yaw
    const forward = new THREE.Vector3(
      -Math.sin(this.cameraYaw),
      0,
      -Math.cos(this.cameraYaw)
    );
    
    const right = new THREE.Vector3(
      Math.cos(this.cameraYaw),
      0,
      -Math.sin(this.cameraYaw)
    );
    
    // Build acceleration vector
    this.acceleration.set(0, 0, 0);
    
    // Horizontal movement
    if (this.inputState.forward > 0) {
      this.acceleration.add(forward.clone().multiplyScalar(this.accelForce * this.inputState.forward));
    }
    if (this.inputState.backward > 0) {
      this.acceleration.add(forward.clone().multiplyScalar(-this.accelForce * this.inputState.backward));
    }
    if (this.inputState.left > 0) {
      this.acceleration.add(right.clone().multiplyScalar(-this.accelForce * this.inputState.left));
    }
    if (this.inputState.right > 0) {
      this.acceleration.add(right.clone().multiplyScalar(this.accelForce * this.inputState.right));
    }
    
    // Vertical movement - automatic hover when no input
    if (this.inputState.up > 0) {
      this.acceleration.y += this.liftForce * 1.5 * this.inputState.up;
    } else if (this.inputState.down > 0) {
      this.acceleration.y -= this.liftForce * this.inputState.down;
    } else {
      // Automatic hover - counteract gravity to maintain altitude
      this.acceleration.y += this.gravity;
    }
    
    // Apply gravity
    this.acceleration.y -= this.gravity;
    
    // Apply acceleration to velocity
    this.velocity.add(this.acceleration.clone().multiplyScalar(dt));
    
    // Apply drag - only when no input to simulate air resistance
    const hasInput = this.inputState.forward > 0 || this.inputState.backward > 0 || 
                     this.inputState.left > 0 || this.inputState.right > 0 ||
                     this.inputState.up > 0 || this.inputState.down > 0;
    if (!hasInput) {
      this.velocity.multiplyScalar(Math.pow(this.drag,dt*60));
    } else {
      // Less drag when actively flying
      this.velocity.multiplyScalar(Math.pow(.98,dt*60));
    }
    
    // Clamp speed
    if (this.velocity.length() > this.maxSpeed) {
      this.velocity.normalize().multiplyScalar(this.maxSpeed);
    }
    
    // Update position
    this.position.addScaledVector(this.velocity,dt);
    const r=Math.hypot(this.position.x,this.position.z);
    if(r>ISLAND.radius){this.position.x*=ISLAND.radius/r;this.position.z*=ISLAND.radius/r;}
    const minimum=Math.max(6,surfaceAt(this.position.x,this.position.z)+3);
    if(this.position.y<minimum){this.position.y=minimum;this.velocity.y=Math.max(0,this.velocity.y);}
    
    // Ground collision
    if (this.position.y < 2) {
      this.position.y = 2;
      this.velocity.y = 0;
    }
    
    // Altitude limit
    if (this.position.y > 88) {
      this.position.y = 88;
      this.velocity.y = 0;
    }
    
    // Update mesh rotation based on velocity - more dynamic tilt
    const targetPitch = -this.velocity.z * 0.025; // Increased from 0.015
    const targetRoll = this.velocity.x * 0.025;   // Increased from 0.015
    this.pitch += (targetPitch - this.pitch) * 0.15; // Faster response
    this.roll += (targetRoll - this.roll) * 0.15;    // Faster response
    
    this.mesh.position.copy(this.position);
    this.mesh.rotation.set(this.pitch, this.cameraYaw, this.roll);
    
    // Rotate rotors based on speed
    const rotorSpeed = 1.5 + this.velocity.length() * 0.15;
    for (const rotor of this.rotors) {
      rotor.rotation.y += rotorSpeed;
    }
    
    // Blink LEDs based on flight state
    const blinkRate = 0.15;
    const blink = Math.sin(Date.now() * 0.01) > 0;
    for (const led of this.leds) {
      if (led.material) {
        led.material.emissiveIntensity = blink ? 3.0 : 1.5;
      }
    }
    
    // Update camera
    this.updateCamera();
    
    // Update speed
    this.speed = this.velocity.length();
    
    // Update HUD
    this.updateHUD();
  }
  
  processInput(input) {
    // Reset input state
    this.inputState.forward = 0;
    this.inputState.backward = 0;
    this.inputState.left = 0;
    this.inputState.right = 0;
    this.inputState.up = 0;
    this.inputState.down = 0;
    this.inputState.rollLeft = 0;
    this.inputState.rollRight = 0;
    
    // Keyboard input
    if (input.keys) {
      if (input.keys.has('KeyW') || input.keys.has('ArrowUp')) this.inputState.forward = 1;
      if (input.keys.has('KeyS') || input.keys.has('ArrowDown')) this.inputState.backward = 1;
      if (input.keys.has('KeyA') || input.keys.has('ArrowLeft')) this.inputState.left = 1;
      if (input.keys.has('KeyD') || input.keys.has('ArrowRight')) this.inputState.right = 1;
      if (input.keys.has('Space')) this.inputState.up = 1;
      if (input.keys.has('ShiftLeft') || input.keys.has('ShiftRight')) this.inputState.down = 1;
      if (input.keys.has('KeyQ')) this.inputState.rollLeft = 1;
      if (input.keys.has('KeyE')) this.inputState.rollRight = 1;
    }
  }
  
  updateCamera() {
    // Calculate target camera position based on yaw and pitch
    const targetCamX = this.position.x + Math.sin(this.cameraYaw) * Math.cos(this.cameraPitch) * this.cameraDistance;
    const targetCamY = this.position.y + Math.sin(this.cameraPitch) * this.cameraDistance + 2; // Offset up for better view
    const targetCamZ = this.position.z + Math.cos(this.cameraYaw) * Math.cos(this.cameraPitch) * this.cameraDistance;
    
    // Smooth camera follow with lerp
    const smoothFactor = 0.12;
    this.camera.position.x += (targetCamX - this.camera.position.x) * smoothFactor;
    this.camera.position.y += (targetCamY - this.camera.position.y) * smoothFactor;
    this.camera.position.z += (targetCamZ - this.camera.position.z) * smoothFactor;
    
    // Look at drone with slight offset for better framing
    const lookTarget = this.position.clone();
    lookTarget.y += 1; // Look slightly above drone center
    this.camera.lookAt(lookTarget);
    
    // Dynamic FOV based on speed
    const targetFov = 60 + (this.speed / this.maxSpeed) * 15; // 60-75 FOV range
    this.camera.fov += (targetFov - this.camera.fov) * 0.05;
    this.camera.updateProjectionMatrix();
  }
  
  showHUD() {
    let hud = document.getElementById('drone-hud');
    if (!hud) {
      hud = document.createElement('div');
      hud.id = 'drone-hud';
      hud.className = 'drone-hud';
      document.body.appendChild(hud);
    }
    hud.style.display = 'block';
  }
  
  hideHUD() {
    const hud = document.getElementById('drone-hud');
    if (hud) hud.style.display = 'none';
  }
  
  showControls() {
    let controls = document.getElementById('drone-controls');
    if (!controls) {
      controls = document.createElement('div');
      controls.id = 'drone-controls';
      controls.className = 'drone-controls';
      document.body.appendChild(controls);
    }
    controls.style.display = 'block';
  }
  
  hideControls() {
    const controls = document.getElementById('drone-controls');
    if (controls) controls.style.display = 'none';
  }
  
  updateHUD() {
    const hud = document.getElementById('drone-hud');
    if (!hud) return;
    
    const altitude = this.position.y.toFixed(0);
    const speed = this.speed.toFixed(1);
    const distance = Math.sqrt(this.position.x ** 2 + this.position.z ** 2).toFixed(0);
    const mode = this.mouseEnabled ? tr('鼠标','Mouse') : tr('键盘','Keys');
    
    hud.innerHTML = `
      <div class="drone-stat">
        <span class="stat-label">${tr('高度','ALT')}</span>
        <span class="stat-value">${altitude}m</span>
      </div>
      <div class="drone-stat">
        <span class="stat-label">${tr('速度','SPD')}</span>
        <span class="stat-value">${speed}m/s</span>
      </div>
      <div class="drone-stat">
        <span class="stat-label">${tr('距离','RANGE')}</span>
        <span class="stat-value">${distance}m</span>
      </div>
      <div class="drone-stat">
        <span class="stat-label">${tr('控制','INPUT')}</span>
        <span class="stat-value">${mode}</span>
      </div>
    `;
  }
  
  toggleCameraMode() {
    this.mouseEnabled = !this.mouseEnabled;
    if (this.mouseEnabled) {
      document.body.requestPointerLock()?.catch(()=>{this.mouseEnabled=false;});
    } else {
      document.exitPointerLock();
    }
  }
}
