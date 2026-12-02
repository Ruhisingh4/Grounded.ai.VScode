// 3-D "knowledge galaxy": every chunk of the library as a star placed by the
// PCA projection of its latent semantic vector. A question is folded into the
// same space; beams connect it to the passages the retriever picked.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

const RADIUS = 9;
const STAR = new THREE.SphereGeometry(0.2, 20, 20);

export class Galaxy {
  constructor(container, { onHover } = {}) {
    this.container = container;
    this.onHover = onHover || (() => {});
    this.nodes = new Map(); // chunk_id -> { mesh, data, color, targetScale, targetGlow }
    this.beams = [];
    this.query = null;

    const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: "high-performance" });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    container.prepend(renderer.domElement);
    this.renderer = renderer;

    this.scene = new THREE.Scene();
    this.scene.fog = new THREE.FogExp2(0x05060f, 0.022);
    this.camera = new THREE.PerspectiveCamera(52, 1, 0.1, 300);
    this.camera.position.set(4, 6, 24);

    const controls = new OrbitControls(this.camera, renderer.domElement);
    controls.enableDamping = true;
    controls.dampingFactor = 0.06;
    controls.autoRotate = true;
    controls.autoRotateSpeed = 0.55;
    controls.minDistance = 6;
    controls.maxDistance = 60;
    controls.addEventListener("start", () => { controls.autoRotate = false; });
    this.controls = controls;

    this.scene.add(new THREE.AmbientLight(0x8890ff, 0.7));
    const key = new THREE.PointLight(0xffffff, 60, 80);
    key.position.set(8, 12, 14);
    this.scene.add(key);

    this.world = new THREE.Group();
    this.links = new THREE.Group();
    this.queryGroup = new THREE.Group();
    this.world.add(this.links, this.queryGroup);
    this.scene.add(this.world);
    this.scene.add(this._starfield());
    this.scene.add(this._grid());

    const composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(this.scene, this.camera));
    this.bloom = new UnrealBloomPass(new THREE.Vector2(1, 1), 1.05, 0.65, 0.12);
    composer.addPass(this.bloom);
    composer.addPass(new OutputPass());
    this.composer = composer;

    this.raycaster = new THREE.Raycaster();
    this.pointer = new THREE.Vector2(9, 9);
    this.hovered = null;
    renderer.domElement.addEventListener("pointermove", (e) => this._pointer(e));
    renderer.domElement.addEventListener("pointerleave", () => { this.pointer.set(9, 9); this._hover(null); });

    new ResizeObserver(() => this._resize()).observe(container);
    this._resize();
    this.clock = new THREE.Clock();
    renderer.setAnimationLoop(() => this._frame());
  }

  _starfield() {
    const n = 1800;
    const pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const r = 40 + Math.random() * 90;
      const t = Math.random() * Math.PI * 2;
      const p = Math.acos(2 * Math.random() - 1);
      pos.set([r * Math.sin(p) * Math.cos(t), r * Math.sin(p) * Math.sin(t), r * Math.cos(p)], i * 3);
    }
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.BufferAttribute(pos, 3));
    const stars = new THREE.Points(g, new THREE.PointsMaterial({ color: 0x9aa4ff, size: 0.35, transparent: true, opacity: 0.55, fog: false }));
    this.stars = stars;
    return stars;
  }

  _grid() {
    const grid = new THREE.PolarGridHelper(RADIUS * 1.5, 12, 6, 64, 0x2a2f6a, 0x1a1e48);
    grid.position.y = -RADIUS * 1.05;
    grid.material.transparent = true;
    grid.material.opacity = 0.35;
    return grid;
  }

  _resize() {
    const w = this.container.clientWidth || 1;
    const h = this.container.clientHeight || 1;
    this.camera.aspect = w / h;
    this.camera.updateProjectionMatrix();
    this.renderer.setSize(w, h, false);
    this.composer.setSize(w, h);
    this.bloom.setSize(w, h);
  }

  _pointer(e) {
    const r = this.renderer.domElement.getBoundingClientRect();
    this.pointer.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1);
    this._px = e.clientX - r.left;
    this._py = e.clientY - r.top;
  }

  _hover(node) {
    if (node === this.hovered) return;
    this.hovered = node;
    this.onHover(node ? node.data : null, this._px, this._py);
  }

  setData(points, colorFor) {
    for (const node of this.nodes.values()) this.world.remove(node.mesh);
    this.nodes.clear();
    this.links.clear();
    this.clearQuery();

    const byDoc = new Map();
    for (const p of points) {
      const color = new THREE.Color(colorFor(p.document_id));
      const mat = new THREE.MeshStandardMaterial({ color, emissive: color, emissiveIntensity: 0.9, roughness: 0.35, metalness: 0.1, transparent: true, opacity: 1 });
      const mesh = new THREE.Mesh(STAR, mat);
      mesh.position.set(p.x * RADIUS, p.y * RADIUS, p.z * RADIUS);
      mesh.userData.chunk = p.chunk_id;
      this.world.add(mesh);
      this.nodes.set(p.chunk_id, { mesh, data: p, color, targetScale: 1, targetGlow: 0.9, targetOpacity: 1 });
      if (!byDoc.has(p.document_id)) byDoc.set(p.document_id, []);
      byDoc.get(p.document_id).push(p);
    }
    // constellation lines between consecutive chunks of the same document
    for (const [docId, list] of byDoc) {
      if (list.length < 2) continue;
      list.sort((a, b) => a.position - b.position);
      const g = new THREE.BufferGeometry().setFromPoints(list.map((p) => new THREE.Vector3(p.x * RADIUS, p.y * RADIUS, p.z * RADIUS)));
      const line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: new THREE.Color(colorFor(docId)), transparent: true, opacity: 0.22 }));
      this.links.add(line);
    }
  }

  clearQuery() {
    for (const b of this.beams) { this.queryGroup.remove(b.line); b.line.geometry.dispose(); }
    this.beams = [];
    if (this.query) { this.queryGroup.remove(this.query.group); this.query = null; }
    for (const n of this.nodes.values()) { n.targetScale = 1; n.targetGlow = 0.9; n.targetOpacity = 1; }
    this.links.children.forEach((l) => { l.material.opacity = 0.22; });
  }

  showQuery(point, results) {
    const prev = this.query ? this.query.group.position.clone() : new THREE.Vector3(0, 0, 0);
    this.clearQuery();
    const picked = new Map((results || []).map((r, i) => [r.chunk_id, i]));
    if (picked.size) {
      for (const [id, n] of this.nodes) {
        const rank = picked.get(id);
        if (rank === undefined) { n.targetScale = 0.75; n.targetGlow = 0.25; n.targetOpacity = 0.35; }
        else { n.targetScale = 2.3 - rank * 0.22; n.targetGlow = 3.2 - rank * 0.35; n.targetOpacity = 1; }
      }
      this.links.children.forEach((l) => { l.material.opacity = 0.08; });
    }

    const target = point ? new THREE.Vector3(point[0] * RADIUS, point[1] * RADIUS, point[2] * RADIUS) : new THREE.Vector3(0, 0, 0);
    const group = new THREE.Group();
    const core = new THREE.Mesh(new THREE.SphereGeometry(0.34, 32, 32), new THREE.MeshStandardMaterial({ color: 0xffffff, emissive: 0xffffff, emissiveIntensity: 3 }));
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.75, 0.035, 12, 64), new THREE.MeshBasicMaterial({ color: 0x38e1ff, transparent: true, opacity: 0.85 }));
    const ring2 = ring.clone();
    ring2.material = new THREE.MeshBasicMaterial({ color: 0xa78bfa, transparent: true, opacity: 0.7 });
    ring2.scale.setScalar(1.45);
    group.add(core, ring, ring2);
    group.position.copy(prev);
    this.queryGroup.add(group);
    this.query = { group, ring, ring2, target, born: this.clock.getElapsedTime() };

    (results || []).forEach((r, i) => {
      const node = this.nodes.get(r.chunk_id);
      if (!node) return;
      const g = new THREE.BufferGeometry().setFromPoints([target.clone(), target.clone()]);
      const line = new THREE.Line(g, new THREE.LineBasicMaterial({ color: node.color, transparent: true, opacity: Math.max(0.25, 0.95 - i * 0.13) }));
      this.queryGroup.add(line);
      this.beams.push({ line, to: node.mesh.position.clone(), delay: i * 0.09, progress: 0 });
    });
  }

  _frame() {
    const dt = Math.min(this.clock.getDelta(), 0.05);
    const t = this.clock.elapsedTime;

    for (const n of this.nodes.values()) {
      const pulse = n.targetGlow > 1.5 ? 1 + Math.sin(t * 4 + n.data.chunk_id) * 0.08 : 1;
      const s = n.mesh.scale.x + (n.targetScale * pulse - n.mesh.scale.x) * Math.min(1, dt * 6);
      n.mesh.scale.setScalar(s);
      const m = n.mesh.material;
      m.emissiveIntensity += (n.targetGlow - m.emissiveIntensity) * Math.min(1, dt * 5);
      m.opacity += (n.targetOpacity - m.opacity) * Math.min(1, dt * 5);
      if (this.hovered === n) m.emissiveIntensity = Math.max(m.emissiveIntensity, 3);
    }

    if (this.query) {
      const q = this.query;
      q.group.position.lerp(q.target, Math.min(1, dt * 4));
      q.ring.rotation.x = t * 1.4;
      q.ring.rotation.y = t * 0.9;
      q.ring2.rotation.y = -t * 0.8;
      q.ring2.rotation.z = t * 0.6;
      const age = t - q.born;
      for (const b of this.beams) {
        b.progress = Math.min(1, Math.max(0, (age - b.delay) * 2.2));
        const from = q.group.position;
        const pos = b.line.geometry.attributes.position;
        pos.setXYZ(0, from.x, from.y, from.z);
        const e = 1 - Math.pow(1 - b.progress, 3);
        pos.setXYZ(1, from.x + (b.to.x - from.x) * e, from.y + (b.to.y - from.y) * e, from.z + (b.to.z - from.z) * e);
        pos.needsUpdate = true;
      }
    }

    this.stars.rotation.y += dt * 0.004;
    this.raycaster.setFromCamera(this.pointer, this.camera);
    const hit = this.raycaster.intersectObjects([...this.nodes.values()].map((n) => n.mesh), false)[0];
    this._hover(hit ? this.nodes.get(hit.object.userData.chunk) : null);

    this.controls.update();
    this.composer.render();
  }

  resetView() {
    this.controls.autoRotate = true;
    this.camera.position.set(4, 6, 24);
    this.controls.target.set(0, 0, 0);
  }
}
