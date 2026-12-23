"""Gerchsheim chapel. Geometry in decimetres, entrance facing +X."""

import itertools

import numpy as np
import trimesh

TARGET_HEIGHT_MM = 160
P = np.pi / 8


def solid(profile, sections):
    return trimesh.creation.revolve(
        [(0, profile[0][1]), *profile, (0, profile[-1][1])],
        sections=sections,
    )


ANGLES = np.arange(8) * 2 * P


def octagon(profile):
    mesh = solid([(r / np.cos(P), z) for r, z in profile], sections=8)
    mesh.apply_transform(trimesh.transformations.rotation_matrix(P, [0, 0, 1]))
    return mesh


def box(x, y, z, a, b, c):
    return trimesh.creation.box([a, b, c]).apply_translation([x, y, z])


def rod(a, b, r):
    return trimesh.creation.cylinder(r, segment=[a, b], sections=10)


def face_frame(theta):
    n = np.array([np.cos(theta), np.sin(theta), 0.0])  # radial (outward)
    t = np.array([-np.sin(theta), np.cos(theta), 0.0])  # tangential
    z = np.array([0.0, 0.0, 1.0])
    return n, t, z


def outline_cutter(theta, pts, zc, r_inner, r_outer):
    """Solid radial prism whose cross-section is the convex outline `pts` (list of
    (u, v): u = tangential/horizontal, v = vertical offset from zc). Spans radius
    r_inner..r_outer along the face normal. Used for windows, raised frames, door."""
    n, t, z = face_frame(theta)
    pts = np.asarray(pts, dtype=float)
    m = len(pts)
    verts, faces = [], []

    def ring(radius):
        start = len(verts)
        base = radius * n + np.array([0, 0, zc])
        for u, v in pts:
            verts.append(base + u * t + v * z)
        return start

    s_in = ring(r_inner)
    s_out = ring(r_outer)
    for k in range(m):
        k2 = (k + 1) % m
        faces.append((s_in + k, s_in + k2, s_out + k2))
        faces.append((s_in + k, s_out + k2, s_out + k))

    def cap(start, radius, flip):
        c = len(verts)
        u0, v0 = pts.mean(axis=0)
        verts.append(radius * n + np.array([0, 0, zc]) + u0 * t + v0 * z)
        for k in range(m):
            k2 = (k + 1) % m
            if flip:
                faces.append((start + k2, start + k, c))
            else:
                faces.append((start + k, start + k2, c))

    cap(s_in, r_inner, flip=True)
    cap(s_out, r_outer, flip=False)
    mesh = trimesh.Trimesh(
        vertices=np.array(verts),
        faces=np.array(faces),
        process=True,
    )
    mesh.fix_normals()
    return mesh


def capsule_pts(hw, hh, n=12):
    """Stadium / capsule outline: straight sides + semicircular top & bottom (radius hw)."""
    sh = hh - hw  # half-height of the straight section
    pts = []
    for a in np.linspace(0, np.pi, n):  # top semicircle
        pts.append((hw * np.cos(a), sh + hw * np.sin(a)))
    for a in np.linspace(np.pi, 2 * np.pi, n):  # bottom semicircle
        pts.append((hw * np.cos(a), -sh + hw * np.sin(a)))
    return pts


def rect_pts(hw, hh):
    return [(hw, hh), (-hw, hh), (-hw, -hh), (hw, -hh)]


def box_cutter(theta, zc, half_w, half_h, r_inner, r_outer):
    """Rectangular radial recess (used for lantern louvers)."""
    depth = r_outer - r_inner
    rc = 0.5 * (r_inner + r_outer)
    m = trimesh.creation.box(extents=[depth, 2 * half_w, 2 * half_h])
    T = trimesh.transformations.rotation_matrix(theta, [0, 0, 1])
    m.apply_transform(T)
    m.apply_translation((rc * np.cos(theta), rc * np.sin(theta), zc))
    return m


def union(meshes):
    return trimesh.boolean.union(meshes, engine="manifold")


def difference(a, b):
    return trimesh.boolean.difference([a, b], engine="manifold")


def dome():
    # The standing seams follow the octagonal eaves into a rounded crown.
    profile = [
        (51, 63),
        (50, 64),
        (48, 66),
        (46, 69),
        (44.5, 73),
        (43, 79),
        (41.5, 86),
        (39, 93),
        (35, 100),
        (30, 106),
        (24, 111),
        (17, 114.5),
        (10, 116),
    ]
    roof = solid(profile, sections=96)

    def radius(t, z):
        return 1 + np.clip((100 - z) / 37, 0, 1) * (1 / np.cos((t + P) % (2 * P) - P) - 1)

    x, y, z = roof.vertices.T
    roof.vertices[:, :2] *= radius(np.arctan2(y, x), z)[:, None]
    yield roof
    for t in np.arange(32) * P / 2:
        n, _, up = face_frame(t)
        path = [r * radius(t, z) * n + z * up for r, z in profile]
        for a, b in itertools.pairwise(path):
            yield rod(a, b, 0.48)


def glazing(t, w, h, z, segments, levels):
    # Photo 31 at 545 x 820. Each rail anchors the center and both outer lead strips.
    rails = [(266, 680, 125, 1.8), (265, 524, 119, 1.6), (264, 383, 113, 1.3), (263, 256, 108, 1), (262, 138, 104, 0.8)]
    n, u, up = face_frame(t)
    verts, uv, faces = [], [], []

    def vertex(x, y, px, py):
        verts.append(41 * n + x * u + (z + y) * up)
        uv.append((px / 545, 1 - py / 820))
        return len(verts) - 1

    # The small window has the first and last rows of the tall ones.
    rows = [(0, 1), (3, 4)] if len(levels) == 3 else itertools.pairwise(range(5))
    for pair, heights in zip(rows, itertools.pairwise(levels), strict=True):
        for rail, height in zip(pair, heights, strict=True):
            cx, cy, r, skew = rails[rail]
            for col, x in enumerate(np.linspace(-1, 1, 13)):
                i = vertex(x * w, height, cx + x * (r + 12), cy - x * skew)
                if height == heights[1] and col:
                    faces.extend([(i - 14, i - 13, i), (i - 14, i, i - 1)])
    corner = np.arcsin((levels[-1] - h + w) / w)
    for sign, idx, center, rise in [(-1, 0, 6, 133), (1, 4, len(verts) - 7, 84)]:
        cx, cy, r, skew = rails[idx]
        last = center + 6
        for a in np.linspace(0, np.pi, segments)[1:]:
            b = corner + a * (1 - 2 * corner / np.pi)
            y = h - w + w * np.sin(b)
            i = vertex(w * np.cos(b), sign * y, cx + np.cos(a) * r, cy - skew * np.cos(a) - sign * rise * np.sin(a))
            faces.append((center, last, i) if sign > 0 else (center, i, last))
            last = i
    glass = trimesh.Trimesh(verts, faces, process=False)
    glass.visual = trimesh.visual.TextureVisuals(uv=uv)
    return glass


def architecture(walk=False):
    wall = octagon([(45, 0), (45, 56)])
    cuts = []
    for i, t in enumerate(ANGLES):
        if i == 4:
            continue
        w, h, z = (3.8, 5.6, 42) if i == 0 else (4.6, 14.4, 30)
        segments = 33 if walk else 12
        frame = outline_cutter(t, capsule_pts(w + 1.9, h + 1.9, segments), z, 45 if walk else 44.6, 45.85)
        hole = outline_cutter(t, capsule_pts(w, h, segments), z, 38 if walk else 40, 47)
        yield "Trim", difference(frame, hole)
        cuts.append(hole)
        n, u, up = face_frame(t)
        if walk:
            levels = np.linspace(w - h, h - w, 5) if i else np.array([-3.3, 0, 3.3])
            yield "Glass", glazing(t, w, h, z, segments, levels)
            for dz in levels:
                center = 41 * n + (z + dz) * up
                yield "Iron", rod(center - w * u, center + w * u, 0.13)
            yield "Iron", rod(41 * n + (z - h) * up, 41 * n + (z + h) * up, 0.13)
            continue
        yield "Iron", rod(40 * n + (z - h) * up, 40 * n + (z + h) * up, 0.56)
        for dz in np.linspace(w - h, h - w, 4 if i else 2):
            center = 40 * n + (z + dz) * up
            yield "Iron", rod(center - w * u, center + w * u, 0.56)
    portal = box(45.75, 0, 14, 1.5, 22, 28) if walk else box(45, 0, 14, 3, 22, 28)
    door = box(43, 0, 12.5, 12 if walk else 7, 17, 27)
    yield "Sandstone", difference(portal, door)
    yield "Sandstone", box(46, 0, 28, 2.5, 23, 1.3)
    yield "Sandstone", box(46, 0, 30, 2, 13, 2.8)
    yield "Sandstone", box(45, 0, 33, 2.6, 4, 4)
    for width, depth in [(10.5, 46.6), (9.5, 46.85), (8.85, 46.7)]:
        for sign in [-1, 1]:
            yield "Sandstone", box(depth, sign * width, 14, 0.83, 0.68, 26)
        yield "Sandstone", box(depth, 0, 17.5 + width, 0.83, 2 * width, 0.68)
    for sign in [-1, 1]:
        yield "Sandstone", box(46.4, sign * 9.85, 3, 1.4, 2.7, 6)
    yield "Sandstone", box(45, 0, 51.8, 2, 4, 3.8)
    yield "Sandstone", box(46, 0, 51.8, 1, 2.8, 0.65)
    yield "Sandstone", box(46, 0, 51.8, 1, 0.65, 2.8)
    if walk:
        # The glass at 41 dm separates plaster reveals inside from stone reveals outside.
        for name, inner, outer in [("Plaster", 39, 41), ("Stone", 41, 45)]:
            shell = difference(octagon([(outer, 0), (outer, 56)]), octagon([(inner, -1), (inner, 57)]))
            yield name, difference(shell, union([*cuts, door]))
    else:
        yield "Stone", difference(wall, union([*cuts, door]))
    yield (
        "Trim",
        difference(octagon([(46, -1), (46, 1), (45, 2)]), box(45, 0, 1, 6, 18, 6)),
    )
    if not walk:
        yield "Wood", box(41, 0, 13, 3, 18, 27)
        for y in [-4.25, 4.25]:
            for z in [4.5, 13, 21.5]:
                yield "Wood", box(42.7, y, z, 1.3, 6.6, 6.8)
        yield "Trim", box(45, 0, 0, 6, 23, 2)
    yield "Sandstone", octagon([(45.6, 54), (45.6, 55.5)])
    yield "Trim", octagon([(45, 55), (46, 57), (49, 60), (50, 61)])
    yield "Copper", octagon([(49, 60.5), (51, 62), (51, 63.3)])
    for part in dome():
        yield "Copper", part
    yield "Copper", octagon([(10.6, 115), (10.6, 119), (9.8, 120)])
    lantern = octagon([(9.8, 118), (9.8, 139)])
    yield (
        "Dark",
        difference(
            lantern,
            union(
                [box_cutter(t, z, 2.7, 0.76, 8, 11) for t in ANGLES for z in range(122, 138, 3)],
            ),
        ),
    )
    yield "Copper", octagon([(9.7, 117), (10.35, 118), (10.35, 121.3), (10, 121.8)])
    for t in ANGLES:
        n, _, up = face_frame(t + P)
        yield "Dark", rod(10.38 * n + 120 * up, 10.38 * n + 139 * up, 0.49)
    yield "Copper", octagon([(10, 138), (12, 140), (12, 141), (10, 142)])
    yield (
        "Copper",
        solid(
            [(10, 141), (8.5, 145), (8.4, 151), (7.5, 155), (5, 159), (2, 162)],
            sections=48,
        ),
    )
    yield "Dark", solid([(1.35, 161), (0.83, 177), (0.66, 194)], 16)
    yield "Gold", trimesh.creation.icosphere(3, 3).apply_translation([0, 0, 177])
    yield "Dark", rod([0, -5.7, 188], [0, 5.7, 188], 0.67)
    for sign in (-1, 1):
        for level in (-1, 1):
            scroll = trimesh.creation.torus(1.34, 0.42, major_sections=24, minor_sections=8)
            scroll.apply_transform(trimesh.transformations.rotation_matrix(np.pi / 2, [0, 1, 0]))
            yield "Dark", scroll.apply_translation([0, sign * 1.82, 188 + level * 1.82])
        yield "Dark", trimesh.creation.icosphere(2, 0.92).apply_translation([0, sign * 5.45, 188])


def build():
    mesh = union([m for _, m in architecture()])
    mesh.apply_translation([0, 0, -mesh.bounds[0, 2]])
    return mesh.apply_scale(TARGET_HEIGHT_MM / mesh.extents[2])


if __name__ == "__main__":
    mesh = build()
    check = trimesh.load(
        trimesh.util.wrap_as_stream(mesh.export(file_type="stl")),
        file_type="stl",
    )
    print(check, check.extents, check.is_volume, check.body_count)
    assert check.is_volume and check.body_count == 1
    mesh.export("chapel.stl")
