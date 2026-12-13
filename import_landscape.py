"""Extract the Gerchsheim site from LGL tile 32_556_5505 in ETRS89 / UTM 32N."""

import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates
from scipy.spatial import Delaunay


def tile(product, extension):
    with ZipFile(Path(sys.argv[1]) / (product + ".zip")) as archive:
        (member,) = [name for name in archive.namelist() if "32_556_5505_" in name and name.endswith(extension)]
        return archive.open(member)


origin = np.array([556717.25, 5505810.08, 362.25])
# The entrance normal follows the southwest face of the surveyed octagon.
axis = np.array([-3.58, -1.12])
axis /= np.linalg.norm(axis)
rotation = np.array([axis, [-axis[1], axis[0]]])
elev = np.loadtxt(tile("dgm1", ".xyz"), usecols=2).reshape(1000, 1000)
photo = Image.open(tile("dop20rgb", ".tif"))
photo.crop((2686, 50, 4486, 1850)).save("textures/Land.jpg", quality=89)


def local(xy):
    return xy @ rotation.T


def height(xy):
    e, n = xy.T
    z = map_coordinates(elev, [5505999.5 - n, e - 556000.5], order=1) - origin[2]
    # Keep a level foundation and blend it into the surveyed hillside.
    weight = np.clip((np.max(abs(local(xy - origin[:2])), axis=1) - 17) / 12, 0, 1)
    return z * weight - 0.14


def grid(r, step):
    v = np.arange(-r, r + 0.01, step)
    return np.array(np.meshgrid(v, v)).reshape(2, -1).T


coarse = grid(180, 6)
offset = np.vstack([coarse[np.max(abs(coarse), axis=1) > 36], grid(36, 2)])
xy = origin[:2] + offset
terrain = np.column_stack([local(offset), height(xy)])
data = {"terrain": terrain, "faces": Delaunay(offset).simplices, "uv": (xy - [556537.2, 5505629.99]) / 360}
walls = []
roofs = []
for b in ET.parse(tile("LoD2", ".gml")).findall(".//{*}Building"):
    for kind, parts in [("RoofSurface", roofs), ("WallSurface", walls)]:
        for ring in b.findall(".//{*}" + kind + "//{*}posList"):
            points = np.fromstring(ring.text, sep=" ").reshape(-1, 3)[:-1] - origin
            radius = np.max(abs(points[:, :2]))
            if not 12 < radius < 180:
                continue
            points[:, :2] = local(points[:, :2])
            for i in range(1, len(points) - 1):
                parts.append(points[[0, i, i + 1]])
data.update(walls=walls, roofs=roofs)
# Crown centers picked in the 560 px, 320 m orthophoto overview.
crowns = [
    (207, 163, 4),
    (218, 180, 4),
    (226, 201, 4),
    (232, 225, 4),
    (243, 256, 7),
    (254, 266, 5),
    (256, 304, 6),
    (267, 322, 7),
    (277, 357, 3),
    (286, 393, 5),
    (301, 440, 3),
    (314, 491, 5),
    (321, 530, 4),
]
crowns.extend((x, 290 + 8 * np.sin(x), 2.6) for x in range(58, 238, 11))
crowns.extend((x, 310 + 3 * np.cos(x), 2.2) for x in range(70, 240, 14))
centers = np.array(crowns)
delta = (centers[:, :2] - 280) * [320 / 560, -320 / 560]
data["grove"] = np.column_stack([local(delta), height(origin[:2] + delta), centers[:, 2]])
np.savez_compressed("landscape.npz", **{k: np.round(v, 4) for k, v in data.items()})
print({k: np.shape(v) for k, v in data.items()})
