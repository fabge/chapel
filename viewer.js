import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import data from "./scene.json";
const [palette, images, parts] = data;
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(63, 1, 0.025, 450);
camera.up.set(0, 0, 1);
scene.background = new T.Color(0xc9dfea);
scene.fog = new T.FogExp2(0xc9dfea, 0.016);
const renderer = new T.WebGLRenderer({ antialias: true });
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFShadowMap;
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
let ceilingView = false;
onresize = () => {
  camera.aspect = innerWidth / innerHeight;
  camera.fov = T.MathUtils.radToDeg(
    2 * Math.atan((ceilingView ? 1.05 : 0.615) / Math.min(1, camera.aspect)),
  );
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
};
onresize();
const materials = {};
for (const [name, hex] of Object.entries(palette)) {
  const mat = new T.MeshStandardMaterial({
    color: "#" + hex,
    side: T.DoubleSide,
  });
  if (images[name]) {
    const map = new T.TextureLoader().load(
      "data:image/jpeg;base64," + images[name],
    );
    map.colorSpace = T.SRGBColorSpace;
    map.wrapS = map.wrapT = T.RepeatWrapping;
    mat.map = map;
    if (hex === "ffffff" && !name.startsWith("Painting") && name !== "Glass") {
      mat.bumpMap = map;
      mat.bumpScale = name === "Stone" ? 0.035 : 0.005;
    }
    if (name === "Glass") {
      mat.emissiveMap = map;
      mat.emissive.set(0xffffff);
    }
  }
  if (name === "Light") mat.emissive.set(0xffdf98);
  if (name === "Gold" || name === "Copper") {
    mat.metalness = 0.38;
    mat.roughness = 0.38;
  }
  if (name === "Bulb") {
    mat.transparent = true;
    mat.opacity = 0.32;
    mat.depthWrite = false;
    mat.roughness = 0.14;
    mat.emissive.set(0x856237);
  }
  materials[name] = mat;
}
const groups = {};
for (const [name, verts, faces, uv] of parts) {
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(verts.flat(), 3));
  if (uv) g.setAttribute("uv", new T.Float32BufferAttribute(uv.flat(), 2));
  g.setIndex(faces.flat());
  (groups[name] ??= []).push(g.toNonIndexed());
}
for (const [name, group] of Object.entries(groups)) {
  const mesh = new T.Mesh(mergeGeometries(group), materials[name]);
  mesh.geometry.computeVertexNormals();
  mesh.castShadow = !["Grass", "Bulb", "Light"].includes(name);
  mesh.receiveShadow = true;
  scene.add(mesh);
}
const sun = new T.DirectionalLight(0xffedd4, 2.4);
sun.position.set(13, -9, 21);
sun.castShadow = true;
Object.assign(sun.shadow.camera, {
  left: -17,
  right: 17,
  top: 21,
  bottom: -17,
  far: 60,
});
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.018;
const lamp = new T.PointLight(0xffe6c6, 9, 7);
lamp.position.z = 2.7;
scene.add(sun, lamp, new T.AmbientLight(0xfffaff, 1.35));
let yaw = 0,
  pitch = 0.32,
  autoLook = true;
const pos = camera.position;
function jump(x, angle) {
  ceilingView = angle > 1;
  onresize();
  autoLook = true;
  pos.set(x, 0, 1.65);
  yaw = 0;
  pitch = angle;
}
document.getElementById("outside").onclick = () => jump(22, 0.32);
document.getElementById("aisle").onclick = () => jump(2.75, 0.1);
document.getElementById("ceiling").onclick = () => {
  jump(0, 1.54);
  autoLook = false;
};
jump(22, 0.32);
const keys = new Set();
onkeydown = (e) => keys.add(e.code);
onkeyup = (e) => keys.delete(e.code);
onblur = () => keys.clear();
const canvas = renderer.domElement;
canvas.onpointerdown = (e) => canvas.setPointerCapture(e.pointerId);
canvas.onpointermove = (e) => {
  if (!canvas.hasPointerCapture(e.pointerId)) return;
  autoLook = false;
  yaw += e.movementX * 0.004;
  pitch = T.MathUtils.clamp(pitch - e.movementY * 0.004, -1.54, 1.54);
};
for (const b of document.querySelectorAll("[data-key]")) {
  b.onpointerdown = (e) => {
    b.setPointerCapture(e.pointerId);
    keys.add(b.dataset.key);
  };
  b.onlostpointercapture = () => keys.delete(b.dataset.key);
}
function allowed(x, y) {
  const a = Math.abs(x),
    b = Math.abs(y);
  const radius = Math.max(a, b, (a + b) / Math.SQRT2);
  if (radius > 4.7)
    return (
      !(Math.abs(x - 9.1) < 1.12 && Math.abs(b - 2.3) < 0.45) &&
      !(Math.abs(x - 11.5) < 0.8 && Math.abs(y - 2.4) < 0.8)
    );
  if (radius > 3.7) return x > 0 && b < 0.66;
  if (x < -2.7 && b < 1.7) return false;
  return !(x > -1.6 && x < 1.9 && b > 0.54 && b < 3.1);
}
let last = 0;
renderer.setAnimationLoop((time) => {
  const dt = Math.min(0.05, (time - last) / 1000);
  last = time;
  const f =
    Number(keys.has("KeyW") || keys.has("ArrowUp")) -
    Number(keys.has("KeyS") || keys.has("ArrowDown"));
  const r =
    Number(keys.has("KeyD") || keys.has("ArrowRight")) -
    Number(keys.has("KeyA") || keys.has("ArrowLeft"));
  const speed = dt * (pos.x > 6 ? 2.45 : 1.35);
  const c = Math.cos(yaw),
    s = Math.sin(yaw);
  const x = pos.x + speed * (-f * c + r * s),
    y = pos.y + speed * (f * s + r * c);
  if (allowed(x, pos.y)) pos.x = x;
  if (allowed(pos.x, y)) pos.y = y;
  pos.z =
    1.65 +
    0.21 *
      T.MathUtils.clamp(
        5.5 -
          Math.max(
            Math.abs(pos.x),
            Math.abs(pos.y),
            (Math.abs(pos.x) + Math.abs(pos.y)) / Math.SQRT2,
          ),
        0,
        1,
      );
  if (autoLook) pitch = 0.18 + 0.14 * T.MathUtils.clamp((pos.x - 7) / 15, 0, 1);
  camera.lookAt(pos.x - c, pos.y + s, pos.z + Math.tan(pitch));
  renderer.render(scene, camera);
});
