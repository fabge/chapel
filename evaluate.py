"""Render calibrated views and assemble the offline comparison."""

import json
from pathlib import Path

import bpy
import numpy as np
import trimesh
from PIL import Image, ImageChops, ImageFilter, ImageStat

folder = Path("review")
views = json.loads((folder / "cameras.json").read_text())
baseline = folder / "baseline/cameras.json"
accepted = json.loads(baseline.read_text()) if baseline.exists() else {}
model = trimesh.load("chapel.stl")
if not model.is_volume or model.body_count != 1:
    raise ValueError("STL must be one closed volume")
bpy.ops.wm.open_mainfile(filepath=str(Path("chapel.blend").resolve()))
scene = bpy.context.scene
cam = scene.camera
cam.animation_data_clear()
cam.rotation_mode = "QUATERNION"
cam.data.sensor_fit = "HORIZONTAL"
scene.cycles.samples = 6
FOLIAGE = {"Leaf", "Lime", "Shade", "Canopy", "Foliage", "Clipped", "Ivory", "Rose", "Bark", "Hedge", "Tuft"}


def building_mask(step=4):
    """White where the camera sees the chapel or cross rather than sky, plants or ground."""
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    width, height = scene.render.resolution_x, scene.render.resolution_y
    top_right, _, bottom_left, top_left = cam.data.view_frame(scene=scene)
    grid = np.zeros((height // step, width // step), dtype="uint8")
    for row, column in np.ndindex(grid.shape):
        across, down = (column + 0.5) / grid.shape[1], (row + 0.5) / grid.shape[0]
        local = top_left + (top_right - top_left) * across + (bottom_left - top_left) * down
        direction = (cam.matrix_world.to_3x3() @ local).normalized()
        hit, point, _, _, obj, _ = scene.ray_cast(depsgraph, cam.matrix_world.translation, direction)
        if hit and obj.active_material.name not in FOLIAGE and point.xy.length < 12 and (point.z > 0.25 or point.xy.length < 4.7):
            grid[row, column] = 255
    return Image.fromarray(grid).resize((width, height), Image.Resampling.NEAREST)


for label, v in views.items():
    same_camera = accepted.get(label) == v
    cam.location = v["position"]
    x, y, z, w = v["rotation"]
    cam.rotation_quaternion = (w, x, y, z)
    scene.render.resolution_x, scene.render.resolution_y = v["size"]
    cam.data.lens = cam.data.sensor_width * v["focal"] / v["size"][0]
    scene.render.filepath = str((folder / f"{label}-Cycles.png").resolve())
    bpy.ops.render.render(write_still=True)
    photo = Image.open(folder / f"{label}-photo.jpg").convert("RGB")
    mask = building_mask()
    mask.save(folder / f"{label}-mask.png")
    v["metrics"] = {}
    for engine in ("Cycles", "Browser"):
        render = Image.open(folder / f"{label}-{engine}.png").convert("RGB")
        diff = ImageChops.difference(photo, render)
        edges = [im.convert("L").filter(ImageFilter.GaussianBlur(1)).filter(ImageFilter.FIND_EDGES).point(lambda x: min(255, x * 6)) for im in [photo, render]]
        v["metrics"][engine] = {
            "rgb": round(sum(ImageStat.Stat(diff, mask).mean) / 3, 1),
            "edge": round(ImageStat.Stat(ImageChops.difference(*edges), mask).mean[0], 1),
        }
        Image.merge("RGB", [edges[0], edges[1], edges[1]]).save(folder / f"{label}-{engine}-edges.png")
        d = diff.convert("L")
        Image.merge(
            "RGB",
            [
                d.point(lambda x: min(255, x * 3)),
                d.point(lambda x: max(0, x * 2 - 140)),
                d.point(lambda x: max(0, 70 - x)),
            ],
        ).save(folder / f"{label}-{engine}-heat.png")
    v["baseline"] = [e for e in v["metrics"] if same_camera and (folder / f"baseline/{label}-{e}.png").exists()]
    for engine in v["baseline"]:
        prior = Image.open(folder / f"baseline/{label}-{engine}.png").convert("RGB")
        difference = ImageChops.difference(photo, prior)
        v["metrics"][engine]["baseline"] = round(sum(ImageStat.Stat(difference, mask).mean) / 3, 1)
report = {"views": views, "ms": json.loads((folder / "times.json").read_text()), "height": round(model.extents[2], 1)}
(folder / "report.json").write_text(json.dumps(report, indent=2))
(folder / "index.html").write_text(Path("dashboard.html").read_text().replace("STUDY_DATA", json.dumps(report)))
