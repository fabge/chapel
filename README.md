# Maria Königin des Friedens · Gerchsheim

Open [Walk.html](Walk.html) in a WebGL 2 browser. Hold **W** to walk from the path through the doorway. Drag to look around, use **A/S/D** to move left, back and right, or use the on-screen arrows. **Approach** and **Inside** reset the view. The file works offline.

[Blender scene](chapel.blend) · [Approach](approach.png) · [Interior](interior.png) · [Print model](chapel.stl) · [Photo comparison](compare.png)

In Blender 4.5, press Space to play the camera path at 24 fps. Use rendered shading to see the packed artwork and lighting. The browser shares the geometry and uses real-time lighting with simplified collision boundaries.

## Reconstruction

Drawings 3 and 4 in the supplied Gerchsheim collection show a 9 m span across flats, 60 cm masonry, six tall windows and a solid altar wall. The portal and roof follow the built chapel in photos 24, 32–35 and the [side view](photos/04_side_daylight_BEST.png). Heights, furnishings, grounds and the position of the forecourt cross are estimates. The [municipal history](https://www.grossrinderfeld.de/gemeinde-und-teilorte/geschichte-und-teilorte/gerchsheim) describes the building and dedication.

The numbered JPEGs in `textures/` are crops or reductions of the corresponding supplied photographs of saints, memorial tablets, the Marian painting, glass and masonry. They are embedded in both walkthrough files. Check permission before redistributing the imagery.

## Printing

Print the solid model upright on its flat base. At 160 mm tall the footprint is about 84 × 84 mm. Check the fine roof seams, cross arms and recessed lintel in your slicer. The build checks that the exported STL reloads as one connected closed volume. Physical printability depends on your printer and settings.

## Rebuild

Use Python 3.11 for Blender 4.5 and Node 22 for the offline viewer. For the STL and print previews alone, install `requirements.txt` and run the first three Python scripts.

```sh
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements-blender.txt
python build_chapel.py
python preview.py
python compare.py 6 -67
python walkthrough.py
npm ci
npm run build
```

`build_chapel.py` defines the architecture in decimetres. `walkthrough.py` builds the open interior, saves the packed Blender file, renders both PNGs and writes the local scene data for the browser build.
