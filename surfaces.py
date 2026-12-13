"""Tileable material maps shared by Cycles and WebGL."""

from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

SCALES = {
    "Hedge": 16,
    "Road": 20,
    "Wood": 13,
    "Bark": 8,
    "Copper": 28,
    "Marble": 10,
    "Path": 12,
    "Tile": 12,
    "Sandstone": 9,
    "Trim": 9,
    "Plaster": 16,
    "Grass": 25,
}


def bake():
    rng = np.random.default_rng(1925)
    y, x = np.indices((512, 512)) / 512

    def noise(s):
        a = gaussian_filter(rng.standard_normal(x.shape), s, mode="wrap")
        return a / a.std()

    def save(name, base, variation):
        pixels = np.array(base) * (1 + variation[:, :, None])
        Image.fromarray(np.clip(pixels, 0, 255).astype("uint8")).save(
            Path("textures") / f"{name}.jpg",
            quality=92,
        )

    grit = noise(0.5)
    cloud = noise(19)
    flecks = noise(2)
    grain = noise((1, 26))
    save(
        "Wood",
        [68, 38, 22],
        0.09 * grain + 0.07 * noise((6, 45)) + 0.055 * np.sin(2 * np.pi * (y * 62 + cloud * 0.3)) + 0.04 * grit,
    )
    furrows = abs(np.sin(np.pi * (x * 22 + cloud * 0.57 + flecks * 0.13)))
    save("Bark", [81, 70, 53], 0.18 * noise((22, 2)) + 0.12 * cloud + 0.1 * grit - 0.42 * np.exp(-furrows * 6))
    save("Copper", [89, 128, 119], 0.095 * cloud + 0.09 * noise((29, 3)) + 0.08 * flecks + 0.04 * grit)
    veins = np.exp(-abs(np.sin(2 * np.pi * (x * 2 + y * 2 + 0.18 * cloud + 0.025 * flecks))) * 9)
    save("Marble", [86, 76, 58], 0.24 * cloud + 0.48 * veins + 0.1 * flecks + 0.06 * grit)
    save("Tile", [85, 72, 58], 0.09 * cloud + 0.08 * flecks + 0.05 * grit + 0.12 * veins)
    save("Sandstone", [148, 82, 70], 0.045 * cloud + 0.055 * flecks + 0.09 * grit)
    save("Trim", [175, 151, 117], 0.08 * cloud + 0.09 * flecks + 0.11 * grit)
    save("Plaster", [245, 237, 220], 0.012 * cloud + 0.011 * flecks + 0.012 * grit)
    save("Grass", [88, 116, 53], 0.075 * cloud + 0.11 * flecks + 0.22 * grit)
    save("Hedge", [56, 80, 28], 0.16 * cloud + 0.31 * flecks + 0.19 * grit)
    save("Road", [87, 83, 81], 0.025 * cloud + 0.045 * flecks + 0.12 * grit)
    row = (y * 12).astype(int)
    col = (x * 6 + 0.5 * (row % 2)) % 6
    mortar = (col % 1 < 0.035) | (y * 12 % 1 < 0.07)
    save(
        "Path",
        [151, 129, 111],
        rng.normal(0, 0.1, (12, 6))[row, col.astype(int)] - 0.38 * mortar + 0.08 * grit + 0.08 * flecks,
    )


def project(mesh, scale):
    # Split the corners where adjoining faces need different projections.
    mesh.unmerge_vertices()
    points = mesh.vertices.reshape(-1, 3, 3)
    axes = np.argmax(abs(mesh.face_normals), axis=1)
    uv = np.empty((len(points), 3, 2))
    for axis, plane in enumerate([(1, 2), (0, 2), (0, 1)]):
        uv[axes == axis] = points[axes == axis][:, :, plane]
    return uv.reshape(-1, 2) / scale
