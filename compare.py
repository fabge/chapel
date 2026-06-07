#!/usr/bin/env python3
"""Render chapel.stl at a chosen camera angle and lay it beside a reference photo.

    python compare.py [elev] [azim] [photo]

Writes compare.png (photo | render, same height) so the model can be tuned to match.
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh
from PIL import Image

elev  = float(sys.argv[1]) if len(sys.argv) > 1 else 6.0
azim  = float(sys.argv[2]) if len(sys.argv) > 2 else -60.0
photo = sys.argv[3] if len(sys.argv) > 3 else "photos/04_side_daylight_BEST.png"

m = trimesh.load("chapel.stl")
v, f, n = m.vertices, m.faces, m.face_normals
tri = v[f].mean(axis=1)
light = np.array([0.4, -0.7, 0.65]); light /= np.linalg.norm(light)
base = np.array([0.78, 0.76, 0.72])  # neutral stone/copper grey

e, a = np.radians(elev), np.radians(azim)
cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
order = np.argsort(tri @ cam)
shade = np.clip(n @ light, 0.22, 1.0)
colors = base[None, :] * shade[:, None]

fig = plt.figure(figsize=(6, 8))
ax = fig.add_subplot(111, projection="3d")
ax.add_collection3d(Poly3DCollection(v[f][order], facecolors=colors[order], edgecolors="none"))
b = m.bounds
ax.set_xlim(b[0][0], b[1][0]); ax.set_ylim(b[0][1], b[1][1]); ax.set_zlim(b[0][2], b[1][2])
ax.set_box_aspect(b[1] - b[0])
ax.view_init(elev=elev, azim=azim)
ax.set_axis_off()
fig.savefig("compare_render.png", dpi=120, bbox_inches="tight", transparent=True, pad_inches=0)
plt.close(fig)

# side-by-side, matched height
ph = Image.open(photo).convert("RGB")
rn = Image.open("compare_render.png").convert("RGBA")
bg = Image.new("RGB", rn.size, (255, 255, 255)); bg.paste(rn, mask=rn.split()[3]); rn = bg
H = 760
ph = ph.resize((round(ph.width * H / ph.height), H))
rn = rn.resize((round(rn.width * H / rn.height), H))
out = Image.new("RGB", (ph.width + rn.width + 24, H), (255, 255, 255))
out.paste(ph, (0, 0)); out.paste(rn, (ph.width + 24, 0))
out.save("compare.png")
print(f"wrote compare.png  (elev={elev}, azim={azim}, photo={photo})")
