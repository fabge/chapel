"""Generate the Blender scene and browser geometry from the same model."""

import base64
import json
from pathlib import Path

import bpy
import numpy as np
import trimesh
from mathutils import Vector

from build_chapel import ANGLES, P, architecture, box, face_frame, octagon, rod, solid
from grounds import HEDGES, TREES, courtyard, vegetation
from surfaces import SCALES, bake, project

colors = {
    "Trim": "b59a74",
    "Sandstone": "9b5846",
    "Copper": "476567",
    "Dark": "293236",
    "Gold": "ba8139",
    "Iron": "282425",
    "Wood": "60361e",
    "Grass": "708645",
    "Leaf": "466934",
    "Lime": "89a749",
    "Path": "ab8871",
    "Plaster": "f5e6ca",
    "Blue": "4974a2",
    "Tile": "91705b",
    "Light": "fff2bc",
    "Linen": "fff5df",
    "Marble": "524737",
    "Stone": "ffffff",
    "Glass": "ffffff",
}
textures = {"Stone": 35, "Glass": 31}
colors.update(
    Bark="544235",
    Field="82924a",
    Meadow="b1a268",
    Shade="324619",
    Ivory="fff0c1",
    Rose="df6272",
    Leaf="60812a",
    Lime="9cba48",
    Corpus="ffffff",
)
textures["Corpus"] = 37
parts = []
bake()
for surface in SCALES:
    colors[surface] = "ffffff"
    textures[surface] = surface
colors.update(Bulb="fdf5db", Groove="354f65")
crops = {
    "Lace": (0.15, 0.866, 0.85, 0.996),
    "Carving": (0.22, 0.534, 0.68, 0.682),
    "Crucifix": (0.393, 0.201, 0.524, 0.456),
}


def add(name, m, uv=None):
    if name in SCALES:
        uv = project(m, SCALES[name])
    parts.append((name, m, uv, None))


def panel(i, t, d, u, z, w, h):
    n, v, up = face_frame(t)
    center = d * n + u * v + z * up
    name = f"Painting {i}"
    colors[name] = "ffffff"
    textures[name] = 18 if i in crops else i
    left, top, right, bottom = crops.get(i, (0, 0, 1, 1))
    points = [center + a * w * v / 2 + b * h * up / 2 for a, b in [(1, -1), (-1, -1), (-1, 1), (1, 1)]]
    add(
        name,
        trimesh.Trimesh(points, [[0, 1, 2], [0, 2, 3]], process=False),
        [[left, 1 - bottom], [right, 1 - bottom], [right, 1 - top], [left, 1 - top]],
    )


for name, m in architecture(True):
    if name == "Stone":
        # Only the outer octagon has exposed stone. Recesses need UVs across the wall depth.
        outward = (m.face_normals[:, :2] * m.triangles_center[:, :2]).sum(axis=1)
        exterior = np.isclose(outward, 45)
        add("Plaster", m.submesh([~exterior], append=True))
        m = m.submesh([exterior], append=True)
        m.unmerge_vertices()
        nx, ny = m.vertex_normals[:, :2].T
        x, y, z = m.vertices.T
        add(name, m, np.c_[(nx * y - ny * x) / 14, z / 17])
    elif name == "Glass":
        t = np.arctan2(m.centroid[1], m.centroid[0])
        u = m.vertices @ face_frame(t)[1]
        z = m.vertices[:, 2]
        add(name, m, np.c_[0.495 + 0.47 * u / np.ptp(u), 0.018 + 0.92 * (z - z.min()) / np.ptp(z)])
    else:
        add(name, m)

add("Tile", octagon([(39, 1.9), (39, 2.1)]))
for i in range(-9, 10):
    for j in range(-9, 10):
        if abs(i) + abs(j) <= 13:
            add("Tile", box(i * 4, j * 4, 2.1, 3.94, 3.94, 0.12))

add("Blue", octagon([(39.2, 53.8), (39.2, 56)]))
bulbs = []
for t in ANGLES:
    n, v, up = face_frame(t)
    corner = face_frame(t + P)[0]
    for r in np.arange(1, 39, 1.1):
        a = r * n + 53.8 * up
        add("Groove", rod(a - r * np.tan(P) * v, a + r * np.tan(P) * v, 0.036))
    add("Dark", rod(53.65 * up, 42 * corner + 53.65 * up, 0.17))
    for r in [8, 38.8]:
        a = r * n + 53.6 * up
        add("Dark", rod(a - r * np.tan(P) * v, a + r * np.tan(P) * v, 0.22))
    rim = box(13 * np.cos(P), 0, 39, 0.48, 26 * np.sin(P) + 0.12, 0.62)
    rim.apply_transform(trimesh.transformations.rotation_matrix(t, up))
    add("Gold", rim)
    a = 13 * corner + 39 * up
    add("Gold", rod(a, 39 * up, 0.095))
    add("Gold", rod(a, a - 0.9 * up, 0.24))
    for drop in [0.38, 0.74, 0.88]:
        add("Gold", rod(a - (drop - 0.05) * up, a - drop * up, 0.31))
    bulb = a - 1.42 * up
    bulbs.append(bulb / 10)
    add("Bulb", trimesh.creation.icosphere(3, 0.61).apply_translation(bulb))
    add("Light", rod(bulb - 0.14 * v, bulb + 0.14 * v, 0.045))
add("Gold", rod([0, 0, 39], [0, 0, 54], 0.15))
add(
    "Gold",
    solid(
        [
            (0.12, 36.5),
            (0.38, 37),
            (0.21, 37.5),
            (0.66, 37.9),
            (0.66, 38.2),
            (0.48, 38.4),
            (0.48, 38.7),
            (0.94, 38.8),
            (0.94, 39.2),
            (0.4, 39.5),
            (0.24, 40),
        ],
        32,
    ),
)
add("Gold", solid([(0.23, 52.8), (0.85, 53.5), (0.85, 54)], 32))
panel(17, np.pi, 38.7, 0, 33, 31, 42)
for t, ids in [(ANGLES[2], [11, 10]), (ANGLES[6], [12, 13])]:
    for offset, i in zip([10, -10], ids, strict=False):
        panel(i, t, 38.8, offset, 29, 8, 16)
for t in [ANGLES[1], ANGLES[7]]:
    panel(14, t, 38.8, 0, 10, 19, 8)
add("Marble", box(-34, 0, 7, 9, 30, 10))
add("Marble", box(-34, 0, 12, 10, 31, 0.65))
add("Marble", box(-34, 0, 11.4, 9.7, 30.6, 0.38))
add("Linen", box(-31, 0, 12.5, 6, 18, 0.24))
add("Linen", box(-28, 0, 11.72, 0.1, 18, 1.65))
panel("Lace", np.pi, 27.93, 0, 11.72, 18, 1.65)
add("Gold", box(-36, 0, 13.55, 3, 13, 2.5))
panel("Carving", np.pi, 34.45, 0, 13.55, 13, 2.5)
add("Wood", box(-36, 0, 17, 0.4, 0.4, 5))
add("Wood", box(-36, 0, 18, 0.4, 3.4, 0.4))
panel("Crucifix", np.pi, 35.73, 0, 17.33, 3.6, 5.25)
for s in [-1, 1]:
    for y in [4, 10]:
        p = np.array([-35, s * y, 14.8 if y == 4 else 12.35])
        add("Gold", rod(p, p + up * 0.7, 0.14))
        add("Gold", rod(p + up * 0.7, p + up * 0.82, 0.54))
        add("Linen", rod(p + up * 0.82, p + up * 1.7, 0.41))
    for h in [5, 8, 9]:
        add("Iron", box(-26, s * 4.25, h, 2.1, 8.5, 0.15))
    add("Iron", rod([-26, s * 8, 2.3], [-26, 0, 5], 0.065))
    add("Iron", rod([-26, s * 8, 8], [-26, 0, 5], 0.065))
    for y in [7.6, 8.5]:
        add("Iron", rod([-26, s * y, 2], [-26, s * y, 9], 0.12))
    for k in range(3):
        add("Iron", box(-26, s * 4.25, 9.5 + k * 0.48, 0.18, 8.5, 0.09))
    for k in range(7):
        add("Gold", rod([-26, s * (0.55 + k), 9], [-26, s * (0.55 + k), 9.44], 0.36))
    add("Wood", box(49, s * 8.6, 14, 8.5, 0.7, 24))
    for z in [6, 14, 22]:
        add("Wood", box(49, s * 8.6, z, 6.6, 1, 6.6))
    for x in [-12, -3, 6, 15]:
        add("Wood", box(x, s * 18, 6.6, 4.4, 22, 0.55))
        add("Wood", box(x + 2, s * 18, 9, 0.6, 22, 6))
        add("Wood", box(x + 2, s * 18, 12.1, 0.94, 22.4, 0.48))
        add("Wood", box(x - 1.6, s * 18, 3.2, 1.4, 21, 0.34))
        for y in [7, 29]:
            add("Wood", box(x, s * y, 9.2, 5.25, 0.93, 0.42))
            add("Wood", box(x, s * y, 2.48, 5.6, 1, 0.62))
            add("Wood", box(x, s * y, 5.6, 5, 0.65, 7))
courtyard(add)
for name, geometry, instances in vegetation():
    parts.append((name, geometry, None, instances))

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
            shader.inputs["Emission Strength"].default_value = 4
    if name in SCALES or name == "Stone":
        bump = mat.node_tree.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.035 if name == "Stone" else 0.004
        bump.inputs["Strength"].default_value = 0.48
        mat.node_tree.links.new(tex.outputs[0], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs[0], shader.inputs["Normal"])
    if name in ("Wood", "Tile", "Marble"):
        shader.inputs["Roughness"].default_value = 0.32
    if name == "Bulb":
        shader.inputs["Transmission Weight"].default_value = 0.91
        shader.inputs["Roughness"].default_value = 0.1
        shader.inputs["IOR"].default_value = 1.46
    if name == "Light":
        shader.inputs["Emission Color"].default_value = rgb
        shader.inputs["Emission Strength"].default_value = 22
    if name in ("Gold", "Copper"):
        shader.inputs["Metallic"].default_value = 0.55
    materials[name] = mat
data = []
for name, m, uv, instances in parts:
    verts = (m.vertices / 10).round(5).tolist()
    faces = m.faces.tolist()
    mesh = bpy.data.meshes.new(name)
    mesh["part"] = len(data)
    mesh.from_pydata(verts, [], faces)
    if uv is not None:
        uv = np.asarray(uv).round(5).tolist()
        layer = mesh.uv_layers.new()
        for loop in mesh.loops:
            layer.data[loop.index].uv = uv[loop.vertex_index]
    for x, y, z, angle, size in instances or [(0, 0, 0, 0, 1)]:
        obj = bpy.data.objects.new(name, mesh)
        obj.location = (x, y, z)
        obj.rotation_euler.z = angle
        obj.scale = (size,) * 3
        scene.collection.objects.link(obj)
    mesh.materials.append(materials[name])
    data.append([name, verts, faces, uv, instances])
Path("scene.json").write_text(json.dumps([colors, images, data, TREES, HEDGES], separators=(",", ":")))
scene.world = bpy.data.worlds.new("Daylight")
scene.world.use_nodes = True
nodes = scene.world.node_tree.nodes
sky = nodes.new("ShaderNodeTexSky")
sky.sky_type = "NISHITA"
sky.sun_elevation = np.deg2rad(40)
sky.sun_rotation = np.deg2rad(32)
sky.sun_disc = False
background = nodes.get("Background")
background.inputs["Strength"].default_value = 0.18
scene.world.node_tree.links.new(sky.outputs[0], background.inputs[0])
bpy.ops.object.light_add(type="SUN", location=(10, -5, 10))
sun = bpy.context.object
sun.rotation_euler = (-sun.location).to_track_quat("-Z", "Y").to_euler()
sun.data.energy = 5
sun.data.angle = 0.12
bpy.ops.object.light_add(type="POINT", location=(0, 0, 2.85))
lamp = bpy.context.object.data
lamp.energy = 55
lamp.color = (1, 0.82, 0.59)
lamp.shadow_soft_size = 1.1
for center in bulbs:
    bpy.ops.object.light_add(type="POINT", location=center - [0, 0, 0.165])
    bulb_light = bpy.context.object.data
    bulb_light.energy = 15
    bulb_light.color = (1, 0.81, 0.56)
    bulb_light.shadow_soft_size = 0.13
for t in ANGLES:
    if np.isclose(np.sin(t), 0):
        continue
    n, _, up = face_frame(t)
    bpy.ops.object.light_add(type="AREA", location=3.87 * n + 3 * up)
    window = bpy.context.object
    window.rotation_euler = Vector(-n).to_track_quat("-Z", "Y").to_euler()
    window.data.shape = "RECTANGLE"
    window.data.size = 0.8
    window.data.size_y = 2.55
    window.data.energy = 99 if n[1] < 0 else 22
    window.data.color = (0.84, 0.92, 1)
bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 22
cam.data.clip_start = 0.025
for frame, pos, target in [
    (1, (23, -2.6, 1.65), (0, 0, 8.15)),
    (114, (14.8, -1.25, 1.65), (0, 0, 4.35)),
    (150, (10, -1.2, 1.65), (0, 0, 2.4)),
    (198, (7, 0, 1.65), (0, 0, 2.1)),
    (240, (4.5, 0, 1.85), (-3, 0, 2.1)),
    (265, (2.75, 0, 1.85), (-3.9, 0, 2.98)),
    (320, (0, 0, 1.85), (-3.9, 0, 2.8)),
    (380, (-1, 0, 1.85), (-3.9, 0, 2.9)),
]:
    cam.location = pos
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
    for key in ["location", "rotation_euler"]:
        cam.keyframe_insert(key, frame=frame)
scene.frame_end = 380
scene.view_settings.look = "AgX - High Contrast"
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
for f, file in [(1, "approach"), (114, "forecourt"), (265, "interior"), (320, "fixture"), (320, "grounds")]:
    scene.frame_set(f)
    if file == "fixture":
        cam.animation_data_clear()
        cam.location = (0.22, -0.12, 1.8)
        cam.rotation_euler = (Vector((0, 0, 4)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 15
    if file == "grounds":
        cam.location = (-19, -25, 30)
        cam.rotation_euler = (Vector((1, 0, 5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 29
    scene.render.filepath = str(Path(file + ".png").resolve())
    bpy.ops.render.render(write_still=True)
