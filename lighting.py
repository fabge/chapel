"""Bake the static interior into a second UV set for the offline viewer."""

import base64
import io
import json
from pathlib import Path

import bpy
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

bpy.ops.wm.open_mainfile(filepath=str(Path("chapel.blend").resolve()))
scene = bpy.context.scene
scene.cycles.samples = 28
source = Path("scene.json")
data = json.loads(source.read_text())
atlas = bpy.data.images.new("Irradiance", 2048, 2048, float_buffer=True)
atlas.colorspace_settings.name = "Non-Color"
bpy.ops.object.select_all(action="DESELECT")
objects = []
for obj in scene.objects:
    if obj.type != "MESH":
        continue
    i = obj.data["part"]
    name, verts, *_ = data[2][i]
    if name not in ("Plaster", "Tile", "Blue", "Marble", "Wood", "Painting 17") or abs(verts[0][0]) > 4.5:
        continue
    corners = obj.data.attributes.new("corner_index", "INT", "CORNER")
    corners.data.foreach_set("value", np.arange(len(obj.data.loops), dtype=np.int32))
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    objects.append((i, obj))
    if not obj.data.uv_layers:
        obj.data.uv_layers.new()
    layer = obj.data.uv_layers.new(name="Lighting")
    obj.data.uv_layers.active = layer
    obj.data.uv_layers[0].active_render = True
for mat in {o.active_material for _, o in objects}:
    node = mat.node_tree.nodes.new("ShaderNodeTexImage")
    node.image = atlas
    mat.node_tree.nodes.active = node
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.00001)
bpy.ops.uv.smart_project(island_margin=0.001, margin_method="FRACTION")
bpy.ops.object.mode_set(mode="OBJECT")
uvs = {}
for i, obj in objects:
    coords = np.empty((len(obj.data.loops), 2), dtype="f")
    obj.data.uv_layers["Lighting"].data.foreach_get("uv", coords.ravel())
    indices = np.empty(len(coords), dtype=np.int32)
    obj.data.attributes["corner_index"].data.foreach_get("value", indices)
    assert np.array_equal(np.sort(indices), np.arange(len(data[2][i][2]) * 3))
    uvs[i] = coords[np.argsort(indices)].astype(float).round(5).ravel().tolist()
bpy.ops.object.join()
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"}, margin=2, uv_layer="Lighting")
pixels = np.array(atlas.pixels[:]).reshape(-1, 4)
print("lighting", np.percentile(pixels[:, 0], [10, 50, 90, 99]))
rgb = pixels.reshape(2048, 2048, 4)[:, :, :3]
# Keep empty texels outside UV islands out of the denoiser.
weight = gaussian_filter(np.any(rgb > 0, axis=2).astype(float), 1.2)
rgb[:] = gaussian_filter(rgb, (1.2, 1.2, 0)) / np.maximum(weight[:, :, None], 0.01)
pixels[:, :3] = np.sqrt(np.clip(pixels[:, :3] / 4, 0, 1))
stream = io.BytesIO()
Image.fromarray((rgb[::-1] * 255).astype("uint8")).save(stream, format="PNG")
data[5:] = [base64.b64encode(stream.getvalue()).decode(), uvs]
source.write_text(json.dumps(data, separators=(",", ":")))
