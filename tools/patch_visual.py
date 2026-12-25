import re
p='/home/hatch/workspace/games-visual-upgrade/living-city-3d/index.html'
s=open(p,encoding='utf-8').read()
def rep(old,new,cnt=1):
    global s
    assert old in s, old[:90]
    s=s.replace(old,new,cnt)

# --- mergeGeos: carry uv + vertex color ---
rep("""function mergeGeos(geos) {
  // minimal non-indexed merge (r128 compatible)
  let total = 0;
  const nonIndexed = geos.map(g => g.toNonIndexed());
  for (const g of nonIndexed) total += g.attributes.position.count;
  const pos = new Float32Array(total * 3), norm = new Float32Array(total * 3);
  let o = 0;
  for (const g of nonIndexed) {
    pos.set(g.attributes.position.array, o * 3);
    norm.set(g.attributes.normal.array, o * 3);
    o += g.attributes.position.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
  return out;
}""",
"""function mergeGeos(geos) {
  // minimal non-indexed merge; carries uv + vertex color (defaults: uv 0, white)
  let total = 0;
  const nonIndexed = geos.map(g => g.index ? g.toNonIndexed() : g);
  for (const g of nonIndexed) total += g.attributes.position.count;
  const pos = new Float32Array(total * 3), norm = new Float32Array(total * 3);
  const uv = new Float32Array(total * 2), col = new Float32Array(total * 3).fill(1);
  let o = 0;
  for (const g of nonIndexed) {
    pos.set(g.attributes.position.array, o * 3);
    norm.set(g.attributes.normal.array, o * 3);
    if (g.attributes.uv) uv.set(g.attributes.uv.array, o * 2);
    if (g.attributes.color) col.set(g.attributes.color.array, o * 3);
    o += g.attributes.position.count;
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
  out.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
  out.setAttribute('color', new THREE.BufferAttribute(col, 3));
  return out;
}
// visual upgrade helpers: bake a flat vertex color / remap uv into an atlas cell
function paintGeo(geo, hex) {
  const c = new THREE.Color(hex), n = geo.attributes.position.count;
  const arr = new Float32Array(n * 3);
  for (let i = 0; i < n; i++) { arr[i * 3] = c.r; arr[i * 3 + 1] = c.g; arr[i * 3 + 2] = c.b; }
  geo.setAttribute('color', new THREE.BufferAttribute(arr, 3));
  return geo;
}
function remapUV(geo, u0, v0, us, vs) {
  const a = geo.attributes.uv;
  if (a) for (let i = 0; i < a.count; i++) a.setXY(i, u0 + a.getX(i) * us, v0 + a.getY(i) * vs);
  return geo;
}
function blobShadowMesh(count, radius) {
  const g = new THREE.CircleGeometry(radius, 14); g.rotateX(-Math.PI / 2);
  const m = new THREE.InstancedMesh(g, new THREE.MeshBasicMaterial({ color: 0x0a1408, transparent: true, opacity: 0.22, depthWrite: false }), count);
  m.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  m.renderOrder = 1;
  return m;
}""")

# --- citizens: articulated geometry + drawn atlas ---
rep("""const personGeo = (() => {
  const g1 = new THREE.CylinderGeometry(0.22, 0.3, 0.95, 6); g1.translate(0, 0.475, 0);
  const g2 = new THREE.SphereGeometry(0.21, 6, 5); g2.translate(0, 1.13, 0);
  const merged = mergeGeos([g1, g2]);
  return merged;
})();""",
"""// drawn atlas: face cell (top-left), shirt cell (top-right),
// plain white (bottom-left), skin (bottom-right)
function makePersonAtlas() {
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d');
  g.fillStyle = '#ffffff'; g.fillRect(0, 128, 128, 128);      // plain white
  g.fillStyle = '#e0a878'; g.fillRect(128, 128, 128, 128);    // skin
  // face cell: sphere front (+z) sits at u=0.25 of the cell -> x=32
  g.fillStyle = '#e8b088'; g.fillRect(0, 0, 128, 128);
  g.fillStyle = '#3a2a1c'; g.fillRect(0, 0, 128, 34);         // hair band
  g.fillRect(0, 34, 14, 40); g.fillRect(114, 34, 14, 40);     // side hair
  g.fillStyle = '#241a12';
  g.beginPath(); g.arc(22, 62, 4.5, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.arc(42, 62, 4.5, 0, Math.PI * 2); g.fill();
  g.strokeStyle = '#241a12'; g.lineWidth = 3;
  g.beginPath(); g.moveTo(15, 50); g.lineTo(29, 48); g.stroke();
  g.beginPath(); g.moveTo(35, 48); g.lineTo(49, 50); g.stroke();
  g.strokeStyle = '#8a5a34'; g.lineWidth = 3;
  g.beginPath(); g.arc(32, 76, 9, Math.PI * 0.15, Math.PI * 0.85); g.stroke();
  g.fillStyle = 'rgba(230,120,110,0.45)';
  g.beginPath(); g.arc(12, 76, 6, 0, Math.PI * 2); g.fill();
  g.beginPath(); g.arc(52, 76, 6, 0, Math.PI * 2); g.fill();
  // shirt cell: front at x=128+32=160 (collar, buttons, pocket)
  g.fillStyle = '#f4f6f8'; g.fillRect(128, 0, 128, 128);
  g.fillStyle = 'rgba(0,0,0,0.10)'; g.fillRect(128, 0, 16, 128); g.fillRect(240, 0, 16, 128);
  g.fillStyle = 'rgba(0,0,0,0.16)';
  g.beginPath(); g.moveTo(146, 0); g.lineTo(174, 0); g.lineTo(160, 26); g.closePath(); g.fill();
  g.fillStyle = '#5a6470';
  for (let y = 36; y < 122; y += 18) { g.beginPath(); g.arc(160, y, 3, 0, Math.PI * 2); g.fill(); }
  g.strokeStyle = 'rgba(0,0,0,0.28)'; g.lineWidth = 2.5; g.strokeRect(178, 44, 24, 26);
  g.fillStyle = 'rgba(0,0,0,0.20)'; g.fillRect(128, 116, 128, 12); // hem
  const tex = new THREE.CanvasTexture(c);
  tex.anisotropy = 4;
  return tex;
}
const personGeo = (() => {
  // articulated citizen, mid-stride: legs/shoes, torso, arms/hands, head/hair
  const parts = [];
  const legL = new THREE.BoxGeometry(0.14, 0.52, 0.16); legL.translate(0, -0.26, 0); legL.rotateX(0.38); legL.translate(-0.10, 0.56, 0);
  const legR = new THREE.BoxGeometry(0.14, 0.52, 0.16); legR.translate(0, -0.26, 0); legR.rotateX(-0.38); legR.translate(0.10, 0.56, 0);
  parts.push(paintGeo(remapUV(legL, 0.02, 0.02, 0.4, 0.4), 0x33415c));
  parts.push(paintGeo(remapUV(legR, 0.02, 0.02, 0.4, 0.4), 0x2c3850));
  const shoeL = new THREE.BoxGeometry(0.15, 0.09, 0.26); shoeL.translate(-0.10, 0.045, 0.20);
  const shoeR = new THREE.BoxGeometry(0.15, 0.09, 0.26); shoeR.translate(0.10, 0.045, -0.16);
  parts.push(paintGeo(remapUV(shoeL, 0.02, 0.02, 0.4, 0.4), 0x22242a));
  parts.push(paintGeo(remapUV(shoeR, 0.02, 0.02, 0.4, 0.4), 0x22242a));
  const torso = new THREE.CylinderGeometry(0.215, 0.27, 0.56, 10); torso.translate(0, 0.82, 0);
  parts.push(remapUV(torso, 0.5, 0.5, 0.5, 0.5)); // shirt cell
  const armL = new THREE.CylinderGeometry(0.065, 0.055, 0.5, 7); armL.translate(0, -0.25, 0); armL.rotateX(-0.42); armL.rotateZ(0.22); armL.translate(-0.28, 1.04, 0);
  const armR = new THREE.CylinderGeometry(0.065, 0.055, 0.5, 7); armR.translate(0, -0.25, 0); armR.rotateX(0.42); armR.rotateZ(-0.22); armR.translate(0.28, 1.04, 0);
  parts.push(remapUV(armL, 0.02, 0.02, 0.4, 0.4)); // plain white -> instance tint = sleeve
  parts.push(remapUV(armR, 0.02, 0.02, 0.4, 0.4));
  const handL = new THREE.SphereGeometry(0.075, 7, 6); handL.translate(-0.40, 0.60, -0.20);
  const handR = new THREE.SphereGeometry(0.075, 7, 6); handR.translate(0.40, 0.60, 0.20);
  parts.push(remapUV(handL, 0.52, 0.02, 0.4, 0.4)); // skin cell
  parts.push(remapUV(handR, 0.52, 0.02, 0.4, 0.4));
  const head = new THREE.SphereGeometry(0.215, 12, 10); head.scale(0.92, 1.08, 0.98); head.translate(0, 1.32, 0);
  parts.push(remapUV(head, 0, 0.5, 0.5, 0.5)); // face cell
  const hair = new THREE.SphereGeometry(0.222, 12, 6, 0, Math.PI * 2, 0, Math.PI * 0.42);
  hair.scale(0.94, 1.08, 1.0); hair.translate(0, 1.335, -0.012);
  parts.push(paintGeo(remapUV(hair, 0.02, 0.02, 0.4, 0.4), 0x3a2a1c));
  return mergeGeos(parts);
})();""")
rep("const personMat = new THREE.MeshLambertMaterial({ color: 0xffffff });",
    "const personMat = new THREE.MeshLambertMaterial({ color: 0xffffff, map: makePersonAtlas(), vertexColors: true });")

# citizen instance tint: pastel so face/skin stay readable; blob shadows
rep("""  citizensMesh = new THREE.InstancedMesh(personGeo, personMat, citizens.length);
  citizensMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const col = new THREE.Color();
  for (let i = 0; i < citizens.length; i++) {
    citizensMesh.setColorAt(i, col.setHex(citizens[i].color));
  }
  scene.add(citizensMesh);""",
"""  citizensMesh = new THREE.InstancedMesh(personGeo, personMat, citizens.length);
  citizensMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const col = new THREE.Color(), white = new THREE.Color(0xffffff);
  for (let i = 0; i < citizens.length; i++) {
    citizensMesh.setColorAt(i, col.setHex(citizens[i].color).lerp(white, 0.45));
  }
  scene.add(citizensMesh);
  if (citizenShadowMesh) scene.remove(citizenShadowMesh);
  citizenShadowMesh = blobShadowMesh(citizens.length, 0.42);
  scene.add(citizenShadowMesh);""")
rep("let citizensMesh = null;","let citizensMesh = null;\nlet citizenShadowMesh = null;")
rep("""    if (!cz.visible) { citizensMesh.setMatrixAt(i, ZERO_M); continue; }""",
"""    if (!cz.visible) { citizensMesh.setMatrixAt(i, ZERO_M); if (citizenShadowMesh) citizenShadowMesh.setMatrixAt(i, ZERO_M); continue; }""")
rep("""    _m4.compose(_v, _q, _s);
    citizensMesh.setMatrixAt(i, _m4);
  }
  citizensMesh.instanceMatrix.needsUpdate = true;""",
"""    _m4.compose(_v, _q, _s);
    citizensMesh.setMatrixAt(i, _m4);
    if (citizenShadowMesh) {
      _v.set(cz.x, 0.03, cz.z); _s.set(sc, 1, sc); _q.identity();
      _m4.compose(_v, _q, _s);
      citizenShadowMesh.setMatrixAt(i, _m4);
    }
  }
  citizensMesh.instanceMatrix.needsUpdate = true;
  if (citizenShadowMesh) citizenShadowMesh.instanceMatrix.needsUpdate = true;""")

# --- cars: detail geometry (windows/wheels/bumpers/lights) + blob shadows ---
rep("""const carMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
let carsMesh = null;""",
"""const carMat = new THREE.MeshLambertMaterial({ color: 0xffffff });
const carDetailGeo = (() => {
  const parts = [];
  const win = new THREE.BoxGeometry(1.18, 0.42, 0.99); win.translate(-0.1, 1.04, 0);
  parts.push(paintGeo(win, 0x1c2c3c));
  for (const sx of [0.72, -0.72]) for (const sz of [0.52, -0.52]) {
    const wheel = new THREE.CylinderGeometry(0.22, 0.22, 0.13, 12);
    wheel.rotateX(Math.PI / 2); wheel.translate(sx, 0.22, sz);
    parts.push(paintGeo(wheel, 0x16181c));
    const hub = new THREE.CylinderGeometry(0.10, 0.10, 0.14, 8);
    hub.rotateX(Math.PI / 2); hub.translate(sx, 0.22, sz);
    parts.push(paintGeo(hub, 0xb9c2cc));
  }
  const bumpF = new THREE.BoxGeometry(0.16, 0.18, 1.08); bumpF.translate(1.14, 0.32, 0);
  const bumpB = new THREE.BoxGeometry(0.16, 0.18, 1.08); bumpB.translate(-1.14, 0.32, 0);
  parts.push(paintGeo(bumpF, 0x3a4048)); parts.push(paintGeo(bumpB, 0x3a4048));
  for (const sz of [0.34, -0.34]) {
    const tail = new THREE.BoxGeometry(0.06, 0.13, 0.24); tail.translate(-1.12, 0.58, sz);
    parts.push(paintGeo(tail, 0xd42a2a));
  }
  const stripe = new THREE.BoxGeometry(2.24, 0.10, 1.07); stripe.translate(0, 0.68, 0);
  parts.push(paintGeo(stripe, 0xe8ecf0));
  return mergeGeos(parts);
})();
const carDetailMat = new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true });
let carsMesh = null;
let carDetailMesh = null;
let carShadowMesh = null;""")
rep("""  scene.add(carsMesh);
  if (headlightMesh) scene.remove(headlightMesh);""",
"""  scene.add(carsMesh);
  if (carDetailMesh) scene.remove(carDetailMesh);
  carDetailMesh = new THREE.InstancedMesh(carDetailGeo, carDetailMat, cars.length);
  carDetailMesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  scene.add(carDetailMesh);
  if (carShadowMesh) scene.remove(carShadowMesh);
  carShadowMesh = blobShadowMesh(cars.length, 1.35);
  scene.add(carShadowMesh);
  if (headlightMesh) scene.remove(headlightMesh);""")
rep("""    if (car.targetActive === false) { carsMesh.setMatrixAt(i, ZERO_M); continue; }""",
"""    if (car.targetActive === false) { carsMesh.setMatrixAt(i, ZERO_M); if (carDetailMesh) carDetailMesh.setMatrixAt(i, ZERO_M); if (carShadowMesh) carShadowMesh.setMatrixAt(i, ZERO_M); continue; }""")
rep("""    _m4.compose(_v, _q, _s);
    carsMesh.setMatrixAt(i, _m4);
    if (headlightMesh) {""",
"""    _m4.compose(_v, _q, _s);
    carsMesh.setMatrixAt(i, _m4);
    if (carDetailMesh) carDetailMesh.setMatrixAt(i, _m4);
    if (carShadowMesh) {
      const sy = _v.y; _v.y = 0.025; _s.set(1, 1, 0.62);
      _m4.compose(_v, _q, _s);
      carShadowMesh.setMatrixAt(i, _m4);
      _v.y = sy; _s.set(1, 1, 1);
    }
    if (headlightMesh) {""")
rep("""  carsMesh.instanceMatrix.needsUpdate = true;
  if (headlightMesh) headlightMesh.instanceMatrix.needsUpdate = true;""",
"""  carsMesh.instanceMatrix.needsUpdate = true;
  if (carDetailMesh) carDetailMesh.instanceMatrix.needsUpdate = true;
  if (carShadowMesh) carShadowMesh.instanceMatrix.needsUpdate = true;
  if (headlightMesh) headlightMesh.instanceMatrix.needsUpdate = true;""")
rep("const ambMesh = new THREE.Mesh(carGeo, new THREE.MeshLambertMaterial({ color: 0xf4f6f8 }));",
"""const ambMesh = new THREE.Mesh(carGeo, new THREE.MeshLambertMaterial({ color: 0xf4f6f8 }));
ambMesh.add(new THREE.Mesh(carDetailGeo, carDetailMat));""")

# --- bus / minibus / toktok: vertex-colored windows + wheels ---
rep("""const busGeo = (() => {
  const body = new THREE.BoxGeometry(4.6, 1.5, 1.3); body.translate(0, 0.95, 0);
  const win = new THREE.BoxGeometry(4.0, 0.6, 1.34); win.translate(-0.1, 1.25, 0);
  return mergeGeos([body, win]);
})();
const busMat = new THREE.MeshLambertMaterial({ color: 0x2e9e6b });""",
"""const busGeo = (() => {
  const body = new THREE.BoxGeometry(4.6, 1.5, 1.3); body.translate(0, 0.95, 0);
  const win = new THREE.BoxGeometry(4.0, 0.6, 1.34); win.translate(-0.1, 1.25, 0);
  const stripe = new THREE.BoxGeometry(4.62, 0.22, 1.32); stripe.translate(0, 0.55, 0);
  const parts = [paintGeo(body, 0x2e9e6b), paintGeo(win, 0x1c2c3c), paintGeo(stripe, 0xf2e8c8)];
  for (const sx of [1.55, -1.55]) for (const sz of [0.62, -0.62]) {
    const wheel = new THREE.CylinderGeometry(0.34, 0.34, 0.16, 12);
    wheel.rotateX(Math.PI / 2); wheel.translate(sx, 0.34, sz);
    parts.push(paintGeo(wheel, 0x16181c));
  }
  return mergeGeos(parts);
})();
const busMat = new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true });""")
rep("""const minibusGeo = (() => {
  const body = new THREE.BoxGeometry(3.4, 1.35, 1.25); body.translate(0, 0.85, 0);
  const top = new THREE.BoxGeometry(3.0, 0.5, 1.2); top.translate(0, 1.7, 0);
  return mergeGeos([body, top]);
})();
const toktokGeo = (() => {
  const body = new THREE.BoxGeometry(1.5, 0.8, 1.1); body.translate(0, 0.5, 0);
  const roof = new THREE.BoxGeometry(1.4, 0.5, 1.05); roof.translate(-0.1, 1.15, 0);
  return mergeGeos([body, roof]);
})();""",
"""const minibusGeo = (() => {
  const body = new THREE.BoxGeometry(3.4, 1.35, 1.25); body.translate(0, 0.85, 0);
  const win = new THREE.BoxGeometry(3.1, 0.55, 1.29); win.translate(-0.05, 1.18, 0);
  const stripe = new THREE.BoxGeometry(3.42, 0.18, 1.27); stripe.translate(0, 0.5, 0);
  const parts = [paintGeo(body, 0xf2f4f6), paintGeo(win, 0x1c2c3c), paintGeo(stripe, 0x2f6fed)];
  for (const sx of [1.15, -1.15]) for (const sz of [0.6, -0.6]) {
    const wheel = new THREE.CylinderGeometry(0.28, 0.28, 0.14, 12);
    wheel.rotateX(Math.PI / 2); wheel.translate(sx, 0.28, sz);
    parts.push(paintGeo(wheel, 0x16181c));
  }
  return mergeGeos(parts);
})();
const toktokGeo = (() => {
  const body = new THREE.BoxGeometry(1.5, 0.8, 1.1); body.translate(0, 0.5, 0);
  const roof = new THREE.BoxGeometry(1.4, 0.5, 1.05); roof.translate(-0.1, 1.15, 0);
  const shield = new THREE.BoxGeometry(0.08, 0.42, 0.9); shield.translate(0.72, 1.05, 0);
  const parts = [paintGeo(body, 0xf2c02e), paintGeo(roof, 0x2a2e33), paintGeo(shield, 0x9fd4e8)];
  for (const sx of [0.55, -0.55]) for (const sz of [0.52, -0.52]) {
    const wheel = new THREE.CylinderGeometry(0.2, 0.2, 0.12, 10);
    wheel.rotateX(Math.PI / 2); wheel.translate(sx, 0.2, sz);
    parts.push(paintGeo(wheel, 0x16181c));
  }
  return mergeGeos(parts);
})();""")
rep("minibusMesh = new THREE.InstancedMesh(minibusGeo, new THREE.MeshLambertMaterial({ color: 0xf2f4f6 }), minibuses.length);",
    "minibusMesh = new THREE.InstancedMesh(minibusGeo, new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true }), minibuses.length);")
rep("toktokMesh = new THREE.InstancedMesh(toktokGeo, new THREE.MeshLambertMaterial({ color: 0xf2c02e }), toktoks.length);",
    "toktokMesh = new THREE.InstancedMesh(toktokGeo, new THREE.MeshLambertMaterial({ color: 0xffffff, vertexColors: true }), toktoks.length);")

open(p,'w',encoding='utf-8').write(s)
print('ok',len(s))
