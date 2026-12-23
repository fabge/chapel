"""Render a compact architectural portrait for the browser and iOS."""

from math import cos, sin, tau
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
from mathutils import Vector
from PIL import Image

bpy.ops.wm.open_mainfile(filepath=str(Path("chapel.blend").resolve()))
scene = bpy.context.scene
cam = scene.camera
cam.animation_data_clear()
cam.data.type = "ORTHO"
cam.data.ortho_scale = 18
cam.location = (30, -9, 12)
cam.rotation_euler = (Vector((0, 0, 6.8)) - cam.location).to_track_quat("-Z", "Y").to_euler()
for obj in scene.objects:
    if obj.type != "MESH":
        continue
    center = sum((Vector(p) for p in obj.bound_box), Vector()) / 8
    if (
        obj.active_material.name
        in {
            "Land",
            "Horizon",
            "Hills",
            "Turbine",
            "Cast",
            "Plinth",
            "Stations",
            "Gravel",
            "Tuft",
            "Canopy",
            "Foliage",
            "Clipped",
            "Grass",
            "Path",
            "Field",
            "Meadow",
            "Hedge",
            "Bark",
            "Ivory",
            "Rose",
            "Lime",
            "Shade",
            "Leaf",
        }
        or center.xy.length > 5.4
    ):
        obj.hide_render = True
    else:
        obj.scale.z *= 0.77


def backdrop(name, vertices, depth, color):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, y, -depth) for x, y in vertices], [], [list(range(len(vertices)))])
    obj = bpy.data.objects.new(name, mesh)
    obj.parent = cam
    scene.collection.objects.link(obj)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    light = nodes.new("ShaderNodeEmission")
    light.inputs["Color"].default_value = (*color, 1)
    mat.node_tree.links.new(light.outputs[0], nodes["Material Output"].inputs["Surface"])
    mesh.materials.append(mat)
    obj.visible_shadow = False
    obj.visible_diffuse = False
    obj.visible_glossy = False
    return mat


sky = backdrop("Sky", [(-10, -10), (10, -10), (10, 10), (-10, 10)], 60, (1, 1, 1))
nodes = sky.node_tree.nodes
link = sky.node_tree.links.new
coords = nodes.new("ShaderNodeTexCoord")
split = nodes.new("ShaderNodeSeparateXYZ")
ramp = nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.elements[0].position = 0.16
ramp.color_ramp.elements[0].color = (2, 1.16, 0.41, 1)
ramp.color_ramp.elements[1].color = (0.012, 0.19, 0.52, 1)
link(coords.outputs["Generated"], split.inputs[0])
link(split.outputs["Y"], ramp.inputs[0])
link(ramp.outputs[0], nodes["Emission"].inputs[0])
backdrop(
    "Sun",
    [(4.7 + 2.55 * cos(tau * i / 96), 2.6 + 2.55 * sin(tau * i / 96)) for i in range(96)],
    58,
    (3, 1.55, 0.29),
)
backdrop("Hills", [(-10, -10), (10, -10), (10, -4), (6, -4.4), (-10, -5.7)], 55, (0.19, 0.33, 0.12))
backdrop("Meadow", [(-10, -10), (10, -10), (10, -6.6), (-10, -4.7)], 54, (0.085, 0.19, 0.075))
backdrop("Green", [(-10, -10), (10, -10), (10, -6.4), (-10, -7.7)], 53, (0.04, 0.105, 0.065))
backdrop(
    "Shadow",
    [(0.6 + 5.45 * cos(tau * i / 96), -6.95 + 0.94 * sin(tau * i / 96)) for i in range(96)],
    52,
    (0.028, 0.069, 0.042),
)
scene.render.resolution_x = scene.render.resolution_y = 720
scene.cycles.samples = 10
with TemporaryDirectory() as tmp:
    scene.render.filepath = str(Path(tmp) / "portrait.png")
    bpy.ops.render.render(write_still=True)
    icon = Image.open(scene.render.filepath).convert("RGB")
    icon.resize((180, 180), Image.Resampling.LANCZOS).save("apple-touch-icon.png")
    icon.save("favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
