import * as T from "three";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import compressed from "./scene.json";
const stream = new Blob([compressed])
  .stream()
  .pipeThrough(new DecompressionStream("gzip"));
const [
  palette,
  images,
  parts,
  trees,
  stations,
  hedges,
  roughness,
  relief,
  atlas,
  lighting,
  probes,
] = await new Response(stream).json();
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(63, 1, 0.05, 12000);
camera.up.set(0, 0, 1);
const HAZE = 0xb1b4be;
const SUN = new T.Vector3(10, -5, 12);
const sky = new T.SphereGeometry(11000, 64, 48).rotateX(Math.PI / 2);
const skyUv = sky.attributes.uv;
// Turn the photographed sun, 60% across the panorama, to the sun lamp.
const turn = 0.1 + Math.atan2(SUN.y, SUN.x) / (2 * Math.PI);
for (let i = 0; i < skyUv.count; i++) skyUv.setX(i, turn - skyUv.getX(i));
const skyMap = new T.TextureLoader().load("data:image/webp;base64," + images.Sky);
skyMap.colorSpace = T.SRGBColorSpace;
skyMap.wrapS = T.RepeatWrapping;
const dome = new T.Mesh(
  sky,
  new T.MeshBasicMaterial({ map: skyMap, side: T.BackSide, fog: false }),
);
scene.add(dome);
scene.fog = new T.FogExp2(HAZE, 0.00018);
const renderer = new T.WebGLRenderer({ antialias: true });
document.body.append(renderer.domElement);
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = T.PCFShadowMap;
renderer.toneMapping = T.NeutralToneMapping;
renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
let dirty = true;
let ceilingView = false,
  fixed = false;
onresize = () => {
  if (fixed) return;
  dirty = true;
  camera.aspect = innerWidth / innerHeight;
  camera.fov = T.MathUtils.radToDeg(
    2 * Math.atan((ceilingView ? 1.05 : 0.615) / Math.min(1, camera.aspect)),
  );
  camera.updateProjectionMatrix();
  renderer.setSize(innerWidth, innerHeight);
};
onresize();
const materials = {};
function repeating(name) {
  const map = new T.TextureLoader().load(
    "data:image/webp;base64," + images[name],
  );
  map.wrapS = map.wrapT = T.RepeatWrapping;
  map.anisotropy = 8;
  return map;
}
// The aerial photo resolves 20 cm. Add close-up grain for asphalt, soil and grass.
function groundDetail(mat) {
  const kinds = { value: repeating("Kinds") };
  const grain = { value: repeating("Ground") };
  mat.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { kinds, grain });
    shader.fragmentShader = shader.fragmentShader
      .replace("void main() {", "uniform sampler2D kinds, grain;\nvoid main() {")
      .replace(
        "#include <map_fragment>",
        `$&
        vec3 kind = texture2D(kinds, vMapUv).rgb;
        vec3 fine = texture2D(grain, vMapUv * 150.0).rgb;
        vec3 wide = texture2D(grain, vMapUv.yx * 31.0).rgb;
        vec3 mixed = fine * mix(vec3(1.0), wide * 2.0, 0.5);
        float detail = mix(mix(mixed.b, mixed.g, kind.g), mixed.r, kind.r) * 2.0;
        diffuseColor.rgb *= mix(1.0, detail, 0.9);`,
      );
  };
}
const environments = probes.map((image) => {
  const map = new T.TextureLoader().load("data:image/jpeg;base64," + image);
  map.mapping = T.EquirectangularReflectionMapping;
  map.colorSpace = T.SRGBColorSpace;
  return map;
});
function reflect(mat, inside) {
  mat.envMap = environments[inside ? 0 : 1];
  mat.envMapRotation.x = Math.PI / 2;
  mat.envMapIntensity = inside ? 0.55 : 0.42;
}
for (const [name, hex] of Object.entries(palette)) {
  const mat = new T.MeshStandardMaterial({
    color: "#" + hex,
    roughness: roughness[name] ?? 0.78,
    side: T.DoubleSide,
  });
  if (images[name]) {
    const map = new T.TextureLoader().load(
      "data:image/webp;base64," + images[name],
    );
    map.colorSpace = T.SRGBColorSpace;
    map.wrapS = map.wrapT = T.RepeatWrapping;
    map.anisotropy = 8;
    mat.map = map;
    if (relief[name]) {
      const surface = new T.TextureLoader().load(
        "data:image/webp;base64," + images[name + "Surface"],
      );
      surface.wrapS = surface.wrapT = T.RepeatWrapping;
      mat.bumpMap = mat.roughnessMap = surface;
      mat.bumpScale = relief[name];
      mat.roughness = 1;
    }
    if (name === "Glass") {
      mat.emissiveMap = map;
      mat.emissive.set(0xffffff);
    }
  }
  if (name === "Light") mat.emissive.set(0xffdf98);
  if (name === "Gold" || name === "Copper") {
    mat.metalness = name === "Gold" ? 0.82 : 0.25;
  }
  if (name === "Bulb") {
    mat.transparent = true;
    mat.opacity = 0.32;
    mat.depthWrite = false;
    mat.roughness = 0.14;
    mat.emissive.set(0x856237);
  }
  // Glass shows the sky, which only its outside reflects noticeably.
  if (name !== "Glass" && (roughness[name] < 0.6 || name === "Bulb"))
    reflect(mat, ["Gold", "Bulb", "Marble", "Wood"].includes(name));
  if (name === "Land") groundDetail(mat);
  if (name === "Foliage" || name === "Clipped") mat.alphaTest = 0.4;
  if (name === "Foliage") {
    // Both sides of a spray share the light of the crown.
    mat.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <normal_fragment_begin>",
        "float faceDirection=1.0;vec3 normal=normalize(vNormal);vec3 nonPerturbedNormal=normal;",
      );
    };
  }
  if (name === "Glass") {
    // Seen from outside, the panes are dark against the unlit interior.
    mat.onBeforeCompile = (shader) => {
      shader.fragmentShader = shader.fragmentShader.replace(
        "#include <emissivemap_fragment>",
        "$&\nif(gl_FrontFacing){totalEmissiveRadiance*=0.05;diffuseColor.rgb*=0.5;}",
      );
    };
  }
  mat.name = name;
  materials[name] = mat;
}
const groups = {};
const CROWN = new T.Vector3(0, 0, 4.2);
const rounded = new T.Vector3();
const lightMap = new T.TextureLoader().load("data:image/jpeg;base64," + atlas);
lightMap.colorSpace = T.SRGBColorSpace;
lightMap.channel = 1;
lightMap.generateMipmaps = false;
lightMap.minFilter = T.LinearFilter;
for (const [index, [name, verts, faces, uv, instances]] of parts.entries()) {
  const g = new T.BufferGeometry();
  g.setAttribute("position", new T.Float32BufferAttribute(verts.flat(), 3));
  if (uv) g.setAttribute("uv", new T.Float32BufferAttribute(uv.flat(), 2));
  g.setIndex(faces.flat());
  if (instances) {
    const geometry = g.toNonIndexed();
    geometry.computeVertexNormals();
    const { normal, position } = geometry.attributes;
    for (let i = 0; i < normal.count; i++) {
      // Grass blades take the light of the ground they grow from.
      if (name === "Tuft") normal.setXYZ(i, 0, 0, 1);
      // Leaf sprays take the light of the rounded crown.
      if (name === "Foliage") {
        rounded.fromBufferAttribute(position, i).sub(CROWN).normalize();
        normal.setXYZ(i, ...rounded);
      }
    }
    const leaves = new T.InstancedMesh(
      geometry,
      materials[name],
      instances.length,
    );
    instances.forEach(([x, y, z, angle, size], i) => {
      const matrix = new T.Matrix4().makeRotationZ(angle);
      matrix.scale(new T.Vector3(size, size, size));
      matrix.setPosition(x, y, z);
      leaves.setMatrixAt(i, matrix);
    });
    leaves.castShadow = true;
    leaves.receiveShadow = true;
    scene.add(leaves);
    continue;
  }
  const mesh = g.toNonIndexed();
  if (lighting[index]) {
    mesh.setAttribute("uv1", new T.Float32BufferAttribute(lighting[index], 2));
    const key = name + " interior";
    if (!materials[key]) {
      const mat = (materials[key] = materials[name].clone());
      if (mat.envMap) reflect(mat, true);
      mat.lightMap = lightMap;
      // The atlas stores a sixth of the irradiance. Tone mapping takes back the rest.
      mat.lightMapIntensity = Math.PI * 7.5;
      // Cycles supplies the entire diffuse term. Keep real-time specular highlights.
      mat.onBeforeCompile = (shader) => {
        shader.fragmentShader = shader.fragmentShader
          .replace(
            "#include <lights_fragment_begin>",
            "$&\nirradiance=vec3(0.0); reflectedLight.directDiffuse=vec3(0.0);",
          )
          .replace(
            "#include <lights_fragment_maps>",
            "$&\niblIrradiance=vec3(0.0);",
          );
      };
    }
    (groups[key] ??= []).push(mesh);
  } else (groups[name] ??= []).push(mesh);
}
const terrain = [];
const roofs = [];
for (const [name, group] of Object.entries(groups)) {
  const mesh = new T.Mesh(mergeGeometries(group), materials[name]);
  mesh.geometry.computeVertexNormals();
  if (name === "Land" || name === "Horizon") terrain.push(mesh);
  if (name.startsWith("Roof")) roofs.push(mesh);
  mesh.castShadow = !["Grass", "Land", "Horizon", "Hills", "Turbine", "Tuft", "Bulb", "Light"].includes(name);
  mesh.receiveShadow = true;
  scene.add(mesh);
}
const sun = new T.DirectionalLight(0xffedd4, 3.3);
sun.position.copy(SUN);
sun.castShadow = true;
Object.assign(sun.shadow.camera, {
  left: -60,
  right: 60,
  top: 60,
  bottom: -60,
  near: -60,
  far: 90,
});
sun.shadow.mapSize.set(4096, 4096);
sun.shadow.autoUpdate = false;
sun.shadow.needsUpdate = true;
sun.shadow.normalBias = 0.03;
sun.shadow.bias = -0.0004;
const lamp = new T.PointLight(0xffe6c6, 4, 7);
lamp.position.z = 2.7;
scene.add(sun, lamp);
const daylight = new T.PMREMGenerator(renderer);
skyMap.onUpdate = () => {
  skyMap.onUpdate = null;
  const surroundings = new T.Scene();
  surroundings.add(new T.Mesh(sky, dome.material));
  scene.environment = daylight.fromScene(surroundings, 0, 1, 12000).texture;
  scene.environmentIntensity = 1.25;
  dirty = true;
};
let yaw = 0,
  pitch = 0.32,
  autoLook = true;
const pos = camera.position;
function pathY(x) {
  return (
    -1.23 * T.MathUtils.smoothstep(x, 7, 10) -
    1.37 * T.MathUtils.smoothstep(x, 15, 23)
  );
}
const flight = document.querySelector("#flight");
const height = document.querySelector("#height");
let walking;
function setFlight(enabled) {
  keys.clear();
  if (enabled) {
    walking = { position: pos.clone(), yaw, pitch, autoLook, ceilingView };
    pos.set(19, -13, 23);
    yaw = Math.atan2(-pos.y, pos.x);
    pitch = Math.atan2(5 - pos.z, Math.hypot(pos.x, pos.y));
    autoLook = ceilingView = false;
  } else {
    pos.copy(walking.position);
    ({ yaw, pitch, autoLook, ceilingView } = walking);
    walking = null;
  }
  document.body.classList.toggle("flying", enabled);
  flight.textContent = enabled ? "Walk" : "Fly";
  flight.setAttribute("aria-pressed", String(enabled));
  onresize();
}
flight.onclick = () => {
  if (fixed || selecting) resume();
  setFlight(!walking);
};
function jump(x, angle) {
  if (walking) setFlight(false);
  finish();
  fixed = false;
  ceilingView = angle > 1;
  onresize();
  autoLook = true;
  pos.set(x, pathY(x), 1.65);
  yaw = 0;
  pitch = angle;
}
document.getElementById("outside").onclick = () => jump(23, 0.32);
document.getElementById("court").onclick = () => jump(14.8, 0.18);
document.getElementById("aisle").onclick = () => jump(2.75, 0.1);
document.getElementById("ceiling").onclick = () => {
  jump(0, 1.54);
  autoLook = false;
};
const keys = new Set();
onkeydown = (e) => {
  if (review && e.code === "KeyR" && !e.repeat) review.click();
  if (e.code === "KeyF" && !e.repeat && !e.metaKey && !e.ctrlKey)
    flight.click();
  if (walking && e.code === "Space") e.preventDefault();
  if (e.code === "Escape" && !e.repeat) {
    if (fixed || selecting) resume();
    else if (walking) setFlight(false);
  }
  if (fixed && e.code === "KeyB") original.hidden = false;
  keys.add(e.code);
};
onkeyup = (e) => {
  if (e.code === "KeyB") original.hidden = true;
  keys.delete(e.code);
};
onblur = () => {
  original.hidden = true;
  keys.clear();
};
const canvas = renderer.domElement;
const original = document.createElement("img");
original.style.cssText = "position:fixed;left:0;top:0;pointer-events:none";
original.hidden = true;
document.body.append(original);
const pin = document.createElement("span");
document.body.append(pin);
pin.style.cssText =
  "position:fixed;transform:translate(-50%,-50%);border:2px solid white;box-shadow:0 0 0 2px #c34a21;border-radius:50%;width:18px;height:18px;pointer-events:none";
pin.hidden = true;
const review =
    location.protocol === "file:" ? document.querySelector("#review") : null,
  notice = document.querySelector("output");
let selecting = false;
jump(23, 0.32);
function finish() {
  original.hidden = true;
  original.removeAttribute("src");
  pin.hidden = true;
  selecting = false;
  notice.hidden = true;
  canvas.style.cursor = "";
}
function resume() {
  finish();
  if (!fixed) return;
  const direction = camera.getWorldDirection(new T.Vector3());
  yaw = Math.atan2(direction.y, -direction.x);
  pitch = Math.asin(direction.z);
  ceilingView = camera.fov > 100;
  fixed = false;
  autoLook = false;
  keys.clear();
  onresize();
}
if (review) {
  review.hidden = false;
  review.onclick = () => {
    if (fixed) return resume();
    if (selecting) return finish();
    selecting = true;
    document.exitPointerLock();
    keys.clear();
    canvas.style.cursor = "crosshair";
    notice.hidden = false;
    notice.textContent =
      "Click a detail to save a note · Drop a saved JSON here to revisit · Esc to cancel";
  };
}
let drag;
canvas.onpointerdown = (e) => {
  if (fixed) return;
  if (!selecting) {
    // A click hands the mouse to the camera until Esc. Touch drags the scene.
    if (e.pointerType === "mouse") {
      canvas.requestPointerLock();
      return;
    }
    if (drag) return;
    drag = e;
    canvas.setPointerCapture(e.pointerId);
    return;
  }
  const pixel = [e.clientX / innerWidth, e.clientY / innerHeight];
  const ray = new T.Raycaster();
  ray.setFromCamera(new T.Vector2(pixel[0] * 2 - 1, 1 - pixel[1] * 2), camera);
  const hit = ray.intersectObjects(scene.children)[0];
  const material = hit.object.material.name || "Sky";
  const note = prompt("Feedback on " + material);
  finish();
  if (!note) return;
  renderer.render(scene, camera);
  const entry = {
    flying: Boolean(walking),
    note,
    material,
    point: hit.point.toArray(),
    pixel,
    position: pos.toArray(),
    rotation: camera.quaternion.toArray(),
    size: [innerWidth, innerHeight],
    focal: innerHeight / (2 * Math.tan((camera.fov * Math.PI) / 360)),
    screenshot: canvas.toDataURL("image/jpeg", 0.94),
  };
  const link = document.createElement("a");
  link.href = URL.createObjectURL(
    new Blob([JSON.stringify(entry)], { type: "application/json" }),
  );
  link.download = "chapel-" + Date.now() + ".json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 1000);
};
window.showCamera = ({ position, rotation, focal, size: [width, height] }) => {
  fixed = true;
  pos.fromArray(position);
  camera.quaternion.fromArray(rotation);
  camera.aspect = width / height;
  camera.fov = T.MathUtils.radToDeg(2 * Math.atan(height / (2 * focal)));
  camera.updateProjectionMatrix();
  const scale = Math.min(innerWidth / width, innerHeight / height);
  renderer.setSize(width * scale, height * scale);
  followSun();
  renderer.render(scene, camera);
};
if (review) {
  ondragover = (e) => e.preventDefault();
  ondrop = async (e) => {
    e.preventDefault();
    const file = e.dataTransfer.files[0];
    if (!file?.name.endsWith(".json")) return;
    const entry = JSON.parse(await file.text());
    finish();
    if (Boolean(entry.flying) !== Boolean(walking))
      setFlight(Boolean(entry.flying));
    window.showCamera(entry);
    if (entry.screenshot.startsWith("data:image/jpeg;base64,")) {
      original.src = entry.screenshot;
      original.width = canvas.clientWidth;
      original.height = canvas.clientHeight;
    }
    pin.hidden = false;
    pin.style.left = canvas.clientWidth * entry.pixel[0] + "px";
    pin.style.top = canvas.clientHeight * entry.pixel[1] + "px";
    notice.hidden = false;
    notice.textContent =
      entry.material +
      " · " +
      entry.note +
      " · Hold B for saved image · Esc to resume";
  };
}
T.DefaultLoadingManager.onLoad = () => {
  dirty = true;
  sun.shadow.needsUpdate = true;
  document.getElementById("loading")?.remove();
  window.loaded = true;
};

canvas.onlostpointercapture = (e) => {
  if (drag?.pointerId === e.pointerId) drag = null;
};
document.onpointerlockchange = () => {
  keys.clear();
  document.body.classList.toggle("steering", !!document.pointerLockElement);
};
document.onmousemove = (e) => {
  if (!document.pointerLockElement) return;
  autoLook = false;
  yaw += e.movementX * 0.002;
  pitch = T.MathUtils.clamp(pitch - e.movementY * 0.002, -1.54, 1.54);
};
canvas.onpointermove = (e) => {
  if (drag?.pointerId !== e.pointerId) return;
  autoLook = false;
  // Turn by the angle a pixel covers, so the grabbed point stays under the cursor.
  const angle =
    (2 * Math.tan(T.MathUtils.degToRad(camera.fov / 2))) / innerHeight;
  yaw += ((drag.clientX - e.clientX) * angle) / Math.max(0.3, Math.cos(pitch));
  pitch = T.MathUtils.clamp(
    pitch + (e.clientY - drag.clientY) * angle,
    -1.54,
    1.54,
  );
  drag = e;
};
for (const b of document.querySelectorAll("[data-key]")) {
  b.oncontextmenu = (e) => e.preventDefault();
  b.onpointerdown = (e) => {
    e.preventDefault();
    b.setPointerCapture(e.pointerId);
    keys.add(b.dataset.key);
  };
  b.onpointerup =
    b.onpointercancel =
    b.onlostpointercapture =
      () => keys.delete(b.dataset.key);
}
const down = new T.Raycaster(new T.Vector3(), new T.Vector3(0, 0, -1));
function ground(x, y) {
  if (Math.hypot(x, y) < 16) return 0;
  const origin = down.ray.origin;
  if (origin.x !== x || origin.y !== y) {
    origin.set(x, y, 100);
    down.floor = down.intersectObjects(terrain, false)[0].point.z + 0.03;
  }
  return down.floor;
}
const up = new T.Raycaster(new T.Vector3(), new T.Vector3(0, 0, 1));
function indoors(x, y) {
  up.ray.origin.set(x, y, ground(x, y));
  return up.intersectObjects(roofs, false).length > 0;
}
const way = stations.map(([x, y]) => new T.Vector3(x / 10, y / 10));
const nearest = new T.Vector3();
function besideStations(x, y) {
  const point = new T.Vector3(x, y);
  return way.slice(1).some((end, i) => {
    new T.Line3(way[i], end).closestPointToPoint(point, true, nearest);
    return nearest.distanceTo(point) < 10;
  });
}
// The shadow map covers 60 m around the visitor and moves in steps of 30 m.
function followSun() {
  const x = Math.round(pos.x / 30) * 30,
    y = Math.round(pos.y / 30) * 30;
  if (sun.target.position.x === x && sun.target.position.y === y) return;
  sun.target.position.set(x, y, ground(x, y));
  sun.position.copy(sun.target.position).add(SUN);
  sun.target.updateMatrixWorld();
  sun.shadow.needsUpdate = true;
}
function allowed(x, y) {
  if (Math.hypot(x, y) > 140 && !besideStations(x, y)) return false;
  if (Math.hypot(x, y) > 60 && indoors(x, y)) return false;
  const a = Math.abs(x),
    b = Math.abs(y);
  const radius = Math.max(a, b, (a + b) / Math.SQRT2);
  if (radius > 4.7)
    return (
      !hedges.some(
        ([cx, cy, w, h]) =>
          Math.abs(x - cx / 10) < w / 20 + 0.2 &&
          Math.abs(y - cy / 10) < h / 20 + 0.2,
      ) &&
      !trees.some(([cx, cy]) => Math.hypot(x - cx / 10, y - cy / 10) < 0.5) &&
      !stations.some(
        ([cx, cy]) => Math.hypot(x - cx / 10, y - cy / 10) < 0.7,
      ) &&
      !(Math.abs(x - 9.1) < 1.12 && Math.abs(b - 2.1) < 0.45) &&
      !(Math.abs(x - 10.8) < 0.8 && b < 0.8)
    );
  if (radius > 3.7) return x > 0 && b < 0.66;
  if (x < -2.7 && b < 1.7) return false;
  return !(x > -1.6 && x < 1.9 && b > 0.54 && b < 3.1);
}
canvas.addEventListener("webglcontextrestored", () => {
  dirty = true;
  sun.shadow.needsUpdate = true;
});
const rendered = new T.Matrix4();
let last = 0;
renderer.setAnimationLoop((time) => {
  if (fixed) return renderer.render(scene, camera);
  if (selecting) return;
  const dt = Math.min(0.05, (time - last) / 1000);
  last = time;
  const f =
    Number(keys.has("KeyW") || keys.has("ArrowUp")) -
    Number(keys.has("KeyS") || keys.has("ArrowDown"));
  const r =
    Number(keys.has("KeyD") || keys.has("ArrowRight")) -
    Number(keys.has("KeyA") || keys.has("ArrowLeft"));
  const speed =
    dt *
    (walking ? 6 / Math.max(1, Math.hypot(f, r)) : 2.45);
  if (autoLook) yaw = Math.atan2(-pos.y, Math.max(1, pos.x));
  const c = Math.cos(yaw),
    s = Math.sin(yaw);
  if (r) autoLook = false;
  const x = pos.x + speed * (-f * c + r * s);
  const y = autoLook && f ? pathY(x) : pos.y + speed * (f * s + r * c);
  if (walking) {
    const vertical =
      Number(keys.has("Space")) -
      Number(keys.has("ShiftLeft") || keys.has("ShiftRight"));
    if (Math.hypot(x, y) <= 230) {
      pos.x = x;
      pos.y = y;
    }
    pos.z = T.MathUtils.clamp(
      pos.z + vertical * dt * 5,
      ground(pos.x, pos.y) + 0.5,
      60,
    );
    const label = (pos.z - ground(pos.x, pos.y)).toFixed(1) + " m";
    if (height.textContent !== label) height.textContent = label;
  } else {
    if (allowed(x, pos.y)) pos.x = x;
    if (allowed(pos.x, y)) pos.y = y;
    pos.z =
      ground(pos.x, pos.y) +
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
    if (autoLook) pitch = 0.13 + 0.19 * T.MathUtils.smoothstep(pos.x, 12, 22);
  }
  camera.lookAt(pos.x - c, pos.y + s, pos.z + Math.tan(pitch));
  camera.updateMatrix();
  followSun();
  if (dirty || !rendered.equals(camera.matrix)) {
    renderer.render(scene, camera);
    rendered.copy(camera.matrix);
    dirty = false;
  }
});
