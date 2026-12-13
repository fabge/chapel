"""Render calibrated views and assemble the offline comparison."""

import json
from pathlib import Path

import bpy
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
    v["metrics"] = {}
    for engine in ("Cycles", "Browser"):
        render = Image.open(folder / f"{label}-{engine}.png").convert("RGB")
        diff = ImageChops.difference(photo, render)
        edges = [im.convert("L").filter(ImageFilter.GaussianBlur(1)).filter(ImageFilter.FIND_EDGES).point(lambda x: min(255, x * 6)) for im in [photo, render]]
        v["metrics"][engine] = {
            "rgb": round(sum(ImageStat.Stat(diff).mean) / 3, 1),
            "edge": round(ImageStat.Stat(ImageChops.difference(*edges)).mean[0], 1),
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
        v["metrics"][engine]["baseline"] = round(sum(ImageStat.Stat(difference).mean) / 3, 1)
report = {"views": views, "ms": json.loads((folder / "times.json").read_text()), "height": round(model.extents[2], 1)}
(folder / "report.json").write_text(json.dumps(report, indent=2))
(folder / "index.html").write_text(Path("dashboard.html").read_text().replace("STUDY_DATA", json.dumps(report)))
