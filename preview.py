#!/usr/bin/env python3
"""Render clean preview PNGs of chapel.stl (headless, painter's-algorithm sorted)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
import numpy as np
import trimesh

m = trimesh.load("chapel.stl")
v, f, n = m.vertices, m.faces, m.face_normals
center = m.bounds.mean(axis=0)
tri_centroids = v[f].mean(axis=1)

light = np.array([0.4, -0.7, 0.65]); light /= np.linalg.norm(light)
base = np.array([0.82, 0.74, 0.57])  # sandstone


def render(ax, elev, azim, title=""):
    e, a = np.radians(elev), np.radians(azim)
    cam = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    order = np.argsort(tri_centroids @ cam)          # back -> front
    shade = np.clip(n @ light, 0.18, 1.0)
    colors = base[None, :] * shade[:, None]
    pc = Poly3DCollection(v[f][order], facecolors=colors[order],
                          edgecolors=(0, 0, 0, 0.08), linewidths=0.2)
    ax.add_collection3d(pc)
    b = m.bounds
    ax.set_xlim(b[0][0], b[1][0]); ax.set_ylim(b[0][1], b[1][1]); ax.set_zlim(b[0][2], b[1][2])
    ax.set_box_aspect(b[1] - b[0])
    ax.view_init(elev=elev, azim=azim)
    ax.set_axis_off(); ax.set_title(title)


fig = plt.figure(figsize=(16, 6.5))
for i, (name, el, az) in enumerate(
        [("door / front", 10, -90), ("three-quarter", 20, -52), ("side", 8, -5)]):
    render(fig.add_subplot(1, 3, i + 1, projection="3d"), el, az, name)
fig.tight_layout(); fig.savefig("preview.png", dpi=120, bbox_inches="tight")

# turntable
fig2 = plt.figure(figsize=(16, 4.2))
for i, az in enumerate(range(-90, 90, 45)):
    render(fig2.add_subplot(1, 4, i + 1, projection="3d"), 14, az, f"{az}°")
fig2.tight_layout(); fig2.savefig("turntable.png", dpi=110, bbox_inches="tight")
print("wrote preview.png, turntable.png")
