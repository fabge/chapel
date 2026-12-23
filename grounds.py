"""Forecourt, wayside cross and summer chestnuts in decimetres."""

import numpy as np
import shapely
import trimesh
from PIL import Image
from scipy.interpolate import LinearNDInterpolator

from build_chapel import box, octagon, rod, solid
from surfaces import project

TREES = [(106, -39), (106, 39)]
HEDGES = [(-94, 0, 12, 222)]
for side in [-1, 1]:
    HEDGES.extend([(124, side * 67, 16, 85), (14, side * 105, 204, 12)])

# White container beside the clubhouse: x, y, angle, length, width, height.
CONTAINER = (-959, 485, 2.82, 110, 26, 26)


def ground(x, y):
    """Height of the surveyed terrain in metres."""
    with np.load("landscape.npz") as site:
        points = site["near_terrain"]
    distance = np.hypot(*(points[:, :2] - [x, y]).T)
    nearest = np.argsort(distance)[:3]
    return np.average(points[nearest, 2], weights=1 / (distance[nearest] + 0.01))


def relief():
    # Coordinates on photograph 37 at 490 px high.
    outline = np.array(
        [
            (118, 146),
            (124, 148),
            (139, 164),
            (150, 170),
            (153, 168),
            (160, 169),
            (164, 174),
            (162, 178),
            (170, 174),
            (190, 146),
            (196, 145),
            (193, 154),
            (173, 182),
            (166, 189),
            (166, 204),
            (174, 219),
            (167, 226),
            (165, 245),
            (161, 252),
            (161, 277),
            (154, 279),
            (151, 253),
            (148, 241),
            (147, 229),
            (140, 232),
            (142, 219),
            (149, 205),
            (147, 188),
            (140, 178),
            (121, 155),
        ],
    )
    polygon = shapely.Polygon(outline)
    triangles = shapely.constrained_delaunay_triangles(polygon)
    base = np.array([list(t.exterior.coords)[:3] for t in triangles.geoms]).reshape(-1, 2)
    # Round the photographic relief by lifting interior samples away from its outline.
    for _ in range(3):
        a, b, c = base.reshape(-1, 3, 2).transpose(1, 0, 2)
        ab, bc, ca = (a + b) / 2, (b + c) / 2, (c + a) / 2
        base = np.stack([a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca], axis=1).reshape(-1, 2)
    depth = shapely.distance(polygon.boundary, shapely.points(base))
    uv = np.c_[(base[:, 0] - 112) / 90, 1 - (base[:, 1] - 140) / 145]
    verts = np.c_[109.41 + 0.48 * np.sqrt(depth), (base[:, 0] - 158) * 0.143, (344 - base[:, 1]) * 0.143]
    mesh = trimesh.Trimesh(verts, np.arange(len(base)).reshape(-1, 3), process=False)
    mesh.fix_normals()
    if mesh.face_normals[0, 0] < 0:
        mesh.invert()
    return mesh, uv


def turbine(x, y, base, hub, rotor):
    """A turbine facing the prevailing west wind, which blows along +y in the scene."""
    parts = [
        trimesh.creation.revolve([(0, -60), (0.028 * hub, -60), (0.014 * hub, hub), (0, hub)], sections=10),
        box(0, 0, hub + 6, 38, 110, 38),
    ]
    for k in range(3):
        outline = [(-9, 0), (-20, 0.2 * rotor / 2), (-4, rotor / 2), (4, rotor / 2), (12, 0.2 * rotor / 2), (9, 0)]
        blade = trimesh.creation.extrude_polygon(shapely.Polygon(outline), 5)
        blade.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [1, 0, 0]))
        blade.apply_transform(trimesh.transformations.rotation_matrix(0.4 + x + k * 2 * np.pi / 3, [0, 1, 0]))
        parts.append(blade.apply_translation([0, -62, hub + 6]))
    return trimesh.util.concatenate(parts).apply_translation([x, y, base])


def stations(places):
    """Cast iron Stations of the Cross on stone blocks, measured in photo 68."""

    def plate(outline, depth, x=0, holes=()):
        mesh = trimesh.creation.extrude_polygon(shapely.Polygon(outline, holes), depth)
        # The outline lies in the y-z plane.
        mesh.apply_transform([[0, 0, 1, x - depth / 2], [1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 1]])
        return mesh

    curve = np.linspace(0, 1, 9)
    slope = np.c_[2.95 * (1 - curve), 16.1 + 2.3 * curve**1.6]
    gable = [(-2.95, 15.8), (2.95, 15.8), *slope, *(slope[-2::-1] * [-1, 1])]
    opening = [(-2.1, 10.6), (2.1, 10.6), (2.1, 15.5), (-2.1, 15.5)]
    iron = [
        box(0, 0, 0.12, 2.6, 2.6, 0.24),
        solid([(0.72, 0.2), (0.64, 2.9)], 8),
        solid([(0.72, 2.9), (0.72, 3.2), (0.46, 3.4), (0.38, 7.6), (0.56, 7.7), (0.56, 7.9), (0.42, 8), (0.8, 8.6)], 16),
        plate([(-0.8, 8.5), (0.8, 8.5), (1.2, 9), (2.5, 9.5), (2.5, 9.8), (-2.5, 9.8), (-2.5, 9.5), (-1.2, 9)], 0.5),
        box(0, 0, 9.95, 1.5, 5.7, 0.35),
        plate([(-2.6, 10.1), (2.6, 10.1), (2.6, 15.9), (-2.6, 15.9)], 1.1, holes=[opening]),
        plate(opening, 0.3),
        plate(gable, 1),
        plate([*slope, *np.add(slope[::-1], [0, 0.32])], 1.5),
        plate([*(slope * [-1, 1]), *(slope[::-1] * [-1, 1] + [0, 0.32])], 1.5),
        box(0, 0, 18.8, 0.5, 0.5, 0.9),
        box(0, 0, 19.2, 0.8, 0.9, 0.2),
        box(0, 0, 20.3, 0.28, 0.28, 2.1),
        box(0, 0, 20.6, 0.28, 1.45, 0.28),
    ]
    for side in (-1, 1):
        for y, z in slope[[0, 3, 6]]:
            for shift, radius in [(0, 0.3), (0.26, 0.2), (-0.26, 0.2)]:
                iron.append(trimesh.creation.icosphere(1, radius).apply_translation([0, side * y + shift, z + 0.5 - abs(shift) / 2]))
        for y in (1.6, 2.1):
            iron.append(trimesh.creation.icosphere(1, 0.25).apply_translation([0, side * y, 9.3]))
    iron = trimesh.util.concatenate(iron)
    block = trimesh.convex.convex_hull(np.concatenate([box(0, 0, -2.6, w, w, h).vertices for w, h in [(5.7, 5), (5.5, 5.2)]]))
    stone = trimesh.util.concatenate([block, box(1.4, 0, -5.6, 7.5, 7.5, 1.6)])
    relief = trimesh.Trimesh([[0.18, y, z] for y, z in opening], [[0, 1, 2], [0, 2, 3]], process=False)
    grain = project(stone, 5.7)
    for k, (x, y, z, angle) in enumerate(places):
        pose = trimesh.transformations.rotation_matrix(angle, [0, 0, 1])
        pose[:3, 3] = 10 * x, 10 * y, 10 * z + 5.4
        corners = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
        yield "Cast", iron.copy().apply_transform(pose), None
        yield "Plinth", stone.copy().apply_transform(pose), grain
        yield "Stations", relief.copy().apply_transform(pose), np.add(corners, [k % 7, 1 - k // 7]) / [7, 2]


def courtyard(add):
    with np.load("landscape.npz") as site:
        for layer, material in [("near", "Land"), ("far", "Horizon")]:
            terrain = trimesh.Trimesh(10 * site[layer + "_terrain"], site[layer + "_faces"], process=False)
            add(material, terrain, site[layer + "_uv"])
        layers = [(f"roof_{k}", f"Roof {k}") for k in range(8)] + [(f"wall_{k}", f"Wall {k}") for k in range(6)]
        for layer, material in [*layers, ("frames", "Frame"), ("panes", "Pane")]:
            triangles = 10 * site[layer]
            add(material, trimesh.Trimesh(triangles, np.arange(len(triangles)).reshape(-1, 3), process=False))
        add("Hills", trimesh.Trimesh(10 * site["hills_terrain"], site["hills_faces"], process=False))
        add("Turbine", trimesh.util.concatenate([turbine(*row) for row in 10 * site["turbines"]]))
        for part in stations(site["stations"]):
            add(*part)
    x, y, angle, length, width, height = CONTAINER
    container = box(0, 0, height / 2, length, width, height)
    container.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
    add("Frame", container.apply_translation([x, y, ground(x / 10, y / 10) * 10]))
    add("Grass", box(18, 0, -1.05, 238, 226, 1.9))
    add("Path", box(89, 0, 0, 88, 49, 0.36))
    add("Gravel", octagon([(57, -0.4), (57, 0.12)]))
    for s in [-1, 1]:
        add("Trim", box(89, s * 24.9, 0, 88, 0.8, 0.5))
    add("Sandstone", box(49, 0, 0.52, 8, 22, 1))
    add("Sandstone", box(45, 0, 1, 5, 21, 2))
    for z, w, h in [(1, 12, 1.6), (5.4, 8.8, 0.85), (6.1, 9.6, 0.6)]:
        add("Sandstone", box(108, 0, z, w, w, h))
    plinth = solid([(8.3, 1.7), (6.1, 5.1)], 4)
    plinth.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 4, [0, 0, 1]))
    add("Sandstone", plinth.apply_translation([108, 0, 0]))
    add("Sandstone", box(108, 0, 20.5, 2.7, 2.7, 29))
    add("Sandstone", box(108, 0, 28.5, 2.76, 16, 2.6))
    add("Corpus", *relief())
    for s in [-1, 1]:
        for y in range(4):
            add("Wood", box(90, s * (19 + y), 4.6, 19, 0.83, 0.4))
        for z in [6.8, 8, 9.2]:
            add("Wood", box(90, s * 22.6, z, 19, 0.43, 0.98))
        for x in [83, 97]:
            for y in [19, 22]:
                add("Iron", rod([x, s * y, 0], [x, s * 20.5, 4.6], 0.24))
            add("Iron", rod([x, s * 20.5, 4.6], [x, s * 23, 9.8], 0.21))
            for z in [3.4, 6]:
                ring = trimesh.creation.torus(1.38, 0.13, major_sections=20, minor_sections=6)
                ring.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
                add("Iron", ring.apply_translation([x, s * 20.5, z]))
    for x, y, width, length in HEDGES:
        add("Hedge", box(x, y, 5.3, width, length, 10.6))


def cards(centers, normals, size, rng):
    """Square leaf sprays lying roughly along the given surface normals."""
    normals = normals + rng.normal(0, 0.45, normals.shape)
    normals /= np.linalg.norm(normals, axis=1)[:, None]
    along = np.cross(normals, rng.normal(size=normals.shape))
    along *= size * rng.uniform(0.4, 0.62, (len(centers), 1)) / np.linalg.norm(along, axis=1)[:, None]
    across = np.cross(normals, along)
    verts = np.stack([centers - along - across, centers + along - across, centers + along + across, centers - along + across], axis=1)
    faces = 4 * np.arange(len(centers))[:, None, None] + np.array([[0, 1, 2], [0, 2, 3]])
    uv = np.tile([[0, 0], [1, 0], [1, 1], [0, 1]], (len(centers), 1))
    return trimesh.Trimesh(verts.reshape(-1, 3), faces.reshape(-1, 3), process=False, visual=trimesh.visual.TextureVisuals(uv=uv))


def crown(centers, radii, count, size, rng):
    lobe = rng.integers(len(centers), size=count)
    normal = rng.normal(size=(count, 3))
    normal /= np.linalg.norm(normal, axis=1)[:, None]
    position = centers[lobe] + normal * (radii[lobe] * rng.uniform(0.72, 1.05, count))[:, None]
    # Sprays buried in a neighbouring lobe are never seen.
    seen = ~(np.linalg.norm(position[:, None] - centers, axis=2) < 0.68 * radii).any(axis=1)
    return cards(position[seen], normal[seen], size, rng)


def vegetation():
    rng = np.random.default_rng(26)
    up = np.array([0.0, 0.0, 1.0])
    clusters = []
    branches = []
    flowers = {"Ivory": [], "Rose": []}
    for x, y in TREES:
        root = np.array([x, y, 0.0])
        for j in range(12):
            angle = j * np.pi / 6
            n = np.array([np.cos(angle), np.sin(angle), 0])
            branches.append(rod(root + 5 * n, root + 7 * up, 1.15))
        trunk = root + 26 * up
        branches.append(
            solid([(3.7, 0), (2.65, 4), (2.25, 22), (1.85, 31), (1, 39)], 16).apply_translation(root),
        )
        for j in range(14):
            angle = j * 2.4
            n = np.array([np.cos(angle), np.sin(angle), 0])
            fork = trunk + n * rng.uniform(7, 18) + up * rng.uniform(4, 21)
            branches.append(rod(trunk + up * rng.uniform(-3, 6), fork, rng.uniform(0.8, 1.45)))
            for _ in range(5):
                tip = fork + np.multiply(rng.normal(size=3), [6, 6, 6]) + n * (9 if y < 0 else 7) + up * (7 if y < 0 else 4)
                ends = []
                for _ in range(5):
                    end = tip + rng.normal(0, 3.6, 3) + up * 3
                    end[2] = min(
                        end[2],
                        (72 if y < 0 else 65) - 0.019 * np.sum((end[:2] - root[:2]) ** 2) + rng.normal(),
                    )
                    ends.append(end)
                    clusters.append([*(end / 10), rng.uniform(0, 6.28), rng.uniform(0.87, 1.46)])
                    if rng.random() < 0.54:
                        flowers["Ivory" if y < 0 else "Rose"].append(
                            [*((end + up * 5 + n * 2) / 10), rng.uniform(0, 6.28), rng.uniform(0.7, 1.3)],
                        )
                junction = 0.23 * fork + 0.77 * np.mean(ends, axis=0)
                branches.append(rod(fork, junction, 0.51))
                branches.extend(rod(junction, end, 0.18) for end in ends)
    for name, positions in flowers.items():
        florets = []
        for k in range(22):
            angle = k * 2.4
            r = 0.56 - 0.018 * k
            floret = trimesh.creation.icosphere(0, 0.35 - 0.009 * k)
            florets.append(floret.apply_translation([r * np.cos(angle), r * np.sin(angle), k * 0.14]))
        yield name, trimesh.util.concatenate(florets), positions
    yield "Bark", trimesh.util.concatenate(branches), None
    with np.load("landscape.npz") as site:
        trees = np.concatenate([site["near_trees"], site["far_trees"]])
    distance = np.hypot(trees[:, 0], trees[:, 1])
    # The modelled tree is 8.8 m tall.
    trees = np.column_stack([trees[:, :3], rng.uniform(0, 6.28, len(trees)), trees[:, 3] / 8.8])
    grove, middle, distant = (trees[(distance >= a) & (distance < b)] for a, b in [(0, 34), (34, 260), (260, 9999)])
    yield "Bark", solid([(2.3, 0), (1.2, 45)], 6), middle.tolist()
    yield "Bark", solid([(2.3, 0), (1.2, 45)], 8), grove.tolist()
    directions = rng.normal(size=(24, 3))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    centers = [0, 0, 49] + directions * rng.uniform(10, 24, (24, 1))
    radii = rng.uniform(11, 18, 24)
    for trees, count, size, detail in [(grove, 4600, 9, 1), (middle, 1700, 11, 0)]:
        core = [trimesh.creation.icosphere(detail, 0.45 * r).apply_translation(c) for c, r in zip(centers, radii, strict=True)]
        yield "Canopy", trimesh.util.concatenate(core), trees.tolist()
        yield "Foliage", crown(centers, radii, count, size, rng), trees.tolist()
    lobes = [trimesh.creation.icosphere(0, 1.25 * r).apply_translation(c) for c, r in zip(centers[:9], radii[:9], strict=True)]
    yield "Canopy", trimesh.util.concatenate(lobes), distant.tolist()

    points, normals = [], []
    for x, y, width, length in HEDGES:
        for normal, across, along, offset in [
            ([0, 0, 1], width, length, None),
            ([1, 0, 0], length, 10.6, width),
            ([-1, 0, 0], length, 10.6, width),
            ([0, 1, 0], width, 10.6, length),
            ([0, -1, 0], width, 10.6, length),
        ]:
            count = int(across * along / 3.2)
            u, v = rng.uniform(-0.5, 0.5, (2, count)) * [[across], [along]]
            if offset is None:
                points.append(np.c_[x + u, y + v, np.full(count, 10.5)])
            elif normal[0]:
                points.append(np.c_[np.full(count, x + normal[0] * offset / 2), y + u, 5.3 + v])
            else:
                points.append(np.c_[x + u, np.full(count, y + normal[1] * offset / 2), 5.3 + v])
            normals.append(np.tile(np.array(normal, dtype=float), (count, 1)))
    yield "Clipped", cards(np.concatenate(points), np.concatenate(normals), 3.4, rng), None

    for name in ["Leaf", "Lime", "Shade"]:
        verts = []
        faces = []
        for _ in range(13):
            axis = rng.normal(size=3)
            axis /= np.linalg.norm(axis)
            start = axis * rng.uniform(0.3, 5)
            for k in range(5):
                t = k * 1.257
                d = np.array([np.cos(t), np.sin(t), rng.uniform(-0.95, 0.36)])
                w = np.cross(up, d) * rng.uniform(0.32, 0.54)
                i = len(verts)
                mid = start + d * 1.05 + up * 0.16
                verts.extend([start, mid + w, mid - w, start + 1.86 * d - up * 0.36])
                faces.extend([[i, i + 3, i + 1], [i, i + 2, i + 3]])
        yield name, trimesh.Trimesh(verts, faces, process=False), clusters


def turf():
    rng = np.random.default_rng(16)
    verts, faces = [], []
    for _ in range(20):
        x, y = rng.uniform(-1.7, 1.7, 2)
        z = rng.uniform(0.25, 0.95)
        i = len(verts)
        verts.extend([(x - 0.04, y, 0), (x + 0.04, y, 0), (x + 0.15, y + 0.18, z)])
        faces.append((i, i + 1, i + 2))
    tuft = trimesh.Trimesh(verts, faces, process=False)
    positions = []
    for x, y in rng.uniform([-9.7, -11], [13.2, 11], (1750, 2)):
        if max(abs(x), abs(y), (abs(x) + abs(y)) / np.sqrt(2)) > 4.65 and not (x > 4.4 and abs(y) < 2.57):
            positions.append([x, y, -0.012, rng.uniform(0, 6.28), rng.uniform(0.55, 1.25)])
    with np.load("landscape.npz") as site:
        points = site["near_terrain"]
        surface = LinearNDInterpolator(points[:, :2], points[:, 2])
        texture = LinearNDInterpolator(points[:, :2], site["near_uv"])
    kinds = np.array(Image.open("textures/Kinds.jpg"))
    spots = rng.normal([14, 0], [13, 19], (16000, 2))
    outside = (spots[:, 0] < -10.3) | (spots[:, 0] > 13.4) | (abs(spots[:, 1]) > 11.4)
    spots = spots[outside & (np.hypot(*spots.T) < 60)]
    u, v = texture(spots).T * 900
    paved = kinds[(900 - v).astype(int), u.astype(int), 0]
    for (x, y), z in zip(spots[paved < 60], surface(spots[paved < 60]), strict=True):
        positions.append([x, y, z, rng.uniform(0, 6.28), rng.uniform(0.8, 1.9)])
    return "Tuft", tuft, positions
