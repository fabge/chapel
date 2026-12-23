"""Extract the Gerchsheim surroundings from LGL open geodata in ETRS89 / UTM 32N.

Usage: python import_landscape.py <directory with the dgm1, dom1 and LoD2 tiles>
"""

import io
import json
import re
import sys
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import rasterio
import shapely
from PIL import Image, ImageDraw
from rasterio.warp import transform
from scipy.cluster.vq import kmeans2
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates, maximum_filter
from scipy.spatial import Delaunay

WMS = "https://owsproxy.lgl-bw.de/owsproxy/ows/WMS_LGL-BW_ATKIS_DOP_20_C"
DEM = "https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N49_00_E009_00_DEM/Copernicus_DSM_COG_10_N49_00_E009_00_DEM.tif"
SOURCE = Path(sys.argv[1])
NEAR, FAR, HILLS = 180, 1200, 10000
ORIGIN = np.array([556717.25, 5505810.08, 362.25])
CORNER = np.array([555000, 5504000])
# The entrance normal follows the southwest face of the surveyed octagon.
axis = np.array([-3.58, -1.12])
axis /= np.linalg.norm(axis)
ROTATION = np.array([axis, [-axis[1], axis[0]]])
rng = np.random.default_rng(4)


def local(offset):
    return offset @ ROTATION.T


def raster(product):
    """Mosaic of the four 2 km tiles, indexed by metres north and east of CORNER."""
    mosaic = np.full((4000, 4000), np.nan, dtype="f4")
    for archive in SOURCE.glob(product + "_*.zip"):
        with ZipFile(archive) as z:
            for name in z.namelist():
                if name.endswith(".xyz"):
                    e, n, height = np.fromstring(z.read(name).decode(), sep=" ").reshape(-1, 3).T
                    mosaic[(n - CORNER[1]).astype(int), (e - CORNER[0]).astype(int)] = height
                elif name.endswith(".tif"):
                    east, north = (int(v) * 1000 for v in Path(name).stem.split("_")[2:4])
                    row, column = north - CORNER[1], east - CORNER[0]
                    tile = np.array(Image.open(io.BytesIO(z.read(name))))[::-1]
                    mosaic[row : row + 1000, column : column + 1000] = np.where(tile > 0, tile, np.nan)
    # The survey ends at the state border. Continue its last heights beyond it.
    missing = np.isnan(mosaic)
    return mosaic[tuple(distance_transform_edt(missing, return_distances=False, return_indices=True))]


def aerial(radius, pixels):
    west, south = ORIGIN[:2] - radius
    query = {
        "SERVICE": "WMS",
        "VERSION": "1.1.1",
        "REQUEST": "GetMap",
        "LAYERS": "IMAGES_DOP_20_RGB",
        "STYLES": "",
        "SRS": "EPSG:25832",
        "BBOX": f"{west},{south},{west + 2 * radius},{south + 2 * radius}",
        "WIDTH": pixels,
        "HEIGHT": pixels,
        "FORMAT": "image/png",
    }
    with urllib.request.urlopen(f"{WMS}?{urllib.parse.urlencode(query)}", timeout=120) as response:
        image = np.array(Image.open(io.BytesIO(response.read())).convert("RGB"), dtype="f4")
    # Remove the blue atmospheric haze, then restore the yellow it takes from the vegetation.
    image = np.clip((image - [20, 28, 46]) * 1.32, 0, 255)
    green = np.clip((image[..., 1] - image[..., 0]) / 25, 0, 1)[..., None]
    return np.clip(image * (1 + green * [0.32, 0.08, -0.3]), 0, 255)


def sample(grid, offset):
    e, n = (np.asarray(offset) + ORIGIN[:2] - CORNER).T
    return map_coordinates(grid, [n - 0.5, e - 0.5], order=1)


def height(offset):
    z = sample(ground, offset) - ORIGIN[2]
    # Keep a level foundation and blend it into the surveyed hillside.
    x, y = local(offset).T
    z = z * np.clip((np.maximum(abs(x), abs(y)) - 17) / 12, 0, 1) - 0.03
    # Sink the terrain below the modelled garden.
    return np.where((x > -7) & (x < 10.5) & (abs(y) < 8.3), z - 0.5, z)


def grid(r, step):
    v = np.arange(-r, r + 0.01, step)
    return np.array(np.meshgrid(v, v)).reshape(2, -1).T


def pixels(offset, radius, size):
    return (np.asarray(offset) * [1, -1] + radius) * size / (2 * radius)


ground = raster("dgm1")
surface = raster("dom1")
near = aerial(NEAR, 1800)
far = aerial(FAR, 4096)
data = {}

# Terrain
inner = np.max(abs(grid(NEAR, 6)), axis=1) > 36
offset = np.vstack([grid(FAR, 30)[np.max(abs(grid(FAR, 30)), axis=1) > NEAR], grid(NEAR, 6)[inner], grid(36, 2)])
faces = Delaunay(offset).simplices
is_near = np.max(abs(offset[faces].mean(axis=1)), axis=1) < NEAR
for name, part, radius in [("near", faces[is_near], NEAR), ("far", faces[~is_near], FAR)]:
    used, index = np.unique(part, return_inverse=True)
    data[name + "_terrain"] = np.column_stack([local(offset[used]), height(offset[used])])
    data[name + "_faces"] = index.reshape(-1, 3)
    data[name + "_uv"] = offset[used] / (2 * radius) + 0.5

# Hills beyond the survey, lowered by the curvature of the earth.
with rasterio.open(DEM) as dem:
    window = rasterio.windows.from_bounds(9.6, 49.6, 9.97, 49.81, dem.transform)
    elevation = dem.read(1, window=window)
    to_pixels = ~dem.window_transform(window)


def distant_height(offset):
    longitude, latitude = transform(25832, 4326, *(offset + ORIGIN[:2]).T)
    column, row = to_pixels * (np.array(longitude), np.array(latitude))
    heights = map_coordinates(elevation, [row - 0.5, column - 0.5], order=1)
    return heights - ORIGIN[2] - 0.87 * np.sum(offset**2, axis=1) / (2 * 6371000)


edge = grid(FAR, 30)
edge = edge[np.max(abs(edge), axis=1) > FAR - 1]
angles = np.linspace(0, 2 * np.pi, 72, endpoint=False)
rings = np.geomspace(1850, HILLS, 11)
hills = np.array([[r * np.cos(a), r * np.sin(a)] for r in rings for a in angles])
offset = np.vstack([edge, hills])
faces = Delaunay(offset).simplices
data["hills_faces"] = faces[np.max(abs(offset[faces].mean(axis=1)), axis=1) > FAR]
data["hills_terrain"] = np.column_stack([local(offset), np.r_[height(edge), distant_height(hills)]])

query = """[out:json];
node["generator:source"="wind"](around:9000,49.7021,9.7866);out;
node["historic"="wayside_shrine"]["name"](around:260,49.7021,9.7866);out;
"""
request = urllib.request.Request("https://overpass-api.de/api/interpreter", urllib.parse.urlencode({"data": query}).encode(), {"User-Agent": "chapel-landscape"})
with urllib.request.urlopen(request, timeout=90) as response:
    elements = json.load(response)["elements"]


def position(points):
    return np.column_stack(transform(4326, 25832, [p["lon"] for p in points], [p["lat"] for p in points])) - ORIGIN[:2]


# Wind turbines: x, y, base, hub height, rotor diameter
nodes = [e for e in elements if "generator:source" in e["tags"]]
offset = position(nodes)
turbines = []
for node, place in zip(nodes, offset, strict=True):
    tags = node["tags"]
    size = {k: float(re.match(r"[\d.]+", v)[0]) for k, v in tags.items() if k in ("height", "height:hub", "rotor:diameter")}
    model = re.search(r"\d+", tags.get("manufacturer:type", "") + tags.get("model", ""))
    rotor = size.get("rotor:diameter") or (float(model[0]) if model else 90)
    turbines.append([*place, size.get("height:hub") or size.get("height") or 1.15 * rotor, rotor])
turbines = np.array(turbines)
turbines = turbines[np.argsort(np.hypot(turbines[:, 0], turbines[:, 1]))]
# The two behind the village are untagged. Their hubs are measured in the surface model.
turbines[:2, 2:] = [[78, 90], [90, 90]]
data["turbines"] = np.column_stack([local(turbines[:, :2]), distant_height(turbines[:, :2]), turbines[:, 2:]])

# Buildings
buildings = []
for archive in SOURCE.glob("LoD2_*.zip"):
    with ZipFile(archive) as z:
        for name in z.namelist():
            if not name.endswith(".gml"):
                continue
            for building in ET.parse(z.open(name)).iterfind(".//{*}Building"):
                rings = {kind: [np.array(r.text.split(), float).reshape(-1, 3)[:-1] - ORIGIN for r in building.iterfind(f".//{{*}}{kind}Surface//{{*}}posList")] for kind in ("Roof", "Wall")}
                if rings["Roof"] and 12 < np.linalg.norm(rings["Roof"][0][0, :2]) < FAR:
                    buildings.append(rings)


def triangles(polygon):
    return [np.array(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(polygon).geoms]


def overhanging_roof(rings):
    """Extend the eaves without growing across ridges into neighbouring roof planes."""
    plans = [shapely.Polygon(r[:, :2]).buffer(0) for r in rings]
    for i, (ring, plan) in enumerate(zip(rings, plans, strict=True)):
        if plan.area < 0.5:
            continue
        plane = np.linalg.lstsq(np.c_[ring[:, :2], np.ones(len(ring))], ring[:, 2], rcond=None)[0]
        eaves = plan.buffer(0.5, join_style="mitre").difference(shapely.union_all(plans[:i] + plans[i + 1 :]))
        for polygon in shapely.get_parts(eaves):
            if polygon.geom_type == "Polygon" and polygon.area > 0.1:
                for t in triangles(polygon):
                    yield np.c_[t, np.c_[t, np.ones(3)] @ plane + 0.04]


def wall_faces(ring, windows, base):
    along = np.diff(ring[:, :2], axis=0, append=ring[:1, :2])
    along = along[np.argmax(np.linalg.norm(along, axis=1))]
    along /= np.linalg.norm(along)
    start = ring[0, :2]
    flat = shapely.Polygon(np.c_[(ring[:, :2] - start) @ along, ring[:, 2]]).buffer(0)
    if flat.area < 0.5:
        return [], [], []

    def lift(t, out=0.0):
        return np.c_[start + t[:, :1] * along + out * outward, t[:, 1]]

    # Exterior rings run counterclockwise seen from outside.
    normal = np.cross(ring, np.roll(ring, -1, axis=0)).sum(axis=0)
    outward = normal[:2] / np.linalg.norm(normal[:2])
    frames, panes = [], []
    left, _, right, top = flat.bounds
    if windows and right - left > 3:
        room = flat.buffer(-0.3)
        columns = max(1, int((right - left - 1) / 2.7))
        for level in np.arange(base + 1, top, 2.75):
            for x in left + (np.arange(columns) + 0.5) * (right - left) / columns:
                pane = shapely.box(x - 0.52, level, x + 0.52, level + 1.2)
                if rng.random() < 0.82 and room.contains(pane):
                    if np.hypot(*start) < 220:
                        frames.extend(lift(t, 0.03) for t in triangles(pane.buffer(0.11, join_style="mitre")))
                    panes.extend(lift(t, 0.06) for t in triangles(pane))
    return [lift(t) for t in triangles(flat)], frames, panes


footprints = Image.new("L", (2 * FAR, 2 * FAR))
draw = ImageDraw.Draw(footprints)
roof_colors, roof_parts, wall_parts, frames, panes = [], [], [], [], []
for rings in buildings:
    plan = shapely.union_all([shapely.Polygon(r[:, :2]).buffer(0.01) for r in rings["Roof"]])
    for p in shapely.get_parts(plan.buffer(1.5)):
        draw.polygon([tuple(q) for q in pixels(np.array(p.exterior.coords), FAR, 2 * FAR)], fill=1)
    core = plan.buffer(-1) if plan.buffer(-1).area > 0 else plan
    x, y = pixels(rng.uniform(*np.reshape(core.bounds, (2, 2)), (300, 2)), FAR, 4096).astype(int).T.clip(0, 4095)
    roof_colors.append(np.median(far[y, x], axis=0))
    roof_parts.append(np.array(list(overhanging_roof(rings["Roof"]))).reshape(-1, 3, 3))
    distance = np.hypot(*np.array(plan.centroid.coords[0]))
    base = min(r[:, 2].min() for r in rings["Wall"]) if rings["Wall"] else 0
    walls = [wall_faces(r, plan.area > 45 and distance < 420, base) for r in rings["Wall"]]
    wall_parts.append(np.array([t for w in walls for t in w[0]]).reshape(-1, 3, 3))
    frames.extend(t for w in walls for t in w[1])
    panes.extend(t for w in walls for t in w[2])
roof_colors = np.array(roof_colors)
# Restore the terracotta washed out by the haze and keep slate and sheet metal neutral.
mean = roof_colors.mean(axis=1, keepdims=True)
warmth = np.clip((roof_colors[:, :1] - roof_colors[:, 2:] - 28) / 30, 0, 1)
roof_colors = np.clip(mean + (roof_colors - mean) * 1.9 * warmth, 0, 215) * (1 - warmth * [0, 0.12, 0.2])
clubhouse = np.argmin([np.linalg.norm(r["Roof"][0][:, :2].mean(axis=0) - [85, -30]) for r in buildings])
palette, roof_kind = kmeans2(roof_colors, 8, seed=3, minit="++")
wall_kind = rng.choice(5, len(buildings), p=[0.4, 0.2, 0.15, 0.15, 0.1])
wall_kind[clubhouse] = 5
roof_kind[clubhouse] = np.argmin(np.linalg.norm(palette - 170, axis=1))
data["roof_colors"] = palette


def to_local(t):
    t = np.asarray(t, dtype=float).reshape(-1, 3).copy()
    t[:, :2] = local(t[:, :2])
    return t


for k in range(8):
    data[f"roof_{k}"] = to_local(np.concatenate([p for p, i in zip(roof_parts, roof_kind, strict=True) if i == k]))
for k in range(6):
    data[f"wall_{k}"] = to_local(np.concatenate([p for p, i in zip(wall_parts, wall_kind, strict=True) if i == k]))
data["frames"], data["panes"] = to_local(frames), to_local(panes)

# Centerline of the lane in aerial pixels, from the village past the chapel.
lane = [(357, -35), (385, 10), (402, 45), (442, 110), (480, 150), (505, 185), (530, 220), (546, 252), (558, 290), (578, 330), (600, 372), (622, 410)]
lane += [(655, 445), (690, 520), (716, 585), (746, 645), (782, 718), (801, 800), (818, 898), (832, 945), (864, 1050), (885, 1130), (902, 1190), (925, 1290), (965, 1480), (1000, 1620), (1033, 1800)]
centerline = shapely.LineString(np.array(lane) * [0.2, -0.2] + [-NEAR, NEAR])


def beside_lane(along, distance):
    """Points at a signed distance from the lane. Positive is east, on the left when walking to the village."""
    points, ahead = (shapely.get_coordinates(shapely.line_interpolate_point(centerline, along + d)) for d in (-0.5, 0.5))
    direction = (ahead - points) / np.linalg.norm(ahead - points, axis=1)[:, None]
    return (points + ahead) / 2 + direction[:, ::-1] * [-1, 1] * np.reshape(distance, (-1, 1)), direction


# Trees are local maxima of the surface model above the ground.
rows = slice(int(ORIGIN[1] - CORNER[1]) - FAR, int(ORIGIN[1] - CORNER[1]) + FAR)
columns = slice(int(ORIGIN[0] - CORNER[0]) - FAR, int(ORIGIN[0] - CORNER[0]) + FAR)
canopy = (surface - ground)[rows, columns]
canopy[np.array(footprints)[::-1] > 0] = 0
canopy[maximum_filter(canopy, 99) > 45] = 0  # Wind turbines
canopy = np.clip(canopy, 0, 32)
smooth = gaussian_filter(canopy, 1.1)
for name, spacing, lowest in [("near", 5, 2), ("far", 15, 4)]:
    n, e = np.nonzero((smooth == maximum_filter(smooth, spacing)) & (smooth > lowest))
    centers = np.c_[e, n] - FAR + 0.5
    is_near = np.max(abs(centers), axis=1) < NEAR
    x, y = local(centers).T
    garden = (x > -11) & (x < 14) & (abs(y) < 12)
    keep = (is_near if name == "near" else ~is_near) & ~garden
    tops = maximum_filter(canopy, 3)[n, e]
    # Crowns lean over the lane, but their trunks stand beside it.
    along = shapely.line_locate_point(centerline, shapely.points(centers))
    middle, direction = beside_lane(along, 0 * along)
    side = direction[:, 0] * (centers - middle)[:, 1] - direction[:, 1] * (centers - middle)[:, 0]
    blocking = shapely.distance(centerline, shapely.points(centers)) < 3.4
    centers[blocking] = beside_lane(along, np.where(side > 0, 3.4, -3.4))[0][blocking]
    data[name + "_trees"] = np.column_stack([local(centers), height(centers), tops])[keep]
    if name == "near":
        trunks = centers[keep]

# Stations of the Cross in order: x, y, height and the direction towards the lane.
# OpenStreetMap gives their place along the lane. The backgrounds of photos 41-68 show their sides.
numerals = [e for e in elements if "historic" in e["tags"]]
numerals.sort(key=lambda e: sum(unicodedata.numeric(c) for c in e["tags"]["name"]))
along = shapely.line_locate_point(centerline, shapely.points(position(numerals)))
sides = np.array([1 if side == "E" else -1 for side in "WWWEWEWEWEWEWE"])
shifts = sorted(np.arange(-5, 5.1, 0.25), key=abs)
for k, side in enumerate(sides):
    options, _ = beside_lane(along[k] + shifts, np.full(len(shifts), 2.7 * side))
    clear = np.min(np.linalg.norm(options[:, None] - trunks, axis=2), axis=1) > 1.8
    along[k] += shifts[np.argmax(clear)]
offset, direction = beside_lane(along, 2.7 * sides)
towards = local(direction[:, ::-1] * [1, -1] * sides[:, None])
data["stations"] = np.column_stack([local(offset), height(offset), np.arctan2(towards[:, 1], towards[:, 0])])

# Paint the ground beneath the modelled trees and their shadows with its surroundings.
e, n = np.meshgrid(np.arange(1800) / 5 - NEAR, NEAR - np.arange(1800) / 5)
covered = map_coordinates(maximum_filter(canopy, 5), [n + FAR - 0.5, e + FAR - 0.5], order=1) > 1
luminance = near.mean(axis=2)
covered |= gaussian_filter(luminance, 2) < 19
covered[885:930, 640:775] = True  # White tarpaulins in the orchard
clear = (~covered).astype("f4")
fill = sum(gaussian_filter(near * clear[..., None], (s, s, 0)) * w for s, w in [(12, 1), (60, 0.01)])
fill /= sum(gaussian_filter(clear, s) * w for s, w in [(12, 1), (60, 0.01)])[..., None] + 1e-6
blend = gaussian_filter(covered.astype("f4"), 2)[..., None]
near = near * (1 - blend) + fill * blend

mask = Image.new("L", (3600, 3600))
ImageDraw.Draw(mask).line([(2 * x, 2 * y) for x, y in lane], fill=255, width=29, joint="curve")
lane = np.array(mask.resize((1800, 1800), Image.Resampling.BOX), dtype="f4")[..., None] / 255
near = near * (1 - lane) + np.array([120, 115, 104]) * lane
bare = np.clip((near[..., 0] - near[..., 1] - 6) / 14, 0, 1)[..., None]
paved = np.clip((near.mean(axis=2) - 105) / 25, 0, 1) * (np.ptp(near, axis=2) < 32)
paved = np.maximum(gaussian_filter(paved, 1), lane[..., 0])[..., None]
kinds = np.concatenate([paved, bare * (1 - paved), np.zeros_like(paved)], axis=2)

Image.fromarray(near.clip(0, 255).astype("uint8")).save("textures/Land.jpg", quality=90)
Image.fromarray((kinds * 255).astype("uint8")).resize((900, 900), Image.Resampling.BOX).save("textures/Kinds.jpg", quality=90)
Image.fromarray(far.astype("uint8")).resize((1536, 1536), Image.Resampling.LANCZOS).save("textures/Horizon.jpg", quality=80)
np.savez_compressed("landscape.npz", **{k: v if v.dtype.kind == "i" else np.round(v, 2 if "uv" not in k else 5).astype("f4") for k, v in data.items()})
print({k: np.shape(v) for k, v in data.items()})
print(palette.round())
