"""Tileable material maps shared by Cycles and WebGL. Grass, Path, Gravel and Ground come from Poly Haven."""

from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter

ROUGHNESS = {
    "Gold": 0.24,
    "Copper": 0.55,
    "Iron": 0.45,
    "Marble": 0.27,
    "Wood": 0.36,
    "Tile": 0.4,
    "Stone": 0.87,
    "Glass": 0.19,
    "Plaster": 0.86,
    "Blue": 0.62,
}
RELIEF = {
    "Wood": 0.0015,
    "Marble": 0.0005,
    "Tile": 0.001,
    "Copper": 0.001,
    "Bark": 0.012,
    "Plaster": 0.0015,
    "Path": 0.006,
    "Gravel": 0.02,
    "Sandstone": 0.002,
    "Trim": 0.002,
    "Stone": 0.018,
}

SCALES = {
    "Blue": 20,
    "Hedge": 16,
    "Wood": 13,
    "Bark": 8,
    "Copper": 28,
    "Marble": 10,
    "Path": 20,
    "Gravel": 14,
    "Tile": 12,
    "Sandstone": 9,
    "Trim": 9,
    "Plaster": 16,
    "Grass": 22,
}


def spray(name, count, length, color, seed):
    """Leaves on a transparent square, drawn at four times the final size."""
    rng = np.random.default_rng(seed)
    image = Image.new("RGBA", (2048, 2048), (*(int(0.7 * c) for c in color), 0))
    draw = ImageDraw.Draw(image)
    shape = np.linspace(0, np.pi, 14)
    edge = np.r_[np.sin(shape) ** 0.8, -(np.sin(shape[::-1]) ** 0.8)] * 0.34
    spine = np.r_[0.5 - np.cos(shape) / 2, 0.5 - np.cos(shape[::-1]) / 2]
    for i in range(count):
        angle = rng.uniform(0, 2 * np.pi)
        size = length * rng.uniform(0.7, 1.25)
        radius = 860 * np.sqrt(rng.uniform(0, 1))
        base = 1024 + radius * np.array([np.cos(angle), np.sin(angle)])
        turn = angle + rng.normal(0, 0.9)
        u, v = np.array([np.cos(turn), np.sin(turn)]), np.array([-np.sin(turn), np.cos(turn)])
        base = np.clip(base - u * size / 2, 60, 1988)
        light = (0.55 + 0.75 * i / count) * rng.uniform(0.85, 1.15)
        for half, shade in [(slice(0, 14), 1.0), (slice(14, 28), 0.86)]:
            outline = base + size * (spine[half, None] * u + edge[half, None] * v)
            fill = tuple(int(min(255, c * light * shade)) for c in color)
            draw.polygon([tuple(p) for p in outline], fill=(*fill, 255))
    image.resize((512, 512), Image.Resampling.LANCZOS).save(f"textures/{name}.png")


def bake():
    spray("Foliage", 105, 235, (104, 130, 52), 1)
    spray("Clipped", 260, 200, (92, 124, 44), 2)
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
    streaks = noise((29, 3))
    panel = rng.normal(0, 0.07, (4, 5))[(y * 4).astype(int), (x * 5 + 0.5 * ((y * 4).astype(int) % 2)).astype(int) % 5]
    joint = np.exp(-((y * 4 % 1 - 0.5) ** 2) * 9000)
    save("Copper", [122, 142, 131], 0.07 * cloud + 0.05 * streaks + panel - 0.3 * joint + 0.03 * flecks + 0.03 * grit)
    veins = np.exp(-abs(np.sin(2 * np.pi * (x * 2 + y * 2 + 0.18 * cloud + 0.025 * flecks))) * 9)
    save("Marble", [86, 76, 58], 0.24 * cloud + 0.48 * veins + 0.1 * flecks + 0.06 * grit)
    tiles = np.array([[0.03, -0.05, 0.08], [-0.07, 0.06, -0.02], [0.01, -0.09, 0.05]])
    save(
        "Tile",
        [86, 74, 61],
        tiles[(y * 3).astype(int), (x * 3).astype(int)] + 0.07 * cloud + 0.055 * flecks + 0.05 * grit + 0.12 * veins,
    )
    save("Blue", [147, 163, 180], 0.02 * grain + 0.016 * cloud + 0.01 * grit)
    save("Sandstone", [170, 118, 97], 0.045 * cloud + 0.055 * flecks + 0.09 * grit)
    save("Trim", [175, 151, 117], 0.08 * cloud + 0.09 * flecks + 0.11 * grit)
    save("Plaster", [245, 237, 220], 0.012 * cloud + 0.011 * flecks + 0.012 * grit)
    save("Hedge", [56, 80, 28], 0.16 * cloud + 0.31 * flecks + 0.19 * grit)
    heights = {
        "Wood": grain * 0.095 + grit * 0.035,
        "Tile": grit * 0.045 + flecks * 0.075,
        "Marble": flecks * 0.07 + veins * 0.1,
        "Plaster": grit * 0.09 + flecks * 0.055,
        "Copper": streaks * 0.08 + grit * 0.04,
        "Bark": -0.36 * np.exp(-furrows * 6) + 0.07 * flecks,
        "Sandstone": 0.1 * grit + 0.08 * flecks,
        "Trim": grit * 0.11 + 0.08 * flecks,
    }
    stone = np.array(Image.open("textures/35.jpg").convert("L"), dtype=float) / 255
    heights["Stone"] = np.clip(gaussian_filter(stone, 1.8) - gaussian_filter(stone, 22), -0.26, 0.18) * 1.6
    for name, height in heights.items():
        field = np.clip(0.5 + height, 0, 1)
        wear = np.clip(
            ROUGHNESS.get(name, 0.78) + 0.13 * (0.5 - field) + 0.07 * noise(9) if name != "Stone" else 0.85 - 0.17 * height,
            0,
            1,
        )
        rgb = np.stack([field, wear, field], axis=2)
        Image.fromarray((rgb * 255).astype("uint8")).save(f"textures/{name}-surface.jpg", quality=83)


def project(mesh, scale):
    # Split the corners where adjoining faces need different projections.
    mesh.unmerge_vertices()
    points = mesh.vertices.reshape(-1, 3, 3)
    axes = np.argmax(abs(mesh.face_normals), axis=1)
    uv = np.empty((len(points), 3, 2))
    for axis, plane in enumerate([(1, 2), (0, 2), (0, 1)]):
        uv[axes == axis] = points[axes == axis][:, :, plane]
    return uv.reshape(-1, 2) / scale
