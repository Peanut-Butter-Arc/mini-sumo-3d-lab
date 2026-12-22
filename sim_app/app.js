import * as THREE from "./vendor/three.module.min.js";
import { OrbitControls } from "./vendor/OrbitControls.js";
import { GLTFLoader } from "./vendor/GLTFLoader.js";

// ── RENDERER CON ACES FILMIC TONE MAPPING + GPU DEDICADA HIGH-PERF ───────
const container = document.getElementById("canvas-container");
const renderer = new THREE.WebGLRenderer({
  antialias: true,
  preserveDrawingBuffer: false,
  powerPreference: "high-performance",
});
renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.18;
container.appendChild(renderer.domElement);

// Detectar GPU WebGL real (NVIDIA RTX / AMD / Intel) para mostrar rendimiento
let activeGpuLabel = "WebGL";
try {
  const gl = renderer.getContext();
  const ext = gl.getExtension("WEBGL_debug_renderer_info");
  if (ext) {
    const raw = String(gl.getParameter(ext.UNMASKED_RENDERER_WEBGL) || "");
    const m = raw.match(/(RTX\s*\d+\s*\w*|GTX\s*\d+\s*\w*|RX\s*\d+\s*\w*|Radeon\(TM\)\s*\w+|Radeon\s+\w+|Intel\(R\)\s*[^,)]+|SwiftShader)/i);
    activeGpuLabel = m ? m[0].replace(/\(TM\)|\(R\)/gi, "").replace(/\s+/g, " ").trim() : raw.slice(0, 18);
  }
} catch (_) {}

const scene = new THREE.Scene();
scene.background = new THREE.Color(0x0c1118);
scene.fog = new THREE.FogExp2(0x0c1118, 0.35);

const camera = new THREE.PerspectiveCamera(40, 1, 0.01, 10);
camera.position.set(0.0, 0.42, 0.56);

const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true;
controls.dampingFactor = 0.09;
controls.target.set(0, 0.035, 0);
controls.maxPolarAngle = Math.PI * 0.495;
controls.minDistance = 0.16;
controls.maxDistance = 1.65;

// Estudio fotográfico 3 puntos
scene.add(new THREE.HemisphereLight(0xe0f2fe, 0x1e293b, 1.05));
const keyLight = new THREE.DirectionalLight(0xfff7ed, 1.85);
keyLight.position.set(0.55, 1.05, 0.65);
keyLight.castShadow = true;
keyLight.shadow.mapSize.set(2048, 2048);
keyLight.shadow.bias = -0.0005;
const sd = 0.52;
keyLight.shadow.camera.left = -sd; keyLight.shadow.camera.right = sd;
keyLight.shadow.camera.top = sd;   keyLight.shadow.camera.bottom = -sd;
keyLight.shadow.camera.near = 0.2; keyLight.shadow.camera.far = 3.0;
scene.add(keyLight);

const fillLight = new THREE.DirectionalLight(0x93c5fd, 0.72);
fillLight.position.set(-0.65, 0.55, -0.5);
scene.add(fillLight);

// Mundo Z-UP idéntico a MuJoCo
const mjWorld = new THREE.Group();
mjWorld.rotation.x = -Math.PI / 2;
scene.add(mjWorld);

// Suelo taller
const floor = new THREE.Mesh(
  new THREE.PlaneGeometry(4.0, 4.0),
  new THREE.MeshStandardMaterial({ color: 0x101620, roughness: 0.92 })
);
floor.position.z = -0.028;
floor.receiveShadow = true;
mjWorld.add(floor);

const grid = new THREE.GridHelper(1.8, 18, 0x263242, 0x18202c);
grid.position.y = -0.027;
scene.add(grid);

// ── TEXTURA PROCEDURAL REALISTA DEL DOHYO Ø770 mm ────────────────────────
function makeDohyoTexture() {
  const S = 1024;
  const c = document.createElement("canvas");
  c.width = S; c.height = S;
  const ctx = c.getContext("2d");
  const cx = S / 2, cy = S / 2, R = S / 2;

  // Base negro mate de madera pintada
  const grad = ctx.createRadialGradient(cx, cy, 40, cx, cy, R);
  grad.addColorStop(0, "#1c2026");
  grad.addColorStop(0.8, "#15181d");
  grad.addColorStop(1, "#101318");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, S, S);

  // Marcas sutiles de rozamiento y textura de pintura
  ctx.save();
  ctx.strokeStyle = "rgba(255,255,255,0.025)";
  for (let i = 0; i < 65; i++) {
    ctx.lineWidth = 1 + (i % 3);
    ctx.beginPath();
    const rr = 30 + (i * 7) % 420;
    const a0 = (i * 1.7) % (Math.PI * 2);
    ctx.arc(cx, cy, rr, a0, a0 + 0.55 + (i % 4) * 0.2);
    ctx.stroke();
  }
  ctx.restore();

  // Aro blanco oficial Tawara (R_in = 360/385 * R = 0.935 * R)
  ctx.beginPath();
  ctx.arc(cx, cy, R * 0.968, 0, Math.PI * 2);
  ctx.strokeStyle = "#f1f5f9";
  ctx.lineWidth = R * 0.065;
  ctx.stroke();

  // Anillo sutil central de referencia
  ctx.beginPath();
  ctx.arc(cx, cy, R * 0.28, 0, Math.PI * 2);
  ctx.strokeStyle = "rgba(255,255,255,0.06)";
  ctx.lineWidth = 3;
  ctx.stroke();

  // Líneas Shikiri marrones (oficial ±50 mm del centro, largo 100 mm)
  ctx.fillStyle = "#8a6239";
  const sx = R * (0.050 / 0.385);
  const sw = R * (0.010 / 0.385);
  const sh = R * (0.100 / 0.385);
  ctx.fillRect(cx - sx - sw / 2, cy - sh / 2, sw, sh);
  ctx.fillRect(cx + sx - sw / 2, cy - sh / 2, sw, sh);

  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 4;
  return tex;
}

const dohyoSideMat = new THREE.MeshStandardMaterial({ color: 0x262b33, roughness: 0.75 });
const dohyoTopMat = new THREE.MeshStandardMaterial({ map: makeDohyoTexture(), roughness: 0.58, metalness: 0.06 });
const dohyoGeo = new THREE.CylinderGeometry(0.385, 0.385, 0.025, 72);
dohyoGeo.rotateX(Math.PI / 2);
const dohyoMesh = new THREE.Mesh(dohyoGeo, [dohyoSideMat, dohyoTopMat, dohyoSideMat]);
// Fix top face UV orientation because CylinderGeometry rotates X -> +90°
const dohyoTopCap = new THREE.Mesh(
  new THREE.CircleGeometry(0.385, 72),
  dohyoTopMat
);
dohyoTopCap.position.z = 0.0002;
dohyoTopCap.receiveShadow = true;
dohyoMesh.position.z = -0.0125;
dohyoMesh.receiveShadow = true;
dohyoMesh.material = dohyoSideMat;
mjWorld.add(dohyoMesh);
mjWorld.add(dohyoTopCap);

// ── ACCESORIOS 3D DEL BANCO DE PRUEBAS (CELDA DE CARGA & OBSTÁCULO ALAS) ──
const loadCellMesh = new THREE.Mesh(
  new THREE.BoxGeometry(0.024, 0.220, 0.090),
  new THREE.MeshStandardMaterial({ color: 0xeab308, metalness: 0.45, roughness: 0.35 })
);
loadCellMesh.position.set(0.068, 0.0, 0.045);
loadCellMesh.castShadow = true; loadCellMesh.receiveShadow = true;
loadCellMesh.visible = false;
mjWorld.add(loadCellMesh);

const wingObsMesh = new THREE.Mesh(
  new THREE.BoxGeometry(0.040, 0.030, 0.090),
  new THREE.MeshStandardMaterial({ color: 0xef4444, metalness: 0.3, roughness: 0.45 })
);
wingObsMesh.position.set(0.028, -0.095, 0.045);
wingObsMesh.castShadow = true; wingObsMesh.receiveShadow = true;
wingObsMesh.visible = false;
mjWorld.add(wingObsMesh);

// ── TEXTURA DE BANDA DE RODAMIENTO (MICRO-GRIP) ─────────────────────────
function makeTreadTexture() {
  const c = document.createElement("canvas");
  c.width = 256; c.height = 128;
  const ctx = c.getContext("2d");
  ctx.fillStyle = "#c8c8c8";
  ctx.fillRect(0, 0, 256, 128);
  // Finos surcos radiales para notar el giro limpiamente sin barras negras!
  for (let x = 0; x < 256; x += 16) {
    ctx.fillStyle = x % 32 === 0 ? "#888888" : "#a6a6a6";
    ctx.fillRect(x, 0, 4, 128);
  }
  ctx.fillStyle = "#707070";
  ctx.fillRect(0, 58, 256, 12); // ranura central tipo molde silicón
  const tex = new THREE.CanvasTexture(c);
  tex.wrapS = THREE.RepeatWrapping;
  tex.wrapT = THREE.ClampToEdgeWrapping;
  return tex;
}
const treadBumpTex = makeTreadTexture();

// Geometría biselada realista para llanta (LatheGeometry alrededor del eje Y)
function makeBeveledTireGeometry() {
  const pts = [
    new THREE.Vector2(0.76, -0.50),
    new THREE.Vector2(0.95, -0.50),
    new THREE.Vector2(1.00, -0.42),
    new THREE.Vector2(1.00, -0.08),
    new THREE.Vector2(0.97, -0.04),
    new THREE.Vector2(0.97, +0.04),
    new THREE.Vector2(1.00, +0.08),
    new THREE.Vector2(1.00, +0.42),
    new THREE.Vector2(0.95, +0.50),
    new THREE.Vector2(0.76, +0.50),
  ];
  return new THREE.LatheGeometry(pts, 36);
}
const beveledTireGeo = makeBeveledTireGeometry();
const hubBoltGeo = new THREE.CylinderGeometry(0.22, 0.22, 1.06, 6);
const hubBoltMat = new THREE.MeshStandardMaterial({ color: 0xcbd5e1, metalness: 0.85, roughness: 0.25 });

// ── PARTÍCULAS: CHISPAS DE CHOQUE Y HUMO DE PATINAJE ────────────────────
const MAX_SPARKS = 64;
const sparkGeo = new THREE.BufferGeometry();
const sparkPos = new Float32Array(MAX_SPARKS * 3);
sparkGeo.setAttribute("position", new THREE.BufferAttribute(sparkPos, 3));
const sparkMat = new THREE.PointsMaterial({ color: 0xfbbf24, size: 0.012, transparent: true, opacity: 0.92, blending: THREE.AdditiveBlending, depthWrite: false });
const sparkPts = new THREE.Points(sparkGeo, sparkMat);
mjWorld.add(sparkPts);
const sparksList = [];

function spawnSparks(worldPts) {
  for (const [x, y, z] of worldPts) {
    if (sparksList.length >= MAX_SPARKS) break;
    sparksList.push({
      x, y, z,
      vx: (Math.random() - 0.5) * 0.45,
      vy: (Math.random() - 0.5) * 0.45,
      vz: 0.15 + Math.random() * 0.40,
      life: 0.22 + Math.random() * 0.14,
    });
  }
}

function updateSparks(dt) {
  for (let i = sparksList.length - 1; i >= 0; i--) {
    const p = sparksList[i];
    p.life -= dt;
    if (p.life <= 0) { sparksList.splice(i, 1); continue; }
    p.vz -= 2.8 * dt;
    p.x += p.vx * dt; p.y += p.vy * dt; p.z += p.vz * dt;
    if (p.z < 0.002) { p.z = 0.002; p.vz *= -0.3; }
  }
  const arr = sparkGeo.attributes.position.array;
  for (let i = 0; i < MAX_SPARKS; i++) {
    if (i < sparksList.length) {
      arr[i * 3] = sparksList[i].x;
      arr[i * 3 + 1] = sparksList[i].y;
      arr[i * 3 + 2] = sparksList[i].z;
    } else {
      arr[i * 3] = 99; arr[i * 3 + 1] = 99; arr[i * 3 + 2] = -9;
    }
  }
  sparkGeo.attributes.position.needsUpdate = true;
}

// ── CARGA Y CACHEO DE MODELOS GLB + RETRATOS WEBGL LIMPIOS ──────────────
const loader = new GLTFLoader();
const bodyCache = {};
const wingRCache = {};
const wingLCache = {};
const webglThumbUrls = {};
let rimPrototype = null;

function loadGLB(url, cache, key, cb) {
  if (cache[key]) { cb(cache[key].clone()); return; }
  loader.load(url, (gltf) => {
    gltf.scene.traverse((o) => {
      if (o.isMesh) { o.castShadow = true; o.receiveShadow = true; }
    });
    cache[key] = gltf.scene;
    cb(gltf.scene.clone());
  });
}

// Reutiliza un solo contexto WebGL offscreen para las miniaturas (evita límites de contexto en Chrome)
let portraitRenderer = null;
function renderCardPortrait(arch) {
  const sp = catalog.archetypes[arch];
  if (!sp || !bodyCache[arch]) return;
  const W = 280, H = 176;
  if (!portraitRenderer) {
    portraitRenderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
    portraitRenderer.setSize(W, H);
    portraitRenderer.toneMapping = THREE.ACESFilmicToneMapping;
    portraitRenderer.toneMappingExposure = 1.25;
  }
  const off = portraitRenderer;

  const sc = new THREE.Scene();
  const bgMap = {
    v1: 0x1b151a, v2: 0x101e23, mark84: 0x201711,
    v3_2wd_limpio: 0x0f1f2d, v3_2wd_alas: 0x0e2126, v3_2wd_arriba: 0x1d1429, v3_4wd_garras: 0x24131a,
    cytron_mddrc5: 0x101f26, at4ni_atani: 0x241114, jlukas_dodeca: 0x0c201b,
    celiobenj_gear24: 0x111b2e, manuel_robosumo: 0x0c1c2c, soldado_raso: 0x182012,
    ze_pequeno: 0x211b0d, mini_kaisei: 0x260f13,
  };
  sc.background = new THREE.Color(bgMap[arch] || 0x111824);
  sc.add(new THREE.HemisphereLight(0xe0f2fe, 0x1e293b, 1.3));
  const dl = new THREE.DirectionalLight(0xffffff, 2.0);
  dl.position.set(0.4, 0.7, 0.6);
  sc.add(dl);
  const rl = new THREE.DirectionalLight(new THREE.Color(sp.accent), 0.9);
  rl.position.set(-0.5, 0.3, -0.4);
  sc.add(rl);

  const root = new THREE.Group();
  root.rotation.x = -Math.PI / 2;
  root.add(bodyCache[arch].clone());
  const wAxis = sp.wing_axis || "x";
  const demoAng = sp.wing_max_deg ? Math.min(1.05, (sp.wing_max_deg * Math.PI / 180.0) * 0.65) : 0.72;
  if (sp.wing_r_glb && wingRCache[arch]) {
    const wr = wingRCache[arch].clone();
    wr.position.set(...sp.pivot_r_m);
    wr.rotation[wAxis] = demoAng;
    root.add(wr);
  }
  if (sp.wing_l_glb && wingLCache[arch]) {
    const wl = wingLCache[arch].clone();
    wl.position.set(...sp.pivot_l_m);
    wl.rotation[wAxis] = -demoAng;
    root.add(wl);
  }
  const r = sp.base_wheel_d_mm * 0.0005;
  const w = sp.base_wheel_w_mm * 0.001;
  const yAbs = sp.chassis_half_w_mm * 0.001 + w * 0.5;
  for (const [ax, side] of sp.axles) {
    const wg = new THREE.Group();
    wg.position.set(ax, side * yAbs, r);
    const tm = new THREE.Mesh(
      beveledTireGeo,
      new THREE.MeshStandardMaterial({ color: catalog.compounds[sp.default_compound]?.color || 0x00a896, roughness: 0.75, bumpMap: treadBumpTex, bumpScale: 0.0012 })
    );
    tm.scale.set(r, w, r);
    wg.add(tm);
    if (rimPrototype) {
      const rm = rimPrototype.clone();
      rm.scale.set(sp.base_wheel_d_mm / 40.0, sp.base_wheel_w_mm / 14.5, sp.base_wheel_d_mm / 40.0);
      rm.rotation.y = side > 0 ? Math.PI : 0;
      wg.add(rm);
    }
    root.add(wg);
  }
  sc.add(root);

  const cam = new THREE.PerspectiveCamera(32, W / H, 0.01, 2.0);
  if (arch === "mark84") {
    cam.position.set(0.24, 0.16, 0.24);
    cam.lookAt(0.0, 0.055, 0.0);
  } else if (arch === "v1" || arch === "v3_4wd_garras") {
    cam.position.set(0.23, 0.15, 0.22);
    cam.lookAt(0.0, 0.048, 0.0);
  } else if (arch === "v3_2wd_arriba") {
    cam.position.set(0.24, 0.15, 0.22);
    cam.lookAt(0.0, 0.042, 0.0);
  } else {
    cam.position.set(0.20, 0.12, 0.19);
    cam.lookAt(0.0, 0.032, 0.0);
  }
  off.render(sc, cam);
  webglThumbUrls[arch] = off.domElement.toDataURL("image/png");
  const img = document.querySelector(`.char-card[data-arch="${arch}"] img`);
  if (img) img.src = webglThumbUrls[arch];
}

function createWheelVisual(parent) {
  const wg = new THREE.Group();
  const tireMat = new THREE.MeshStandardMaterial({
    color: 0x00a896,
    roughness: 0.78,
    metalness: 0.04,
    bumpMap: treadBumpTex,
    bumpScale: 0.0014,
  });
  const tireMesh = new THREE.Mesh(beveledTireGeo, tireMat);
  tireMesh.castShadow = true;
  tireMesh.receiveShadow = true;
  wg.add(tireMesh);

  // Pequeña marca lateral discreta para ver el giro real (sin cortar la llanta)
  const tick = new THREE.Mesh(
    new THREE.BoxGeometry(0.18, 1.03, 0.18),
    new THREE.MeshBasicMaterial({ color: 0xe2e8f0 })
  );
  tick.position.set(0.58, 0, 0);
  tireMesh.add(tick);

  const rimSlot = new THREE.Group();
  if (rimPrototype) rimSlot.add(rimPrototype.clone());
  wg.add(rimSlot);

  const bolt = new THREE.Mesh(hubBoltGeo, hubBoltMat);
  tireMesh.add(bolt);

  parent.add(wg);
  return { group: wg, tireMesh, tireMat, rimSlot };
}

loader.load("./assets/rim_toothed.glb", (gltf) => {
  rimPrototype = gltf.scene;
  if (catalog.archetypes) {
    rebuildSlotVisual("p1", localCfg.p1);
    rebuildSlotVisual("p2", localCfg.p2);
    Object.keys(catalog.archetypes).forEach((a) => renderCardPortrait(a));
  }
});

const slotNodes = {
  p1: { group: new THREE.Group(), bodyAnchor: new THREE.Group(), wingRAnchor: new THREE.Group(), wingLAnchor: new THREE.Group(), wheelGroup: new THREE.Group(), wheels: [], builtArch: null },
  p2: { group: new THREE.Group(), bodyAnchor: new THREE.Group(), wingRAnchor: new THREE.Group(), wingLAnchor: new THREE.Group(), wheelGroup: new THREE.Group(), wheels: [], builtArch: null },
};
for (const k of ["p1", "p2"]) {
  slotNodes[k].group.add(slotNodes[k].bodyAnchor);
  slotNodes[k].bodyAnchor.add(slotNodes[k].wingRAnchor);
  slotNodes[k].bodyAnchor.add(slotNodes[k].wingLAnchor);
  slotNodes[k].group.add(slotNodes[k].wheelGroup);
  mjWorld.add(slotNodes[k].group);
}

// ── ESTADO Y CATÁLOGO ────────────────────────────────────────────────────
let catalog = { archetypes: {}, compounds: {}, motors: {}, drivers: {}, batteries: {} };
let localCfg = { p1: null, p2: null };
let activeSlot = "p1";
let rosterFilter = "all";
let camMode = "iso";
let lastState = null;
let prevFollowPos = null;
let peakScopeA = 0.0;

function rebuildSlotVisual(slot, cfg) {
  if (!cfg || !catalog.archetypes[cfg.archetype]) return;
  const sp = catalog.archetypes[cfg.archetype];
  const node = slotNodes[slot];

  if (node.builtArch !== cfg.archetype) {
    node.builtArch = cfg.archetype;
    [...node.bodyAnchor.children].forEach((c) => {
      if (c !== node.wingRAnchor && c !== node.wingLAnchor) node.bodyAnchor.remove(c);
    });
    node.wingRAnchor.clear();
    node.wingLAnchor.clear();
    node.wingRAnchor.rotation.set(0, 0, 0);
    node.wingLAnchor.rotation.set(0, 0, 0);

    loadGLB(sp.glb, bodyCache, cfg.archetype, (cloned) => {
      if (node.builtArch === cfg.archetype) {
        node.bodyAnchor.add(cloned);
      }
      renderCardPortrait(cfg.archetype);
    });
    if (sp.wing_r_glb) {
      node.wingRAnchor.position.set(...sp.pivot_r_m);
      loadGLB(sp.wing_r_glb, wingRCache, cfg.archetype, (cloned) => {
        if (node.builtArch === cfg.archetype) {
          node.wingRAnchor.clear();
          node.wingRAnchor.add(cloned);
        }
        renderCardPortrait(cfg.archetype);
      });
    }
    if (sp.wing_l_glb) {
      node.wingLAnchor.position.set(...sp.pivot_l_m);
      loadGLB(sp.wing_l_glb, wingLCache, cfg.archetype, (cloned) => {
        if (node.builtArch === cfg.archetype) {
          node.wingLAnchor.clear();
          node.wingLAnchor.add(cloned);
        }
        renderCardPortrait(cfg.archetype);
      });
    }
    node.wheelGroup.clear();
    node.wheels = sp.axles.map(() => createWheelVisual(node.wheelGroup));
  }

  const r = cfg.wheel_d_mm * 0.0005;
  const w = cfg.wheel_w_mm * 0.001;
  const yAbs = sp.chassis_half_w_mm * 0.001 + w * 0.5;
  const comp = catalog.compounds[cfg.compound] || { color: "#00a896", rough: 0.78 };
  node.bodyAnchor.position.z = Math.max(-0.0008, r - sp.base_wheel_d_mm * 0.0005);

  for (let i = 0; i < node.wheels.length; i++) {
    const [ax, side] = sp.axles[i];
    const wv = node.wheels[i];
    wv.group.position.set(ax, side * yAbs, r);
    wv.tireMesh.scale.set(r, w, r);
    wv.tireMat.color.set(comp.color);
    wv.tireMat.roughness = comp.rough;
    wv.rimSlot.scale.set(cfg.wheel_d_mm / 40.0, cfg.wheel_w_mm / 14.5, cfg.wheel_d_mm / 40.0);
    wv.rimSlot.rotation.y = side > 0 ? Math.PI : 0;
  }

  document.getElementById(`${slot}-title`).textContent = `${slot === "p1" ? "J1" : "J2"} · ${sp.short}`;
  document.getElementById(`sc-${slot}-name`).textContent = sp.short;
}

// ── SELECTOR VISUAL DE PERSONAJES (TARJETAS + STATS) ─────────────────────
const STAT_META = [
  ["traccion", "Tracción", "#14b8a6"],
  ["empuje", "Empuje", "#f97316"],
  ["velocidad", "Velocidad", "#38bdf8"],
  ["estabilidad", "Estabilidad", "#a78bfa"],
  ["eficiencia", "Eficiencia", "#34d399"],
];

function renderRoster() {
  const entries = Object.entries(catalog.archetypes);
  const nPropio = entries.filter(([, sp]) => (sp.category || "propio") === "propio").length;
  const nCom = entries.filter(([, sp]) => sp.category === "comunidad").length;
  document.querySelectorAll("#roster-filters .rf-btn").forEach((b) => {
    const f = b.dataset.filter;
    b.classList.toggle("active", f === rosterFilter);
    if (f === "all") b.textContent = `Todos (${entries.length})`;
    else if (f === "propio") b.textContent = `Propios (${nPropio})`;
    else if (f === "comunidad") b.textContent = `Comunidad (${nCom})`;
  });

  const filtered = entries.filter(([, sp]) => {
    if (rosterFilter === "all") return true;
    return (sp.category || "propio") === rosterFilter;
  });

  const gridEl = document.getElementById("roster-grid");
  gridEl.innerHTML = filtered.map(([key, sp]) => {
    const isP1 = localCfg.p1?.archetype === key;
    const isP2 = localCfg.p2?.archetype === key;
    const cls = isP1 && isP2 ? "sel-both" : isP1 ? "sel-p1" : isP2 ? "sel-p2" : "";
    const src = webglThumbUrls[key] || sp.thumb;
    return `
      <div class="char-card ${cls}" data-arch="${key}">
        <div class="char-badges">
          ${isP1 ? '<span class="cb p1">J1</span>' : '<span></span>'}
          ${isP2 ? '<span class="cb p2">J2</span>' : ''}
        </div>
        <img src="${src}" alt="${sp.short}">
        <div class="char-name">${sp.short}</div>
        <div class="char-src">${sp.source}</div>
      </div>`;
  }).join("");

  gridEl.querySelectorAll(".char-card").forEach((card) => {
    card.addEventListener("click", () => selectArchetypeForActiveSlot(card.dataset.arch));
  });

  // Precargar retratos WebGL en background
  entries.forEach(([k, sp]) => {
    if (!bodyCache[k]) loadGLB(sp.glb, bodyCache, k, () => renderCardPortrait(k));
    if (sp.wing_r_glb && !wingRCache[k]) loadGLB(sp.wing_r_glb, wingRCache, k, () => renderCardPortrait(k));
    if (sp.wing_l_glb && !wingLCache[k]) loadGLB(sp.wing_l_glb, wingLCache, k, () => renderCardPortrait(k));
  });
  renderStatPanel();
}

document.querySelectorAll("#roster-filters .rf-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    rosterFilter = btn.dataset.filter || "all";
    renderRoster();
  });
});

function renderStatPanel() {
  const c = localCfg[activeSlot];
  if (!c || !catalog.archetypes[c.archetype]) return;
  const sp = catalog.archetypes[c.archetype];
  const metaHtml = sp.repo_url ? `
    <div class="sp-meta">
      <span class="pill ${sp.asset_kind === "STL Real" ? "good" : "warn"}">${sp.asset_kind || "Ref."}</span>
      <span class="pill ${sp.license === "MIT" ? "good" : ""}">${sp.license || "Sin lic."}</span>
      <a class="sp-link" href="${sp.repo_url}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
    </div>` : "";
  const hwHtml = sp.hw_summary ? `<div class="sp-hw">${sp.hw_summary}</div>` : "";
  const noteHtml = sp.fidelity_note ? `<div class="sp-note">${sp.fidelity_note}</div>` : "";
  document.getElementById("stat-panel").innerHTML = `
    ${metaHtml}
    ${hwHtml}
    <p class="sp-desc">${sp.desc}</p>
    ${noteHtml}
    ${STAT_META.map(([k, lbl, col]) => `
      <div class="sbar-row">
        <span>${lbl}</span>
        <div class="sbar-track"><div class="sbar-fill" style="width:${sp.stats[k]}%;background:${col}"></div></div>
        <span class="sbar-val">${sp.stats[k]}</span>
      </div>`).join("")}`;
}

function selectArchetypeForActiveSlot(arch) {
  const sp = catalog.archetypes[arch];
  if (!sp) return;
  const prevAi = localCfg[activeSlot]?.ai_style || "flank";
  localCfg[activeSlot] = {
    archetype: arch,
    compound: sp.default_compound,
    wheel_d_mm: sp.base_wheel_d_mm,
    wheel_w_mm: sp.base_wheel_w_mm,
    ballast_g: sp.default_ballast_g,
    motor: sp.default_motor,
    driver: sp.default_driver || (sp.parallel_tb_ch ? "tb6612_parallel" : "tb6612_single"),
    battery: sp.default_battery || "lipo_80",
    buck: "MP1584EN",
    c_bulk_uf: 1000,
    ramp_ms: sp.default_ramp_ms ?? 180,
    ai_style: prevAi,
    mu_override: 0,
    mass_scale: 1.0,
    r_a_override: 0,
    r_bat_override: 0,
  };
  syncFormFromCfg();
  rebuildSlotVisual(activeSlot, localCfg[activeSlot]);
  renderRoster();
  // Auto-aplicar para que el cambio de personaje sea instantáneo!
  resetScope();
  sendMsg({ type: "apply_cfg", p1: localCfg.p1, p2: localCfg.p2 });
}

// ── FORMULARIO DEL TALLER ────────────────────────────────────────────────
const elComp = document.getElementById("cfg-compound");
const elD = document.getElementById("cfg-d");
const elW = document.getElementById("cfg-w");
const elBal = document.getElementById("cfg-bal");
const elMot = document.getElementById("cfg-motor");
const elDrv = document.getElementById("cfg-driver");
const elBat = document.getElementById("cfg-battery");
const elBuck = document.getElementById("cfg-buck");
const elCBulk = document.getElementById("cfg-cbulk");
const elAi = document.getElementById("cfg-ai");
const elRamp = document.getElementById("cfg-ramp");
const elCalMu = document.getElementById("cal-mu");
const elCalMass = document.getElementById("cal-mass");
const elCalRa = document.getElementById("cal-ra");
const elCalRbat = document.getElementById("cal-rbat");

function fillSelects() {
  elComp.innerHTML = Object.entries(catalog.compounds)
    .map(([k, v]) => `<option value="${k}">${v.label} (μ=${v.mu})</option>`).join("");
  elMot.innerHTML = Object.entries(catalog.motors)
    .map(([k, v]) => `<option value="${k}">${v.label}</option>`).join("");
  elDrv.innerHTML = Object.entries(catalog.drivers || {})
    .map(([k, v]) => `<option value="${k}">${v.label}</option>`).join("");
  elBat.innerHTML = Object.entries(catalog.batteries)
    .map(([k, v]) => `<option value="${k}">${v.label}</option>`).join("");
  syncFormFromCfg();
}

function syncFormFromCfg() {
  const c = localCfg[activeSlot];
  if (!c) return;
  elComp.value = c.compound;
  elD.value = c.wheel_d_mm;
  elW.value = c.wheel_w_mm;
  elBal.value = c.ballast_g;
  elMot.value = c.motor;
  if (elDrv && c.driver) elDrv.value = c.driver;
  elBat.value = c.battery;
  elBuck.value = c.buck;
  elCBulk.value = String(c.c_bulk_uf);
  elAi.value = c.ai_style || "flank";
  elRamp.value = c.ramp_ms;
  elCalMu.value = c.mu_override || 0;
  elCalMass.value = (c.mass_scale || 1.0).toFixed(2);
  elCalRa.value = c.r_a_override || 0;
  elCalRbat.value = c.r_bat_override || 0;
  updateLabelsAndLegality();
  renderStatPanel();
}

function readFormToCfg() {
  const c = localCfg[activeSlot];
  if (!c) return;
  c.compound = elComp.value;
  c.wheel_d_mm = parseFloat(elD.value);
  c.wheel_w_mm = parseFloat(elW.value);
  c.ballast_g = parseFloat(elBal.value);
  c.motor = elMot.value;
  if (elDrv && elDrv.value) c.driver = elDrv.value;
  c.battery = elBat.value;
  c.buck = elBuck.value;
  c.c_bulk_uf = parseFloat(elCBulk.value);
  c.ai_style = elAi.value;
  c.ramp_ms = parseFloat(elRamp.value);
  c.mu_override = Math.max(0, parseFloat(elCalMu.value) || 0);
  c.mass_scale = Math.min(1.8, Math.max(0.5, parseFloat(elCalMass.value) || 1.0));
  c.r_a_override = Math.max(0, parseFloat(elCalRa.value) || 0);
  c.r_bat_override = Math.max(0, parseFloat(elCalRbat.value) || 0);
  updateLabelsAndLegality();
  rebuildSlotVisual(activeSlot, c);
}

function updateLabelsAndLegality() {
  const c = localCfg[activeSlot];
  if (!c || !catalog.archetypes[c.archetype]) return;
  const sp = catalog.archetypes[c.archetype];
  document.getElementById("lbl-d").textContent = `${c.wheel_d_mm.toFixed(1)} mm`;
  document.getElementById("lbl-w").textContent = `${c.wheel_w_mm.toFixed(1)} mm`;
  document.getElementById("lbl-bal").textContent = `${Math.round(c.ballast_g)} g`;
  document.getElementById("lbl-ramp").textContent = `${Math.round(c.ramp_ms)} ms`;

  const baseW = sp.base_chassis_w_mm ?? (c.archetype === "mark84" ? 100.0 : 0.0);
  const widthMm = Math.max(baseW, 2 * (sp.chassis_half_w_mm + c.wheel_w_mm));
  const scale = (c.wheel_d_mm / sp.base_wheel_d_mm) * (c.wheel_w_mm / sp.base_wheel_w_mm);
  const massG = (sp.body_g + (sp.wings_g || 0)) * (c.mass_scale || 1.0) + sp.num_motors * (sp.base_wheel_g * scale + c.ballast_g);
  const gapMm = Math.max(0.0, sp.base_blade_gap_mm + 0.5 * (c.wheel_d_mm - sp.base_wheel_d_mm));

  const bw = document.getElementById("badge-width");
  bw.textContent = `Ancho: ${widthMm.toFixed(1)} mm`;
  bw.className = `pill ${widthMm <= 100.05 ? "good" : "bad"}`;

  const bm = document.getElementById("badge-mass");
  bm.textContent = `Peso: ${massG.toFixed(0)} g`;
  bm.className = `pill ${massG <= 500.5 ? "good" : "bad"}`;

  const bg = document.getElementById("badge-gap");
  bg.textContent = `Filo: ${gapMm.toFixed(2)} mm`;
  bg.className = `pill ${gapMm <= 0.8 ? "good" : (gapMm <= 2.2 ? "warn" : "bad")}`;
}

document.querySelectorAll(".slot-tab").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".slot-tab").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    activeSlot = b.dataset.slot;
    syncFormFromCfg();
  });
});

// Evitar que Arrow keys sigan cambiando los <select> después de elegir opción!
document.querySelectorAll("select, input[type='range']").forEach((el) => {
  el.addEventListener("change", () => el.blur());
});
[elComp, elD, elW, elBal, elMot, elDrv, elBat, elBuck, elCBulk, elAi, elRamp, elCalMu, elCalMass, elCalRa, elCalRbat].forEach((el) => {
  el.addEventListener("input", readFormToCfg);
  el.addEventListener("change", readFormToCfg);
});
document.getElementById("btn-cal-reset").addEventListener("click", () => {
  const c = localCfg[activeSlot];
  if (!c) return;
  c.mu_override = 0; c.mass_scale = 1.0; c.r_a_override = 0; c.r_bat_override = 0;
  syncFormFromCfg();
});
document.getElementById("btn-cal-save").addEventListener("click", () => {
  const blob = new Blob([JSON.stringify({ p1: localCfg.p1, p2: localCfg.p2 }, null, 2)], { type: "application/json" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "sumo_perfil_calibracion.json";
  a.click();
  URL.revokeObjectURL(a.href);
});

// ── WEBSOCKET Y OSCILOSCOPIO ─────────────────────────────────────────────
let ws = null;
const wsPill = document.getElementById("ws-status");
const scope = document.getElementById("scope-canvas");
const sctx = scope.getContext("2d");
const hist = { i1: [], i2: [], v1: [], v2: [] };
const csvLog = [];
let wingsOpenUI = true;

function resetScope() {
  for (const k of Object.keys(hist)) hist[k] = [];
  peakScopeA = 0.0;
}

function sendMsg(obj) {
  if (ws && ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify(obj));
}

function connectWS() {
  const wsPort = new URLSearchParams(window.location.search).get("ws") || "8766";
  ws = new WebSocket(`ws://127.0.0.1:${wsPort}`);
  ws.onopen = () => { wsPill.textContent = "Conectado · MuJoCo"; wsPill.className = "pill good"; };
  ws.onclose = () => { wsPill.textContent = "Reconectando…"; wsPill.className = "pill warn"; setTimeout(connectWS, 1500); };
  ws.onmessage = (ev) => {
    const msg = JSON.parse(ev.data);
    if (msg.type === "catalog") {
      catalog = msg;
      localCfg.p1 = { ...msg.initial.p1 };
      localCfg.p2 = { ...msg.initial.p2 };
      if (msg.sys_hw) {
        const hwEl = document.getElementById("gpu-pill");
        if (hwEl) {
          hwEl.textContent = `${activeGpuLabel}`;
          hwEl.title = `CPU: ${msg.sys_hw.cpu} (${msg.sys_hw.threads}T) · RAM: ${msg.sys_hw.ram_gb} GB · GPU WebGL: ${activeGpuLabel}`;
        }
      }
      if (msg.mode) document.getElementById("mode-select").value = msg.mode;
      if (msg.sim_speed) {
        document.querySelectorAll(".spd-btn").forEach((x) => {
          x.classList.toggle("active", Math.abs(parseFloat(x.dataset.spd) - msg.sim_speed) < 0.05);
        });
      }
      if (msg.score) {
        document.getElementById("sc-p1-val").textContent = msg.score.p1;
        document.getElementById("sc-p2-val").textContent = msg.score.p2;
      }
      if (msg.serial_ports) updateSerialPortsUI(msg.serial_ports, msg.hw?.has_pyserial);
      if (msg.hw) updateHwUI(msg.hw);
      fillSelects();
      rebuildSlotVisual("p1", localCfg.p1);
      rebuildSlotVisual("p2", localCfg.p2);
      renderRoster();
    } else if (msg.type === "serial_ports") {
      updateSerialPortsUI(msg.ports || [], msg.has_pyserial);
    } else if (msg.type === "hw_status") {
      updateHwUI(msg.hw);
    } else if (msg.type === "sync_cfg") {
      localCfg.p1 = { ...msg.p1 };
      localCfg.p2 = { ...msg.p2 };
      if (msg.mode) document.getElementById("mode-select").value = msg.mode;
      if (msg.score) {
        document.getElementById("sc-p1-val").textContent = msg.score.p1;
        document.getElementById("sc-p2-val").textContent = msg.score.p2;
      }
      syncFormFromCfg();
      rebuildSlotVisual("p1", localCfg.p1);
      rebuildSlotVisual("p2", localCfg.p2);
      renderRoster();
      resetScope();
    } else if (msg.type === "state") {
      lastState = msg;
      applySimState(msg);
    }
  };
}
connectWS();

function pushScope(t1, t2) {
  const MAX = 140;
  hist.i1.push(t1.i_bat); hist.i2.push(t2.i_bat);
  hist.v1.push(t1.v_prot); hist.v2.push(t2.v_prot);
  for (const k of Object.keys(hist)) if (hist[k].length > MAX) hist[k].shift();
  peakScopeA = Math.max(peakScopeA * 0.996, t1.i_bat, t2.i_bat);
  document.getElementById("scope-peak").textContent = `Pico: ${peakScopeA.toFixed(1)} A`;

  const W = scope.width, H = scope.height;
  sctx.clearRect(0, 0, W, H);
  sctx.strokeStyle = "#1b2533"; sctx.lineWidth = 1;
  for (let g = 1; g < 4; g++) {
    sctx.beginPath(); sctx.moveTo(0, (H * g) / 4); sctx.lineTo(W, (H * g) / 4); sctx.stroke();
  }
  // Línea punteada 8.0 A límite AO3401A (escala 0–18 A para soportar 3S + GM25)
  const y8 = H - (8.0 / 18.0) * (H - 8) - 4;
  sctx.save(); sctx.setLineDash([4, 3]); sctx.strokeStyle = "rgba(239,68,68,.55)";
  sctx.beginPath(); sctx.moveTo(0, y8); sctx.lineTo(W, y8); sctx.stroke(); sctx.restore();

  const draw = (arr, col, maxV) => {
    if (arr.length < 2) return;
    sctx.strokeStyle = col; sctx.lineWidth = 1.6; sctx.beginPath();
    arr.forEach((v, idx) => {
      const x = (idx / (MAX - 1)) * W;
      const y = H - Math.min(1, Math.max(0, v / maxV)) * (H - 8) - 4;
      if (idx === 0) sctx.moveTo(x, y); else sctx.lineTo(x, y);
    });
    sctx.stroke();
  };
  draw(hist.i1, "#f97316", 18.0);
  draw(hist.i2, "#14b8a6", 18.0);
  draw(hist.v1, "#f59e0b", 14.0);
  draw(hist.v2, "#60a5fa", 14.0);
}

function updateTelemetryCard(slot, tel) {
  document.getElementById(`${slot}-vprot`).textContent = `${tel.v_prot.toFixed(2)} V`;
  document.getElementById(`${slot}-vesp`).textContent = `${tel.v_esp.toFixed(2)} V`;
  document.getElementById(`${slot}-ibat`).textContent = `${tel.i_bat.toFixed(2)} A`;
  document.getElementById(`${slot}-ich`).textContent = `${tel.i_tb_ch.toFixed(2)} A`;
  document.getElementById(`${slot}-pwr`).textContent = `${tel.power_w.toFixed(1)} W`;
  document.getElementById(`${slot}-tau`).textContent = `${tel.tau_kgcm.toFixed(2)} kg·cm`;
  document.getElementById(`${slot}-spd`).textContent = `${tel.spd_ms.toFixed(2)} m/s · ${Math.round(tel.slip_pct)}%`;
  document.getElementById(`${slot}-rpm`).textContent = `${Math.round(tel.rpm)}`;
  document.getElementById(`${slot}-ttb`).textContent = `${tel.t_tb.toFixed(1)} °C`;
  document.getElementById(`${slot}-tmos`).textContent = `${tel.t_mos.toFixed(1)} °C`;
  const dl = document.getElementById(`${slot}-drv-lbl`);
  if (dl) dl.textContent = `T° ${tel.driver_short || "TB6612"}`;

  const faults = [];
  if (tel.brownout) faults.push("BROWNOUT <4V");
  if (tel.overcurrent) faults.push("SOBRECORR.");
  if (tel.gear_strip) faults.push("BARRIDO ENGRANE");
  if (tel.tb_shutdown) faults.push(`${tel.driver_short || "DRV"} ${tel.driver_t_shut || 155}°C`);
  if (tel.ring_out) faults.push("FUERA DE DOHYO");

  const b = document.getElementById(`${slot}-badge`);
  b.textContent = faults.length ? faults[0] : "OK";
  b.className = `pill ${faults.length ? "bad" : "good"}`;
  document.getElementById(`${slot}-faults`).innerHTML = faults.map((f) => `<span class="fault-tag">${f}</span>`).join("");
  return faults;
}

function applySimState(st) {
  document.getElementById("sim-time").textContent = `t = ${st.t.toFixed(2)} s`;
  document.getElementById("btn-pause").textContent = st.paused ? "Reanudar" : "Pausar";
  if (typeof st.wings_open === "boolean") {
    wingsOpenUI = st.wings_open;
    const wb = document.getElementById("btn-wings");
    if (wb) wb.textContent = wingsOpenUI ? "Alas: Abiertas" : "Alas: Plegadas";
  }
  document.getElementById("sc-p1-val").textContent = st.score.p1;
  document.getElementById("sc-p2-val").textContent = st.score.p2;
  const modeEl = document.getElementById("mode-select");
  if (st.mode && modeEl.value !== st.mode && document.activeElement !== modeEl) {
    modeEl.value = st.mode;
  }

  for (const slot of ["p1", "p2"]) {
    const sdata = st[slot];
    const node = slotNodes[slot];
    if (node.builtArch !== sdata.cfg.archetype) {
      rebuildSlotVisual(slot, sdata.cfg);
    }
    const p = sdata.pos, q = sdata.quat;
    node.group.position.set(p[0], p[1], p[2]);
    node.group.quaternion.set(q[1], q[2], q[3], q[0]);
    for (let i = 0; i < node.wheels.length && i < sdata.w_ang.length; i++) {
      node.wheels[i].group.rotation.y = sdata.w_ang[i];
    }
    // Articulaciones físicas REALES de MuJoCo (eje X o Z según arquetipo, + servo MG90S!)
    const wAxis = catalog.archetypes[sdata.cfg.archetype]?.wing_axis || "x";
    node.wingRAnchor.rotation.set(0, 0, 0);
    node.wingLAnchor.rotation.set(0, 0, 0);
    node.wingRAnchor.rotation[wAxis] = sdata.wing_r_ang || 0;
    node.wingLAnchor.rotation[wAxis] = sdata.wing_l_ang || 0;
  }

  // Ocultar J2 en modos solo/banco y mostrar accesorios físicos del banco
  slotNodes.p2.group.visible = !st.solo_mode;
  loadCellMesh.visible = (st.mode === "bench_push");
  wingObsMesh.visible = (st.mode === "bench_wings");
  document.querySelector(".p2-card")?.classList.toggle("dimmed", !!st.solo_mode);

  const benchHud = document.getElementById("bench-hud");
  if (st.mode === "bench_push") {
    benchHud.classList.remove("hidden");
    benchHud.innerHTML = `<div><strong>CELDA DE CARGA VIRTUAL</strong></div><div>Fuerza: <strong>${(st.push_force_n || 0).toFixed(2)} N</strong> · Pico: <strong>${(st.push_peak_n || 0).toFixed(2)} N</strong></div><div>Slip: ${Math.round(st.p1.tel.slip_pct || 0)}% · I_BAT: ${st.p1.tel.i_bat.toFixed(2)} A</div>`;
  } else if (st.mode === "bench_accel") {
    benchHud.classList.remove("hidden");
    benchHud.innerHTML = `<div><strong>ARRANQUE RECTO 0–1.2 s</strong></div><div>Distancia: <strong>${(st.dist_mm || 0).toFixed(1)} mm</strong> · Vel: <strong>${st.p1.tel.spd_ms.toFixed(2)} m/s</strong></div><div>Pitch: ${(st.pitch_deg || 0).toFixed(1)}° · Slip: ${Math.round(st.p1.tel.slip_pct || 0)}%</div>`;
  } else if (st.mode === "bench_wings") {
    benchHud.classList.remove("hidden");
    benchHud.innerHTML = `<div><strong>DESPLIEGUE DE ALAS (MG90S)</strong></div><div>Ángulo: <strong>${(st.p1.tel.wing_deg || 0).toFixed(1)}°</strong> · Torque: <strong>${(st.p1.tel.wing_tau_kgcm || 0).toFixed(2)} kg·cm</strong></div><div>Contactos MuJoCo: ${st.ncon || 0}</div>`;
  } else {
    benchHud.classList.add("hidden");
  }

  if (csvLog.length < 4000 && !st.paused) {
    csvLog.push([
      st.t, st.mode, st.ncon || 0, st.push_force_n || 0, st.dist_mm || 0, st.pitch_deg || 0,
      st.p1.cfg.archetype, st.p1.tel.v_prot, st.p1.tel.v_esp, st.p1.tel.i_bat, st.p1.tel.i_tb_ch,
      st.p1.tel.power_w, st.p1.tel.spd_ms, st.p1.tel.slip_pct, st.p1.tel.rpm, st.p1.tel.tau_kgcm,
      st.p1.tel.wing_deg || 0, st.p1.tel.wing_tau_kgcm || 0, st.p1.tel.t_tb, st.p1.tel.t_mos,
      st.p2.cfg.archetype, st.p2.tel.v_prot, st.p2.tel.v_esp, st.p2.tel.i_bat, st.p2.tel.i_tb_ch,
      st.p2.tel.power_w, st.p2.tel.spd_ms, st.p2.tel.slip_pct, st.p2.tel.rpm, st.p2.tel.tau_kgcm,
      st.p2.tel.wing_deg || 0, st.p2.tel.wing_tau_kgcm || 0, st.p2.tel.t_tb, st.p2.tel.t_mos,
    ].join(","));
  }

  if (st.hw) updateHwUI(st.hw);

  if (st.sparks && st.sparks.length) {
    spawnSparks(st.sparks);
    triggerXboxRumble(0.55, 0.25, 70);
  }
  if (st.mode === "bench_push" && (st.push_force_n || 0) > 6.0) {
    triggerXboxRumble(0.28, 0.10, 45);
  }

  const f1 = updateTelemetryCard("p1", st.p1.tel);
  const f2 = st.solo_mode ? [] : updateTelemetryCard("p2", st.p2.tel);
  if (st.solo_mode) {
    const b2 = document.getElementById("p2-badge");
    b2.textContent = "BANCO";
    b2.className = "pill";
    document.getElementById("p2-faults").innerHTML = "";
  }
  pushScope(st.p1.tel, st.solo_mode ? { i_bat: 0, v_prot: st.p1.tel.v_prot } : st.p2.tel);

  const koEl = document.getElementById("ko-overlay");
  if (st.winner && !st.solo_mode) {
    const l1 = catalog.archetypes[st.p1.cfg.archetype]?.short || "J1";
    const l2 = catalog.archetypes[st.p2.cfg.archetype]?.short || "J2";
    document.getElementById("ko-title").textContent =
      st.winner === "draw" ? "¡EMPATE!" : (st.winner === "p1" ? `¡${l1} (J1) GANA!` : `¡${l2} (J2) GANA!`);
    document.getElementById("ko-sub").textContent =
      st.winner === "draw" ? "Ambos robots salieron del Dohyo" : "Expulsión limpia del Dohyo Ø770 mm";
    koEl.classList.remove("hidden");
  } else {
    koEl.classList.add("hidden");
  }

  const banner = document.getElementById("alarm-banner");
  if (!st.winner && (f1.includes("BROWNOUT <4V") || f2.includes("BROWNOUT <4V"))) {
    banner.textContent = "ALERTA: ¡BROWNOUT DEL ESP32-C3 (< 4.0 V)!";
    banner.classList.remove("hidden");
  } else if (!st.winner && (f1.includes("AO3401 >8A") || f2.includes("AO3401 >8A"))) {
    banner.textContent = "ALERTA: ¡PICO DE CORRIENTE > 8 A EN AO3401A!";
    banner.classList.remove("hidden");
  } else {
    banner.classList.add("hidden");
  }
}

// ── BOTONES Y CAMARA ─────────────────────────────────────────────────────
document.getElementById("mode-select").addEventListener("change", (e) => {
  sendMsg({ type: "mode", mode: e.target.value, reset: true });
  resetScope();
  e.target.blur();
});
document.getElementById("btn-swap").addEventListener("click", () => sendMsg({ type: "swap" }));
document.getElementById("btn-reset").addEventListener("click", () => { resetScope(); sendMsg({ type: "reset" }); });
document.getElementById("btn-next-round").addEventListener("click", () => { resetScope(); sendMsg({ type: "reset" }); });
document.getElementById("btn-reset-score").addEventListener("click", () => { resetScope(); sendMsg({ type: "reset", reset_score: true }); });
document.getElementById("btn-wings").addEventListener("click", () => sendMsg({ type: "wings", open: !wingsOpenUI }));
document.getElementById("btn-csv").addEventListener("click", () => {
  const hdr = "t_s,mode,ncon,push_force_n,dist_mm,pitch_deg,p1_arch,p1_vprot_V,p1_vesp_V,p1_ibat_A,p1_ich_A,p1_pwr_W,p1_spd_ms,p1_slip_pct,p1_rpm,p1_tau_kgcm,p1_wing_deg,p1_wing_tau_kgcm,p1_t_tb_C,p1_t_mos_C,p2_arch,p2_vprot_V,p2_vesp_V,p2_ibat_A,p2_ich_A,p2_pwr_W,p2_spd_ms,p2_slip_pct,p2_rpm,p2_tau_kgcm,p2_wing_deg,p2_wing_tau_kgcm,p2_t_tb_C,p2_t_mos_C";
  const blob = new Blob([hdr + "\n" + csvLog.join("\n")], { type: "text/csv;charset=utf-8" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = "sumo_telemetria_mujoco.csv";
  a.click();
  URL.revokeObjectURL(a.href);
});
document.getElementById("btn-pause").addEventListener("click", () => sendMsg({ type: "pause" }));
document.getElementById("btn-plug").addEventListener("click", () => { resetScope(); sendMsg({ type: "plug_test" }); });
document.getElementById("btn-apply").addEventListener("click", () => {
  resetScope();
  sendMsg({ type: "apply_cfg", p1: localCfg.p1, p2: localCfg.p2 });
});

document.querySelectorAll(".spd-btn").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".spd-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    sendMsg({ type: "speed", value: parseFloat(b.dataset.spd) });
  });
});

document.querySelectorAll(".cam-btn").forEach((b) => {
  b.addEventListener("click", () => {
    document.querySelectorAll(".cam-btn").forEach((x) => x.classList.remove("active"));
    b.classList.add("active");
    camMode = b.dataset.cam;
    prevFollowPos = null;
    if (camMode === "iso") { camera.position.set(0.0, 0.42, 0.56); controls.target.set(0, 0.035, 0); }
    else if (camMode === "low") { camera.position.set(0.0, 0.14, 0.46); controls.target.set(0, 0.04, 0); }
    else if (camMode === "top") { camera.position.set(0.0, 0.96, 0.01); controls.target.set(0, 0, 0); }
  });
});

// ── HARDWARE LOCAL (ESP32-C3 USB SERIAL & WI-FI AP) ──────────────────────
let hwConnected = false;
const elHwTransport = document.getElementById("hw-transport");
const elHwPort = document.getElementById("hw-port");
const elHwIp = document.getElementById("hw-ip");
const elHwConn = document.getElementById("btn-hw-conn");

function updateSerialPortsUI(ports, hasPyserial) {
  if (hasPyserial === false) {
    elHwPort.innerHTML = `<option value="">Sin pyserial (usa Wi-Fi)</option>`;
    return;
  }
  if (!ports || !ports.length) {
    elHwPort.innerHTML = `<option value="">Sin COM detectado</option>`;
    return;
  }
  const prev = elHwPort.value;
  elHwPort.innerHTML = ports.map((p) => `<option value="${p.port}">${p.port} · ${p.desc.slice(0, 18)}</option>`).join("");
  if (prev && ports.some((p) => p.port === prev)) elHwPort.value = prev;
}

function updateHwUI(hw) {
  if (!hw) return;
  hwConnected = !!hw.connected;
  const badge = document.getElementById("hw-badge");
  if (hw.estop && hwConnected) {
    badge.textContent = "E-STOP"; badge.className = "pill bad";
  } else if (hwConnected) {
    badge.textContent = hw.transport === "serial" ? `USB ${hw.target}` : "Wi-Fi AP";
    badge.className = "pill good";
  } else {
    badge.textContent = "Simulador"; badge.className = "pill";
  }
  elHwConn.textContent = hwConnected ? "Desconectar" : "Conectar";
  elHwConn.className = hwConnected ? "btn" : "btn primary";
  const t = hw.telemetry || {};
  document.getElementById("hw-vbat").textContent = t.vbat ? `${Number(t.vbat).toFixed(2)} V${t.usb ? " (USB)" : ""}` : "--";
  document.getElementById("hw-lr").textContent = `${Math.round((t.l || 0) * 100)}% / ${Math.round((t.r || 0) * 100)}%`;
  document.getElementById("hw-mode").textContent = t.mode || "OFF";
  document.getElementById("hw-sens").textContent = (t.sl || t.sr) ? `${t.sl} / ${t.sr}` : "--";
  const errEl = document.getElementById("hw-err");
  if (hw.error) { errEl.textContent = hw.error; errEl.classList.remove("hidden"); }
  else { errEl.classList.add("hidden"); }
}

elHwTransport.addEventListener("change", () => {
  const isWifi = elHwTransport.value === "wifi";
  elHwPort.classList.toggle("hidden", isWifi);
  elHwIp.classList.toggle("hidden", !isWifi);
  elHwTransport.blur();
});
document.getElementById("btn-hw-scan").addEventListener("click", () => sendMsg({ type: "hw_list_ports" }));
elHwConn.addEventListener("click", () => {
  if (hwConnected) {
    sendMsg({ type: "hw_disconnect" });
  } else {
    const tr = elHwTransport.value;
    const tgt = tr === "wifi" ? elHwIp.value.trim() : elHwPort.value;
    sendMsg({ type: "hw_connect", transport: tr, target: tgt, baud: 115200 });
  }
});
document.getElementById("btn-hw-rc").addEventListener("click", () => sendMsg({ type: "hw_mode", mode: "rc" }));
document.getElementById("btn-hw-auto").addEventListener("click", () => sendMsg({ type: "hw_mode", mode: "auto" }));
document.getElementById("btn-hw-estop").addEventListener("click", () => {
  sendMsg({ type: "hw_estop" });
  triggerXboxRumble(0.9, 0.5, 160);
});

// ── CONTROLES XBOX REALES (GAMEPAD API + RUMBLE + ARCADE / TANK) ─────────
let xboxDriveMode = "arcade"; // arcade | tank
let xboxDeadzone = 0.12;
const xboxPrevBtns = [new Array(17).fill(false), new Array(17).fill(false)];
let xboxActiveWasDriving = false;
let lastRumbleMs = 0;

document.getElementById("btn-xbox-drive").addEventListener("click", () => {
  xboxDriveMode = xboxDriveMode === "arcade" ? "tank" : "arcade";
  document.getElementById("btn-xbox-drive").textContent = xboxDriveMode === "arcade" ? "Modo: Arcade" : "Modo: Tank";
});
document.getElementById("xbox-dz").addEventListener("input", (e) => {
  xboxDeadzone = parseFloat(e.target.value) || 0.12;
  document.getElementById("lbl-dz").textContent = xboxDeadzone.toFixed(2);
});

function dzCurve(val, dz) {
  if (Math.abs(val) < dz) return 0;
  const s = (Math.abs(val) - dz) / (1 - dz);
  return Math.sign(val) * (0.45 * s + 0.55 * s * s);
}

function readPadDrive(pad) {
  const lt = pad.buttons[6]?.value || 0;
  const rt = pad.buttons[7]?.value || 0;
  if (xboxDriveMode === "tank") {
    const l = dzCurve(-(pad.axes[1] || 0), xboxDeadzone);
    const r = dzCurve(-(pad.axes[3] || 0), xboxDeadzone);
    return [l, r, pad.axes[0] || 0, pad.axes[1] || 0];
  }
  let fwd = dzCurve(-(pad.axes[1] || 0), xboxDeadzone);
  if (Math.abs(rt - lt) > 0.04) fwd = Math.max(-1, Math.min(1, fwd + (rt - lt)));
  const steer = dzCurve(pad.axes[0] || 0, xboxDeadzone) || dzCurve(pad.axes[2] || 0, xboxDeadzone);
  return [Math.max(-1, Math.min(1, fwd + steer * 0.9)), Math.max(-1, Math.min(1, fwd - steer * 0.9)), steer, -fwd];
}

function triggerXboxRumble(strong = 0.5, weak = 0.2, durationMs = 70) {
  const now = performance.now();
  if (now - lastRumbleMs < 90) return;
  lastRumbleMs = now;
  const pads = navigator.getGamepads ? navigator.getGamepads() : [];
  for (const pad of pads) {
    if (pad && pad.vibrationActuator && pad.vibrationActuator.playEffect) {
      pad.vibrationActuator.playEffect("dual-rumble", {
        startDelay: 0, duration: durationMs, strongMagnitude: strong, weakMagnitude: weak,
      }).catch(() => {});
    }
  }
}

function pollXboxGamepads() {
  const pads = navigator.getGamepads ? Array.from(navigator.getGamepads()).filter(Boolean) : [];
  const statusEl = document.getElementById("xbox-status");
  const dotEl = document.getElementById("stick-dot");

  if (!pads.length) {
    statusEl.textContent = "Sin detectar";
    statusEl.className = "pill";
    dotEl.style.left = "50%"; dotEl.style.top = "50%";
    if (xboxActiveWasDriving) { xboxActiveWasDriving = false; pushDrive(); }
    return null;
  }

  statusEl.textContent = pads.length > 1 ? `2 Conectados` : `Conectado · J1`;
  statusEl.className = "pill good";

  let l1 = 0, r1 = 0, l2 = 0, r2 = 0, sx = 0, sy = 0;
  pads.slice(0, 2).forEach((pad, idx) => {
    const prev = xboxPrevBtns[idx];
    const pressed = (b) => !!pad.buttons[b]?.pressed && !prev[b];

    if (idx === 0) {
      const [dl, dr, vx, vy] = readPadDrive(pad);
      l1 = dl; r1 = dr; sx = vx; sy = vy;
      if (pressed(0)) sendMsg({ type: "wings", open: !wingsOpenUI });          // A: Alas Mark 8.4
      if (pressed(1)) { sendMsg({ type: "hw_estop" }); l1 = r1 = 0; triggerXboxRumble(0.9, 0.4, 150); } // B: E-STOP
      if (pressed(2)) { resetScope(); sendMsg({ type: "plug_test" }); }        // X: Choque Inversión
      if (pressed(3)) { resetScope(); sendMsg({ type: "reset" }); }            // Y: Nuevo Round
      if (pressed(4) || pressed(5)) {                                          // LB/RB: Arcade/Tank
        xboxDriveMode = xboxDriveMode === "arcade" ? "tank" : "arcade";
        document.getElementById("btn-xbox-drive").textContent = xboxDriveMode === "arcade" ? "Modo: Arcade" : "Modo: Tank";
      }
      if (pressed(9)) sendMsg({ type: "pause" });                              // Start: Pausa
    } else {
      const [dl, dr] = readPadDrive(pad);
      l2 = dl; r2 = dr;
    }
    for (let b = 0; b < prev.length; b++) prev[b] = !!pad.buttons[b]?.pressed;
  });

  dotEl.style.left = `${50 + sx * 36}%`;
  dotEl.style.top = `${50 + sy * 36}%`;
  const active = Math.abs(l1) > 0.01 || Math.abs(r1) > 0.01 || Math.abs(l2) > 0.01 || Math.abs(r2) > 0.01;
  return { active, l1, r1, l2, r2 };
}

window.addEventListener("gamepadconnected", () => pollXboxGamepads());
window.addEventListener("gamepaddisconnected", () => pollXboxGamepads());

// ── TECLADO CON HIGHLIGHT VISUAL ─────────────────────────────────────────
const keys = new Set();
let btnDir = null;

function pushDrive(xboxCmd = null) {
  let l1 = 0, r1 = 0, l2 = 0, r2 = 0;
  if (keys.has("KeyW") || btnDir === "F") { l1 += 1; r1 += 1; }
  if (keys.has("KeyS") || btnDir === "B") { l1 -= 1; r1 -= 1; }
  if (keys.has("KeyA") || btnDir === "L") { l1 -= 0.85; r1 += 0.85; }
  if (keys.has("KeyD") || btnDir === "R") { l1 += 0.85; r1 -= 0.85; }
  if (keys.has("ArrowUp"))    { l2 += 1; r2 += 1; }
  if (keys.has("ArrowDown"))  { l2 -= 1; r2 -= 1; }
  if (keys.has("ArrowLeft"))  { l2 -= 0.85; r2 += 0.85; }
  if (keys.has("ArrowRight")) { l2 += 0.85; r2 -= 0.85; }

  if (xboxCmd) {
    if (Math.abs(l1) < 0.01 && Math.abs(r1) < 0.01) { l1 = xboxCmd.l1; r1 = xboxCmd.r1; }
    if (Math.abs(l2) < 0.01 && Math.abs(r2) < 0.01) { l2 = xboxCmd.l2; r2 = xboxCmd.r2; }
  }

  document.querySelectorAll(".pad-btn[data-key]").forEach((btn) => {
    btn.classList.toggle("active", keys.has(btn.dataset.key));
  });
  const clamp = (v) => Math.max(-1, Math.min(1, v));
  sendMsg({ type: "cmd", l1: clamp(l1), r1: clamp(r1), l2: clamp(l2), r2: clamp(r2) });
}

window.addEventListener("keydown", (e) => {
  if (["ArrowUp", "ArrowDown", "ArrowLeft", "ArrowRight", "Space"].includes(e.code)) e.preventDefault();
  if (e.code === "Escape") {
    sendMsg({ type: "hw_estop" });
    keys.clear();
    pushDrive();
    return;
  }
  if (e.code === "Space" && !e.repeat) {
    sendMsg({ type: "wings", open: !wingsOpenUI });
    return;
  }
  keys.add(e.code);
  pushDrive();
});
window.addEventListener("keyup", (e) => { keys.delete(e.code); pushDrive(); });
document.querySelectorAll(".pad-btn").forEach((b) => {
  const dir = b.dataset.dir;
  b.addEventListener("pointerdown", () => { btnDir = dir === "S" ? null : dir; b.classList.add("active"); pushDrive(); });
  const clear = () => { btnDir = null; b.classList.remove("active"); pushDrive(); };
  b.addEventListener("pointerup", clear);
  b.addEventListener("pointercancel", clear);
  b.addEventListener("pointerleave", clear);
});

// ── RESIZE Y LOOP PRINCIPAL ──────────────────────────────────────────────
function onResize() {
  const w = Math.max(1, container.clientWidth);
  const h = Math.max(1, container.clientHeight);
  renderer.setSize(w, h);
  camera.aspect = w / h;
  camera.updateProjectionMatrix();
}
window.addEventListener("resize", onResize);
if (typeof ResizeObserver !== "undefined") new ResizeObserver(onResize).observe(container);
onResize();

let prevAnimT = performance.now();
let lastXboxSendMs = 0;
let fpsFrames = 0;
let fpsLastMs = performance.now();
function animate() {
  requestAnimationFrame(animate);
  const now = performance.now();
  const dt = Math.min(0.05, (now - prevAnimT) * 0.001);
  prevAnimT = now;

  fpsFrames++;
  if (now - fpsLastMs >= 750) {
    const fps = Math.round((fpsFrames * 1000) / (now - fpsLastMs));
    const gp = document.getElementById("gpu-pill");
    if (gp) gp.textContent = `${activeGpuLabel} · ${fps} FPS`;
    fpsFrames = 0;
    fpsLastMs = now;
  }

  // Poll real Xbox controllers at 60 FPS, stream commands at ~25 Hz
  const xb = pollXboxGamepads();
  if (xb && (xb.active || xboxActiveWasDriving) && (now - lastXboxSendMs) >= 40) {
    lastXboxSendMs = now;
    xboxActiveWasDriving = xb.active;
    pushDrive(xb);
  }

  updateSparks(dt);

  // Follow-cam real: mueve TANTO target COMO camera.position con el delta!
  if (lastState && (camMode === "p1" || camMode === "p2")) {
    const p = slotNodes[camMode].group.getWorldPosition(new THREE.Vector3());
    if (prevFollowPos) {
      const delta = p.clone().sub(prevFollowPos).multiplyScalar(0.18);
      camera.position.add(delta);
      controls.target.add(delta);
    } else {
      controls.target.copy(p);
      camera.position.copy(p).add(new THREE.Vector3(0.0, 0.24, 0.34));
    }
    prevFollowPos = p;
  }

  controls.update();
  renderer.render(scene, camera);
}
animate();
