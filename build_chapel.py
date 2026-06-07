#!/usr/bin/env python3
"""
Parametric 3D model of the chapel "Maria Koenigin des Friedens", Gerchsheim (97950).

This is NOT a photogrammetric scan (that needs dozens of ring photos + a reconstruction
pipeline). It's a clean, watertight, parametric reconstruction of the building's FORM,
built to be 3D printable. Octagonal baroque chapel with a bell-shaped ("welsche Haube")
dome, a louvered lantern, and a ball+cross finial.

All dimensions below are in MODEL units; the whole thing is scaled to TARGET_HEIGHT_MM
at the end. Tweak the PARAMETERS block and re-run.

Output: chapel.stl  (+ preview PNGs)
"""

import numpy as np
import trimesh

# --------------------------------------------------------------------------------------
# PARAMETERS  (model units; final scaled to TARGET_HEIGHT_MM)
# --------------------------------------------------------------------------------------
TARGET_HEIGHT_MM = 160.0     # total printed height incl. cross
INCLUDE_FINIAL   = True      # the thin spike+ball+cross on top (fragile to print)
INCLUDE_WINDOWS  = True
INCLUDE_DOOR     = True
INCLUDE_LOUVERS  = True
SECTIONS_ROUND   = 96        # facets for the round dome / ball
PHASE8           = np.pi / 8  # rotate octagons so a flat face points toward +X (door side)

# Proportions fitted to photos/04_side_daylight_BEST.png (near-orthographic 3/4 view).
# KEY: the dome is WIDE and FLAT -- width:height ~1.9 -- NOT a tall bulb/onion. Measured
# fractions of total height-to-cross: wall 0.33, dome 0.28, lantern 0.14, cap 0.09,
# finial 0.16; body across-corners ~0.47 x height; dome eave ~0.55 (overhangs widely).
# (Total model height-to-cross ~= 205 u, scaled to TARGET_HEIGHT_MM at the end.)
R_BODY  = 47.5               # octagon circumradius (across-corners=95, across-flats=87.8)
Z_PLINTH0, Z_PLINTH1 = 0.0, 4.0
Z_BODY0,  Z_BODY1     = 4.0, 66.0      # TALL octagonal drum
Z_DOME0               = 66.0
Z_DOME1               = 123.0          # WIDE, FLAT "welsche Haube" dome (w:h ~1.9, NOT a bulb)
Z_LANT0,  Z_LANT1     = 123.0, 150.0   # louvered lantern
Z_LCAP0               = 150.0
Z_LCAP1               = 168.0          # little onion cap
R_LANT  = 12.0               # slender lantern


# --------------------------------------------------------------------------------------
# Mesh helpers (everything is built explicitly so the result is watertight & manifold)
# --------------------------------------------------------------------------------------
def revolve(profile, sections, phase=0.0):
    """Surface of revolution about Z.
    profile: list of (r, z) bottom->top. r==0 at an end => apex (no cap).
    Otherwise the open ends are closed with a flat disk => watertight solid.
    """
    profile = [(float(r), float(z)) for r, z in profile]
    angles = phase + np.linspace(0.0, 2.0 * np.pi, sections, endpoint=False)
    ca, sa = np.cos(angles), np.sin(angles)

    verts, faces = [], []
    rings = []  # index info per profile level
    for (r, z) in profile:
        if r <= 1e-9:
            verts.append((0.0, 0.0, z))
            rings.append(("apex", len(verts) - 1))
        else:
            start = len(verts)
            for k in range(sections):
                verts.append((r * ca[k], r * sa[k], z))
            rings.append(("ring", start))

    def ring_face(a, b):  # connect two full rings a->b (b above a)
        for k in range(sections):
            k2 = (k + 1) % sections
            faces.append((a + k, a + k2, b + k2))
            faces.append((a + k, b + k2, b + k))

    for i in range(len(rings) - 1):
        t0, i0 = rings[i]
        t1, i1 = rings[i + 1]
        if t0 == "ring" and t1 == "ring":
            ring_face(i0, i1)
        elif t0 == "ring" and t1 == "apex":  # cap up to apex
            for k in range(sections):
                k2 = (k + 1) % sections
                faces.append((i0 + k, i0 + k2, i1))
        elif t0 == "apex" and t1 == "ring":  # apex up to ring
            for k in range(sections):
                k2 = (k + 1) % sections
                faces.append((i0, i1 + k2, i1 + k))

    # close open flat ends with a center vertex + fan
    def close_end(level_idx, top):
        t, start = rings[level_idx]
        if t != "ring":
            return
        z = profile[level_idx][1]
        c = len(verts)
        verts.append((0.0, 0.0, z))
        for k in range(sections):
            k2 = (k + 1) % sections
            if top:
                faces.append((start + k, start + k2, c))
            else:
                faces.append((start + k2, start + k, c))

    close_end(0, top=False)
    close_end(len(rings) - 1, top=True)

    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m.fix_normals()
    return m


def octa_prism(r, z0, z1):
    return revolve([(r, z0), (r, z1)], sections=8, phase=PHASE8)


def sphere(cx, cy, cz, r, sections=48):
    n = 24
    prof = [(r * np.sin(t), cz - r * np.cos(t)) for t in np.linspace(0, np.pi, n)]
    m = revolve(prof, sections=sections)
    m.apply_translation((cx, cy, 0))
    return m


def face_frame(theta):
    n = np.array([np.cos(theta), np.sin(theta), 0.0])      # radial (outward)
    t = np.array([-np.sin(theta), np.cos(theta), 0.0])     # tangential
    z = np.array([0.0, 0.0, 1.0])
    return n, t, z


def ellipse_cutter(theta, zc, half_w, half_h, r_inner, r_outer, sections=48):
    """Elliptical recess poking radially into a wall face centered at angle theta.
    half_w = tangential (horizontal) half-size, half_h = vertical half-size."""
    n, t, z = face_frame(theta)
    aa = np.linspace(0, 2 * np.pi, sections, endpoint=False)
    verts, faces = [], []

    def ring(radius):
        start = len(verts)
        base = radius * n + np.array([0, 0, zc])
        for a in aa:
            p = base + half_w * np.cos(a) * t + half_h * np.sin(a) * z
            verts.append(p)
        return start

    s_in = ring(r_inner)
    s_out = ring(r_outer)
    for k in range(sections):
        k2 = (k + 1) % sections
        faces.append((s_in + k, s_in + k2, s_out + k2))
        faces.append((s_in + k, s_out + k2, s_out + k))

    def cap(start, center_r, flip):
        c = len(verts)
        verts.append(center_r * n + np.array([0, 0, zc]))
        for k in range(sections):
            k2 = (k + 1) % sections
            if flip:
                faces.append((start + k2, start + k, c))
            else:
                faces.append((start + k, start + k2, c))

    cap(s_in, r_inner, flip=True)
    cap(s_out, r_outer, flip=False)
    m = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    m.fix_normals()
    return m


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
        for (u, v) in pts:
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
    mesh = trimesh.Trimesh(vertices=np.array(verts), faces=np.array(faces), process=True)
    mesh.fix_normals()
    return mesh


def capsule_pts(hw, hh, n=12):
    """Stadium / capsule outline: straight sides + semicircular top & bottom (radius hw)."""
    sh = hh - hw  # half-height of the straight section
    pts = []
    for a in np.linspace(0, np.pi, n):           # top semicircle
        pts.append((hw * np.cos(a), sh + hw * np.sin(a)))
    for a in np.linspace(np.pi, 2 * np.pi, n):   # bottom semicircle
        pts.append((hw * np.cos(a), -sh + hw * np.sin(a)))
    return pts


def pill_pts(hw, hh, n=10):
    """Horizontal pill/capsule: straight top & bottom, semicircular left & right ends.
    hw = horizontal (tangential) half, hh = vertical half (hw > hh)."""
    return [(v, u) for (u, v) in capsule_pts(hh, hw, n)]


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


# --------------------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------------------
def build():
    solids = []
    # Flat-face CENTRES. The octagon prism has its VERTICES at PHASE8 + k*45deg, so the
    # face centres sit at 0, 45, 90 ... deg (phase 0). Openings must go on face centres,
    # NOT at PHASE8 (that would land them on the corners).
    face_angles = [i * (2 * np.pi / 8) for i in range(8)]
    door_face = 0          # +X face holds the door (centred)
    win_zc  = 31.0         # window vertical centre (slightly below wall mid)

    RFACE = R_BODY * np.cos(np.pi / 8)          # across-flats radius (= 44.3)
    r_sur_in, r_sur_out = RFACE - 4.0, RFACE + 1.7   # raised surround radial span
    r_cut_in, r_cut_out = RFACE - 7.0, RFACE + 2.7   # recess radial span (cuts surround)

    # plinth + octagonal drum + thin sandstone cornice lip at the dome springing
    solids.append(octa_prism(R_BODY + 3.0, Z_PLINTH0, Z_PLINTH1))
    solids.append(octa_prism(R_BODY, Z_BODY0, Z_BODY1))
    # flared sandstone cornice: slants up-and-OUT from the wall, the supporting structure
    # visible just below the copper roof.
    solids.append(revolve([(R_BODY, Z_BODY1 - 3.0), (R_BODY + 4.5, Z_BODY1 + 0.5)],
                          sections=8, phase=PHASE8))

    # "welsche Haube" dome with an EVERTED, UPTURNED flared eave (a bell-mouth/trumpet
    # flare): the bottom rim kicks OUT and UP (the rim "stands up" like a flared lip),
    # widest of all, projecting past the cornice. Above the rim the surface sweeps back
    # IN (concave bell mouth), then a modest convex body curves over a flat top to the neck.
    dome_profile = [
        (53.5, Z_DOME0 + 0.5),  # underside, tucked up under the flared rim
        (57.5, Z_DOME0 + 4.0),  # RIM TIP: widest + higher than the underside => stands UP
        (54.5, Z_DOME0 + 7.5),  # concave sweep back IN (the bell mouth of the flare)
        (51.8, Z_DOME0 + 12.0),
        (50.6, Z_DOME0 + 17.0), # body (only slightly narrower than... no: well inside rim)
        (49.6, Z_DOME0 + 22.0),
        (47.8, Z_DOME0 + 28.0),
        (44.8, Z_DOME0 + 34.0),
        (40.5, Z_DOME0 + 40.0),
        (34.5, Z_DOME0 + 46.0), # curves over the flattened top
        (26.5, Z_DOME0 + 51.0),
        (18.5, Z_DOME0 + 55.0),
        (R_LANT, Z_DOME1),      # neck into the lantern
    ]
    solids.append(revolve(dome_profile, sections=SECTIONS_ROUND))

    # slender lantern: thin base molding, tall louvered drum, thin top cornice
    solids.append(octa_prism(14.0, Z_LANT0, Z_LANT0 + 2.0))
    solids.append(octa_prism(R_LANT, Z_LANT0 + 2.0, Z_LANT1 - 2.5))
    solids.append(octa_prism(14.0, Z_LANT1 - 2.5, Z_LANT1))

    # little onion cap (slight bulge, then necks to a point)
    cap_profile = [
        (R_LANT, Z_LCAP0),
        (13.0, Z_LCAP0 + 3.0),
        (11.0, Z_LCAP0 + 7.5),
        (7.5, Z_LCAP0 + 12.0),
        (4.0, Z_LCAP0 + 15.5),
        (2.1, Z_LCAP1),
    ]
    solids.append(revolve(cap_profile, sections=SECTIONS_ROUND))

    if INCLUDE_FINIAL:        # slender: thin rod, small gold ball, thin rod, light cross
        solids.append(revolve([(1.7, Z_LCAP1), (1.7, 178.0)], sections=24))  # pole
        solids.append(sphere(0, 0, 181.5, 3.2))                             # gold ball
        solids.append(revolve([(1.5, 185.0), (0.8, 196.0)], sections=20))   # thin spike
        vbar = trimesh.creation.box(extents=[1.9, 1.9, 11.0]); vbar.apply_translation((0, 0, 200.5))
        hbar = trimesh.creation.box(extents=[1.9, 6.6, 1.9]);  hbar.apply_translation((0, 0, 202.5))
        solids += [vbar, hbar]

    # raised stone surrounds (additive); all 7 non-door faces carry identical tall windows.
    if INCLUDE_WINDOWS:
        for i, th in enumerate(face_angles):
            if i == door_face and INCLUDE_DOOR:
                continue
            solids.append(outline_cutter(th, capsule_pts(6.0, 16.0), zc=win_zc,
                                         r_inner=r_sur_in, r_outer=r_sur_out))
    if INCLUDE_DOOR:
        th = face_angles[door_face]
        solids.append(outline_cutter(th, rect_pts(6.5, 15.5), zc=Z_BODY0 + 15.0,
                                     r_inner=r_sur_in, r_outer=r_sur_out))
        # small VERTICAL pill window above the door
        solids.append(outline_cutter(th, capsule_pts(3.6, 5.6), zc=44.0,
                                     r_inner=r_sur_in, r_outer=r_sur_out))

    body = union(solids)

    # ---- subtractive details (blind recesses) ----
    cutters = []
    if INCLUDE_WINDOWS:
        for i, th in enumerate(face_angles):
            if i == door_face and INCLUDE_DOOR:
                continue
            cutters.append(outline_cutter(th, capsule_pts(4.3, 14.0), zc=win_zc,
                                          r_inner=r_cut_in, r_outer=r_cut_out))
    if INCLUDE_DOOR:
        th = face_angles[door_face]
        cutters.append(outline_cutter(th, rect_pts(4.6, 13.5), zc=Z_BODY0 + 14.0,
                                      r_inner=r_cut_in, r_outer=r_cut_out))
        cutters.append(outline_cutter(th, capsule_pts(2.4, 4.2), zc=44.0,
                                      r_inner=r_cut_in, r_outer=r_cut_out))
    if INCLUDE_LOUVERS:
        rl = R_LANT * np.cos(np.pi / 8)
        for th in face_angles:               # horizontal slats on the lantern
            for zc in (Z_LANT0 + 7.0, Z_LANT0 + 11.0, Z_LANT0 + 15.0):
                cutters.append(box_cutter(th, zc=zc, half_w=3.0, half_h=1.0,
                                          r_inner=rl - 3.0, r_outer=rl + 3.0))

    if cutters:
        body = difference(body, union(cutters))

    # scale to target height, drop to z=0
    body.apply_translation((0, 0, -body.bounds[0][2]))
    scale = TARGET_HEIGHT_MM / body.extents[2]
    body.apply_scale(scale)
    return body


def report(m):
    ext = m.extents
    print(f"watertight : {m.is_watertight}")
    print(f"volume(mm3): {m.volume:,.0f}   (~{m.volume/1000:,.1f} cm3 of solid)")
    print(f"bbox WxDxH : {ext[0]:.1f} x {ext[1]:.1f} x {ext[2]:.1f} mm")
    print(f"triangles  : {len(m.faces):,}")


if __name__ == "__main__":
    mesh = build()
    report(mesh)
    mesh.export("chapel.stl")
    print("wrote chapel.stl")
