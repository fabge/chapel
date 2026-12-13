"""Generate the Blender scene and browser geometry from the same model."""

import base64
import json
import random
from pathlib import Path

import bpy
import numpy as np
import trimesh
from mathutils import Vector

from build_chapel import ANGLES, P, architecture, box, face_frame, octagon, rod

colors = {
    "Trim": "b59a74",
    "Sandstone": "9b5846",
    "Copper": "476567",
    "Dark": "293236",
    "Gold": "deaa49",
    "Iron": "282425",
    "Wood": "60361e",
    "Grass": "708645",
    "Leaf": "466934",
    "Lime": "89a749",
    "Path": "ab8871",
    "Plaster": "f5e6ca",
    "Blue": "567998",
    "Tile": "91705b",
    "Light": "fff2bc",
    "Linen": "fff5df",
    "Marble": "524737",
    "Stone": "ffffff",
    "Glass": "ffffff",
}
textures = {"Stone": 35, "Glass": 31}
parts = []


def add(name, m, uv=None):
    parts.append((name, m, uv))


def panel(i, t, d, u, z, w, h):
    n, v, up = face_frame(t)
    center = d * n + u * v + z * up
    name = f"Painting {i}"
    colors[name] = "ffffff"
    textures[name] = i
    points = [center + a * w * v / 2 + b * h * up / 2 for a, b in [(1, -1), (-1, -1), (-1, 1), (1, 1)]]
    add(
        name,
        trimesh.Trimesh(points, [[0, 1, 2], [0, 2, 3]], process=False),
        [[0, 0], [1, 0], [1, 1], [0, 1]],
    )


for name, m in architecture(True):
    if name == "Stone":
        # Separate the plastered inside faces from the rubble masonry.
        inside = np.linalg.norm(m.triangles_center[:, :2], axis=1) < 42.5
        inside &= (m.face_normals[:, :2] * m.triangles_center[:, :2]).sum(
            axis=1,
        ) < -38.9
        add("Plaster", m.submesh([inside], append=True))
        m = m.submesh([~inside], append=True)
    if name in ("Stone", "Glass"):
        r = np.arctan2(m.vertices[:, 1], m.vertices[:, 0])
        t = np.round(r / (2 * P)) * 2 * P
        u = -np.sin(t) * m.vertices[:, 0] + np.cos(t) * m.vertices[:, 1]
        z = m.vertices[:, 2]
        uv = np.c_[u / 14, z / 17] if name == "Stone" else np.c_[u / 9.2 + 0.5, (z - z.min()) / np.ptp(z)]
        add(name, m, uv)
    else:
        add(name, m)

add("Tile", octagon([(39, 1.9), (39, 2.1)]))
for i in range(-4, 5):
    for j in range(-4, 5):
        if max(abs(i), abs(j)) <= 3 and abs(i) + abs(j) <= 5:
            add("Path", box(i * 10, j * 10, 2.1, 9.85, 9.85, 0.12))
add("Blue", octagon([(39.2, 53.8), (39.2, 56)]))
for t in ANGLES:
    n, v, up = face_frame(t + P)
    add("Dark", rod(53.8 * up, 42 * n + 53.8 * up, 0.45))
    a = 16 * n + 39 * up
    b = 16 * face_frame(t + 3 * P)[0] + 39 * up
    add("Gold", rod(a, b, 0.36))
    add("Gold", rod(a, 47 * up, 0.17))
    add("Light", trimesh.creation.icosphere(2, 0.65).apply_translation(a))
add("Gold", rod([0, 0, 38], [0, 0, 55], 0.32))
panel(17, np.pi, 38.7, 0, 33, 31, 42)
for t, ids in [(ANGLES[2], [11, 10]), (ANGLES[6], [12, 13])]:
    for offset, i in zip([10, -10], ids, strict=False):
        panel(i, t, 38.8, offset, 29, 8, 16)
for t in [ANGLES[1], ANGLES[7]]:
    panel(14, t, 38.8, 0, 10, 19, 8)
add("Marble", box(-34, 0, 7, 9, 30, 10))
add("Linen", box(-33, 0, 12, 11, 30, 0.8))
add("Gold", box(-34, 0, 15, 0.55, 0.55, 6))
add("Gold", box(-34, 0, 16, 0.55, 4, 0.55))
for s in [-1, 1]:
    for y in [8, 11]:
        add("Linen", rod([-33, s * y, 12], [-33, s * y, 16], 0.35))
        add(
            "Light",
            trimesh.creation.icosphere(2, 0.38).apply_translation([-33, s * y, 16.3]),
        )
    add("Wood", box(49, s * 8.6, 14, 8.5, 0.7, 24))
    for z in [6, 14, 22]:
        add("Wood", box(49, s * 8.6, z, 6.6, 1, 6.6))
    for x in [-12, -3, 6, 15]:
        add("Wood", box(x, s * 18, 6.6, 4.4, 22, 0.55))
        add("Wood", box(x + 2, s * 18, 9, 0.6, 22, 6))
        for y in [7, 29]:
            add("Wood", box(x, s * y, 5.6, 5, 0.65, 7))
add("Grass", box(0, 0, -2, 5000, 5000, 2))
add("Path", box(174, 0, 0, 258, 26, 0.36))
add("Sandstone", box(49, 0, 0.52, 8, 22, 1))
add("Sandstone", box(45, 0, 1, 5, 21, 2))
add("Sandstone", box(115, 24, 2, 12, 12, 4))
add("Sandstone", box(115, 24, 8, 8, 8, 9))
add("Sandstone", box(115, 24, 13, 10, 10, 1.5))
add("Sandstone", box(115, 24, 26, 2, 2, 26))
add("Sandstone", box(115, 24, 33, 2, 16, 2))
rng = random.Random(23)
for x, y in [(60, -75), (65, 72), (-70, 62), (-80, -75), (135, 75), (145, -85)]:
    add("Wood", rod([x, y, 0], [x, y, 65], 2.7))
    for _ in range(13):
        b = [x + rng.uniform(-18, 18), y + rng.uniform(-18, 18), rng.uniform(52, 86)]
        add("Wood", rod([x, y, 32], b, 1))
        add(
            rng.choice(["Leaf", "Lime"]),
            trimesh.creation.icosphere(1, rng.uniform(14, 24)).apply_translation(b),
        )
for s in [-1, 1]:
    add("Wood", box(91, s * 23, 5, 19, 5, 1))
    add("Wood", box(91, s * 25, 8, 19, 0.7, 5))
    for x in [84, 98]:
        add("Iron", box(x, s * 23, 2.5, 1, 4, 5))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
materials = {}
images = {}
for name, color in colors.items():
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    rgb = (*tuple((c / 255) ** 2.2 for c in bytes.fromhex(color)), 1)
    shader.inputs["Base Color"].default_value = rgb
    mat.diffuse_color = rgb
    if name in textures:
        path = Path(f"textures/{textures[name]}.jpg")
        images[name] = base64.b64encode(path.read_bytes()).decode()
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(str(path.resolve()))
        tex.image.pack()
        mat.node_tree.links.new(tex.outputs[0], shader.inputs["Base Color"])
        if name == "Glass":
            mat.node_tree.links.new(tex.outputs[0], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = 2
    if name == "Light":
        shader.inputs["Emission Color"].default_value = rgb
        shader.inputs["Emission Strength"].default_value = 6
    if name in ("Gold", "Copper"):
        shader.inputs["Metallic"].default_value = 0.55
    materials[name] = mat
data = []
for name, m, uv in parts:
    verts = (m.vertices / 10).round(5).tolist()
    faces = m.faces.tolist()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    if uv is not None:
        uv = np.asarray(uv).round(5).tolist()
        layer = mesh.uv_layers.new()
        for loop in mesh.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(materials[name])
    data.append([name, verts, faces, uv])
Path("scene.json").write_text(json.dumps([colors, images, data], separators=(",", ":")))
scene.world = bpy.data.worlds.new("Daylight")
scene.world.color = (0.55, 0.72, 1)
bpy.ops.object.light_add(type="SUN", location=(10, -6, 16))
sun = bpy.context.object
sun.rotation_euler = (-sun.location).to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 4
sun.data.angle = 0.12
bpy.ops.object.light_add(type="POINT", location=(0, 0, 3.8))
lamp = bpy.context.object.data
lamp.energy = 540
lamp.color = (1, 0.82, 0.59)
lamp.shadow_soft_size = 1.1
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 22
cam.data.clip_start = 0.025
for frame, pos, target in [
    (1, (22, -3, 1.65), (0, 0, 8.4)),
    (150, (10, 0, 1.65), (0, 0, 2.4)),
    (240, (4.5, 0, 1.85), (-3, 0, 2.1)),
    (265, (2.75, 0, 1.85), (-3.9, 0, 2.48)),
    (320, (0, 0, 1.85), (-3.9, 0, 2.8)),
    (380, (-1, 0, 1.85), (-3.9, 0, 2.9)),
]:
    cam.location = pos
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for key in ["location", "rotation_euler"]:
        cam.keyframe_insert(key, frame=frame)
scene.frame_end = 380
scene.render.engine = "CYCLES"
scene.cycles.samples = 14
scene.cycles.use_denoising = True
scene.render.resolution_x = 1440
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_perspective = "CAMERA"
            area.spaces.active.overlay.show_overlays = False
scene.frame_set(1)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(Path("chapel.blend").resolve()), compress=True)
for f, file in [(1, "approach"), (265, "interior")]:
    scene.frame_set(f)
    scene.render.filepath = str(Path(file + ".png").resolve())
    bpy.ops.render.render(write_still=True)
