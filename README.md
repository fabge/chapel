# Chapel "Maria Königin des Friedens", Gerchsheim (97950) — 3D print model

A **parametric reconstruction** of the chapel's form, not a photogrammetric scan.
True photogrammetry needs ~30–100 overlapping photos shot in a ring + a reconstruction
pipeline (Meshroom / RealityCapture / COLMAP); from a couple of photos that isn't
possible. Instead this rebuilds the geometry by hand from the photos — which for a
symmetric baroque octagon actually gives a cleaner, watertight, print-ready mesh.

Built 1925–27, octagonal ("Oktogon"), with a bulbous copper "welsche Haube" dome,
a louvered lantern and a ball+cross finial. Modeled from photos (Wikipedia + Street View).

## Files
- `chapel.stl`     — the printable mesh (watertight, ~8k triangles, 82×82×160 mm)
- `build_chapel.py`— the parametric model. Edit the `PARAMETERS` block, re-run.
- `preview.py`     — renders `preview.png` + `turntable.png`
- `.venv/`         — Python env (trimesh + manifold3d + scipy + matplotlib)

## Regenerate / tweak
```bash
cd chapel && . .venv/bin/activate
python build_chapel.py && python preview.py
```
Useful knobs in `build_chapel.py`:
- `TARGET_HEIGHT_MM` — total print height (default 160 mm)
- `INCLUDE_FINIAL`   — set False to drop the fragile spike+cross
- dome/lantern profiles, window size, etc.

## Printing
- Default size: **82 × 82 × 160 mm** (proportions fitted to photo 04). Watertight, so any slicer (Cura, Bambu, Prusa,
  Lychee) can slice it directly; set the infill you like — it's a solid mesh.
- **Orientation:** flat octagon base on the bed, dome up.
- **Supports:** recommended for the underside of the dome's bulge and the lantern
  overhang. Resin gives the crispest result; FDM works with supports.
- **The finial (spike + ball + cross) is thin and fragile.** Options:
  - print as-is with supports (the spike tip is ~1 mm and the cross arms ~1.5 mm at 160 mm
    scale — resin handles this; FDM is marginal), or
  - scale the whole model up, or
  - set `INCLUDE_FINIAL = False` and glue on a wire/printed cross afterwards.

## What's modeled vs. simplified
- Modeled: octagonal drum + plinth, 7 capsule (stadium) windows with raised stone
  surrounds, framed rectangular door, bulbous overhanging dome, louvered octagonal
  lantern, onion cap, pole + ball + cross.
- Windows/door are **blind recesses** (niches), not see-through, so the print stays a
  solid watertight shell. The crucifix that hangs on the wall by the door in some photos
  is a separate sculpture and is omitted.
- Proportions are eyeballed from photos (no measured survey). The biggest unknown is the
  real-world overall size; if you ever get a tape measurement of the octagon width and
  the wall/dome heights, plug them into the `Z_*` / `R_BODY` values for an exact match.
