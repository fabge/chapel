"""Fit perspective cameras to hand-picked landmarks in 420 px reference previews."""

import json
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation

root = Path(os.environ.get("CHAPEL_PHOTOS", Path.home() / "Downloads/Stationsweg, Kapelle Gerchsheim"))
views = {}


def fit(number, label, initial, marks):
    photo = ImageOps.exif_transpose(Image.open(next(root.glob(f"*({number}).JPG"))))
    photo.thumbnail((840, 840))
    photo.save(f"review/{label}-photo.jpg", quality=95)
    size = np.array(photo.size) / 2
    xyz = np.array([p[:3] for p in marks])
    pixels = np.array([p[3:] for p in marks])

    def rotation(a):
        return Rotation.from_euler("ZXY", [np.pi / 2 - a[3], np.pi / 2 + a[4], a[5]])

    def project(a):
        local = rotation(a).inv().apply(xyz - a[:3])
        return size / 2 + local[:, :2] * [-a[6], a[6]] / local[:, 2:]

    def residual(a):
        return np.r_[(project(a) - pixels).ravel(), (a[2] - initial[2]) * 20, (a[5] - initial[5]) * 90]

    a = least_squares(residual, initial, loss="soft_l1", f_scale=3).x
    errors = np.linalg.norm(project(a) - pixels, axis=1)
    print(label, a.round(3), errors.round(1))
    views[label] = {
        "size": photo.size,
        "position": a[:3].tolist(),
        "rotation": rotation(a).as_quat().tolist(),
        "focal": a[6] * 2,
        "marks": (pixels * 2).tolist(),
        "projected": (project(a) * 2).tolist(),
        "rms": float(np.mean(errors**2) ** 0.5 * 2),
    }


fit(
    26,
    "Court",
    [20, -1.7, 1.6, 0.09, 0.19, 0, 320],
    [
        (4.6, -0.85, 2.6, 218, 194),
        (4.6, 0.85, 2.6, 249, 194),
        (4.6, 0.85, 0.2, 249, 241),
        (4.6, 0, 4.2, 234, 163),
        (5.1, 0, 6.2, 235, 117),
        (0, 0, 11.8, 242, 52),
        (0, 0, 14, 242, 25),
        (10.8, 0, 3.5, 205, 142),
        (10.8, 0, 0.1, 202, 263),
        (10.8, -0.8, 2.85, 182, 161),
        (10.8, 0.8, 2.85, 228, 161),
        (3.18, 3.18, 3, 296, 197),
    ],
)
fit(
    32,
    "Gate",
    [17, -2, 1.55, 0.18, 0.06, 0, 290],
    [
        (4.6, -0.85, 2.6, 140, 138),
        (4.6, 0.85, 2.6, 179, 139),
        (4.6, 0.85, 0.2, 179, 195),
        (4.6, -0.85, 0.2, 139, 194),
        (4.6, 0, 4.2, 161, 102),
        (3.18, 3.18, 3, 226, 127),
        (3.18, -3.18, 3, 84, 124),
        (10.8, 0, 3.5, 194, 61),
        (10.8, 0, 0.1, 194, 238),
        (10.8, -0.8, 2.85, 161, 91),
        (10.8, 0.8, 2.85, 226, 93),
    ],
)
fit(
    16,
    "Altar",
    [2, 0, 1.8, 0, 0.12, 0, 290],
    [
        (-3.87, -1.55, 5.4, 51, 80),
        (-3.87, 1.55, 5.4, 199, 80),
        (-3.87, -1.55, 1.2, 48, 267),
        (-3.87, 1.55, 1.2, 207, 265),
        (-2.9, -1.55, 1.2, 42, 270),
        (-2.9, 1.55, 1.2, 212, 267),
        (-2.8, -0.9, 1.25, 76, 275),
        (-2.8, 0.9, 1.25, 175, 275),
        (-2.6, -0.8, 0.9, 84, 306),
        (-2.6, 0.8, 0.9, 169, 306),
        (0, 0, 3.9, 127, 23),
    ],
)
fit(
    19,
    "Ceiling",
    [0, 0, 1.8, 0, 1.56, -0.18, 185],
    [
        (1.3 * np.cos(t), 1.3 * np.sin(t), 3.758, x, y)
        for t, (x, y) in zip(
            5 * np.pi / 8 - np.arange(8) * np.pi / 4,
            [(252, 242), (303, 169), (288, 82), (213, 30), (123, 45), (71, 119), (91, 211), (166, 258)],
            strict=True,
        )
    ]
    + [(0, 0, 3.9, 185, 146)],
)
Path("review/cameras.json").write_text(json.dumps(views))
