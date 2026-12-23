"""Bake the static interior into a second UV set for the offline viewer."""

import base64
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory

# bmesh only exists once bpy has loaded.
import bpy  # isort: skip
import bmesh
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter


def attach_slivers(mesh):
    """Unwrap thin wall triangles with their coplanar neighbours, since alone they cover no texels."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    layer = bm.loops.layers.uv["Lighting"]
    pending = {f for f in bm.faces if 2 * f.calc_area() < 0.15 * max(e.calc_length() for e in f.edges)}
    while pending:
        attached = set()
        for face in pending:
            for loop in face.loops:
                other = next((x for x in loop.link_loops if x.face not in pending), None)
                if other is None or other.face.normal.dot(face.normal) < 0.999:
                    continue
                corners = {x.vert: x[layer].uv.copy() for x in other.face.loops}
                a, b, c = (x.vert.co for x in other.face.loops)
                ua, ub, uc = corners.values()
                tip = loop.link_loop_prev
                s, t = np.linalg.lstsq(np.c_[b - a, c - a], np.array(tip.vert.co - a), rcond=None)[0]
                tip[layer].uv = ua + (ub - ua) * s + (uc - ua) * t
                for shared in (loop, loop.link_loop_next):
                    shared[layer].uv = corners[shared.vert]
                attached.add(face)
                break
        if not attached:
            break
        pending -= attached
    bm.to_mesh(mesh)
    bm.free()


bpy.ops.wm.open_mainfile(filepath=str(Path("chapel.blend").resolve()))
scene = bpy.context.scene
# Panoramas supply view-dependent reflections beyond the diffuse bake.
cam = scene.camera
cam.animation_data_clear()
cam.data.type = "PANO"
cam.data.panorama_type = "EQUIRECTANGULAR"
cam.rotation_euler = (np.pi / 2, 0, 0)
scene.render.resolution_x = 1024
scene.render.resolution_y = 512
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 93
scene.cycles.samples = 10
probes = []
with TemporaryDirectory() as tmp:
    for position in [(0, 0, 2.4), (7, 0, 6)]:
        cam.location = position
        scene.render.filepath = str(Path(tmp) / "environment.jpg")
        bpy.ops.render.render(write_still=True)
        probes.append(base64.b64encode(Path(scene.render.filepath).read_bytes()).decode())
scene.cycles.samples = 32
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
for _, obj in objects:
    if obj.active_material.name == "Plaster":
        attach_slivers(obj.data)
# Other islands may occupy the gaps that the attached triangles return to.
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(margin=0.001, margin_method="FRACTION")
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
# Encode linear irradiance in sRGB with room for bright highlights.
rgb[:] = np.clip(rgb / 6, 0, 1)
rgb[:] = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * rgb ** (1 / 2.4) - 0.055)
stream = io.BytesIO()
Image.fromarray((rgb[::-1] * 255).astype("uint8")).save(stream, format="JPEG", quality=96, subsampling=0)
data[8:] = [base64.b64encode(stream.getvalue()).decode(), uvs, probes]
source.write_text(json.dumps(data, separators=(",", ":")))
