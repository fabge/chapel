"""Forecourt, wayside cross and summer chestnuts in decimetres."""

import numpy as np
import shapely
import trimesh

from build_chapel import box, rod, solid

TREES = [(106, -39), (106, 39)]
HEDGES = [(-94, 0, 12, 222)]
for side in [-1, 1]:
    HEDGES.extend([(124, side * 67, 16, 85), (14, side * 105, 204, 12)])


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


def courtyard(add):
    with np.load("landscape.npz") as site:
        terrain = trimesh.Trimesh(10 * site["terrain"], site["faces"], process=False)
        add("Land", terrain, site["uv"])
        for layer, material in [("walls", "Facade"), ("roofs", "Slate")]:
            triangles = 10 * site[layer].reshape(-1, 3)
            add(material, trimesh.Trimesh(triangles, np.arange(len(triangles)).reshape(-1, 3), process=False))
    add("Grass", box(18, 0, -1.05, 238, 226, 1.9))
    add("Path", box(89, 0, 0, 88, 49, 0.36))
    add("Road", box(151, 0, -0.8, 36, 310, 1.8))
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


def folded(base, middle, across, tip):
    """Leaves of two triangles, creased along the midrib."""
    verts = np.stack([base, middle + across, middle - across, tip], axis=1).reshape(-1, 3)
    faces = 4 * np.arange(len(base))[:, None, None] + np.array([[0, 3, 1], [0, 2, 3]])
    return trimesh.Trimesh(verts, faces.reshape(-1, 3), process=False)


def vegetation():
    rng = np.random.default_rng(26)
    up = np.array([0.0, 0.0, 1.0])
    clusters = []
    hedge = []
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
    for x, y, width, length in HEDGES:
        for i in np.linspace(-width / 2, width / 2, int(width / 4) + 1):
            for j in np.linspace(-length / 2, length / 2, int(length / 4) + 1):
                for z in [2, 6, 10]:
                    if z == 10 or abs(i) == width / 2 or abs(j) == length / 2:
                        hedge.append(
                            [
                                (x + i) / 10,
                                (y + j) / 10,
                                (z + rng.uniform(-0.6, 0.6)) / 10,
                                rng.uniform(0, 6.28),
                                rng.uniform(0.46, 0.64),
                            ],
                        )
    with np.load("landscape.npz") as site:
        grove = site["grove"].copy()
    grove[:, 3] *= 0.25
    grove = np.insert(grove, 3, rng.uniform(0, 6.28, len(grove)), axis=1)
    yield "Bark", solid([(2.3, 0), (1.2, 45)], 8), grove.tolist()
    directions = rng.normal(size=(24, 3))
    directions /= np.linalg.norm(directions, axis=1)[:, None]
    centers = [0, 0, 49] + directions * rng.uniform(10, 24, (24, 1))
    radii = rng.uniform(11, 18, 24)
    core = [trimesh.creation.icosphere(1, 0.68 * r).apply_translation(c) for c, r in zip(centers, radii, strict=True)]
    for name, count, cores in [("Canopy", 7000, core), ("Sunleaf", 7000, [])]:
        lobe = rng.integers(24, size=count)
        normal = rng.normal(size=(count, 3))
        normal /= np.linalg.norm(normal, axis=1)[:, None]
        base = centers[lobe] + normal * (radii[lobe] * rng.uniform(0.7, 1.08, count))[:, None]
        # Leaves buried in a neighbouring lobe are never seen.
        buried = np.linalg.norm(base[:, None] - centers, axis=2) < 0.8 * radii
        base, normal = base[~buried.any(axis=1)], normal[~buried.any(axis=1)]
        along = np.cross(normal, rng.normal(size=normal.shape))
        along /= np.linalg.norm(along, axis=1)[:, None]
        across = np.cross(normal, along)
        along = (along + 0.45 * normal) * rng.uniform(2.4, 3.8, (len(base), 1))
        middle = base + 0.45 * along + 0.35 * normal
        yield name, trimesh.util.concatenate([*cores, folded(base, middle, across, base + along)]), grove.tolist()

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
        positions = [*clusters, *hedge[::2]]
        yield name, trimesh.Trimesh(verts, faces, process=False), positions


def turf():
    rng = np.random.default_rng(16)
    verts, faces = [], []
    for _ in range(36):
        x, y = rng.uniform(-2, 2, 2)
        z = rng.uniform(0.25, 0.95)
        i = len(verts)
        verts.extend([(x - 0.04, y, 0), (x + 0.04, y, 0), (x + 0.15, y + 0.18, z)])
        faces.append((i, i + 1, i + 2))
    tuft = trimesh.Trimesh(verts, faces, process=False)
    positions = []
    for x, y in rng.uniform([-9.7, -11], [13.2, 11], (1750, 2)):
        if max(abs(x), abs(y), (abs(x) + abs(y)) / np.sqrt(2)) > 4.65 and not (x > 4.4 and abs(y) < 2.57):
            positions.append([x, y, -0.012, rng.uniform(0, 6.28), rng.uniform(0.55, 1.25)])
    return "Tuft", tuft, positions
