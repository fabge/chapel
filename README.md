# Maria Königin des Friedens · Gerchsheim

Open [Walk.html](Walk.html) in a modern browser with WebGL 2 and [gzip stream decompression](https://developer.mozilla.org/en-US/docs/Web/API/DecompressionStream). Hold **W** from **Approach** to follow the path around the cross and through the doorway. Looking around or strafing switches to manual steering. **Cross** places you in the forecourt. Click the scene to look around with the mouse and press **Esc** to free it, or drag on a touch screen. Use **A/S/D** to move left, back and right, or use the on-screen arrows. **Approach** and **Inside** reset the view. **Ceiling** looks up at the eight-bulb brass chandelier. The file works offline.

Choose **Fly** or press **F** for an aerial view. Look around in the same way, use **WASD** or the arrows to move horizontally and hold **Space** to rise or **Shift** to descend. Touch controls include **Rise** and **Lower**. Flight passes through buildings and trees. The height display measures clearance above the terrain. Flight extends 230 m from the chapel. On foot, you can go 140 m in every direction and along all 14 Stations of the Cross to the edge of the village. Press **Esc**, **F** or **Walk** to return to the saved walking view.

[Blender scene](chapel.blend) · [Approach](approach.png) · [Forecourt](forecourt.png) · [Rear garden](grounds.png) · [Interior](interior.png) · [Chandelier](fixture.png) · [Print model](chapel.stl)

In Blender 4.5, press Space to play the camera path at 24 fps. Use rendered shading to see the packed artwork and lighting. The browser shares the geometry and uses real-time lighting with simplified collision boundaries.

## Publishing

`make publish` runs `make test`, which checks the walkthrough's controls in headless Chrome, and publishes the local Walk.html as index.html on the dedicated GitHub Pages branch alongside its CNAME, favicon and Safari home screen icon. Run `python icons.py` to regenerate the icons from chapel.blend. The [public walkthrough](https://gerchsheim.fabiangeiger.com/) has walking controls. Review is available when you open Walk.html locally. Commits on main do not deploy.

## Review

Press **R** or choose **Review** in Walk.html, click a detail and enter a note. The downloaded JSON contains the screenshot, camera, selected material, 3D point and note. Drop it into Walk.html to return to the marked spot. Hold **B** to compare the saved screenshot. Press **Esc** to resume walking from that position.

Run `make evaluate` with Chrome installed and open `review/index.html`. The dashboard compares the built Walk.html and chapel.blend with photos 26, 32, 16 and 19. Select a detail or drag across the image to split the view. Set `CHAPEL_PHOTOS` to override the default collection in `~/Downloads/Stationsweg, Kapelle Gerchsheim`. The report and original photo previews stay local.

`make accept` records the current captures as the local baseline for subsequent evaluations with matching cameras. Camera RMS measures the fit to manually chosen landmarks in pixels at the preview resolution. The RGB and edge scores are mean absolute differences on a 0–255 scale over the chapel and cross. Lighting, framing, open doors and foliage in front of the building affect these scores. Frame timing is a short sampling of headless Chrome.

## Reconstruction

Drawings 3 and 4 in the supplied Gerchsheim collection show a 9 m span across flats, 60 cm masonry, six tall windows and a solid altar wall. The portal and roof follow the built chapel in photos 24, 32–35. Photos 20, 26, 32 and 37 place the cross on the centerline of the paved path between the benches. The two trees flank the cross just inside the front hedge. Their positions and the distances to the hedge are estimated from the photos. The figure on the cross is a shallow relief textured from photo 37. The [municipal history](https://www.grossrinderfeld.de/gemeinde-und-teilorte/geschichte-und-teilorte/gerchsheim) describes the building and dedication.

The numbered JPEGs, `Corpus.jpg`, `Lace.jpg`, `Carving.jpg` and `Crucifix.jpg` in `textures/` are crops or reductions of the corresponding supplied photographs of saints, memorial tablets, the Marian painting, glass, altar details and masonry. `Stations.jpg` holds the 14 reliefs from photos 41–67, evened out in brightness. Photo 68 gives the shape of their cast iron frames, whose size is estimated. `Plinth.jpg` shows one of their stone blocks in photo 42. According to the plaque in photo 36, the former mayor Adam Fischer (1830–1885) donated the Stations of the Cross. Photos 31 and 35 define the small window above the door. Photos 16 and 19 guide the chandelier and ceiling geometry. The [parish account](https://www.kath-grossrinderfeld.de/kirchen-und-kapellen/gerchsheim-kapelle-maria-koenigin-des-friedens/) identifies the four saints and describes the altar painting. The [municipal Hohenberg plan](https://www.grossrinderfeld.de/fileadmin/Dateien/%C3%96ffentliche_Bekanntmachungen_2024/2024-08-21_BP-Hohenberg-Entwurf-Textliche_Festsetzungen_und_Begr%C3%BCndung.PDF#page=43) gives geographic context for the fields west of the chapel. The named surface maps are generated by `surfaces.py`. They are embedded in both walkthrough files. Check permission before redistributing the imagery.

## Printing

Print the solid model upright on its flat base. At 160 mm tall the footprint is about 84 × 84 mm. Check the fine roof seams, cross arms and recessed lintel in your slicer. The build checks that the exported STL reloads as one connected closed volume. Physical printability depends on your printer and settings.

## Landscape and lighting

Geobasisdaten © Landesamt für Geoinformation und Landentwicklung Baden-Württemberg (LGL), [Open GeoData](https://opengeodata.lgl-bw.de/) · [Datenlizenz Deutschland – Namensnennung – Version 2.0](https://www.govdata.de/dl-de/by-2-0). The scene uses the aerial image, the 1 m terrain and surface models from 2021 and the LoD2 buildings within 1.2 km of the chapel. Tree positions and heights come from the surface model. Roof colors are sampled from the aerial image. Facade colors and windows of the surrounding houses are invented, except for the clubhouse, which follows photos 25 and 32. The immediate foundation is levelled. Wind turbines and the places of the Stations of the Cross along the lane come from [OpenStreetMap](https://www.openstreetmap.org/copyright) (ODbL). The stations stand at the edge of the lane, on the sides that photos 41–68 show. The two behind the village have their hub heights measured in the surface model. Other missing sizes are estimated. The hills up to 10 km away use the [Copernicus DEM](https://registry.opendata.aws/copernicus-dem/) (© DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved).

The sky and the grass, paving, gravel, asphalt and soil textures are adapted from [Poly Haven](https://polyhaven.com) (CC0): Kloofendal 48d Partly Cloudy Puresky, Leafy Grass, Brick Pavement 04, Gravel Floor 02, Asphalt 04 and Brown Mud Dry.

To regenerate the surroundings, download the [DGM1](https://opengeodata.lgl-bw.de/data/dgm/dgm1_32_555_5504_2_bw.zip), [DOM1](https://opengeodata.lgl-bw.de/data/dom1/dom1_32_555_5504_2_bw.zip) and [LoD2](https://opengeodata.lgl-bw.de/data/lod2/LoD2_32_555_5504_2_bw.zip) archives for the tiles `555_5504`, `555_5506`, `557_5504` and `557_5506` into one directory and run `python import_landscape.py <directory>`. The script fetches the aerial image, turbines and distant hills itself.

Cycles renders the daylight, window transmission and warm altar lighting. The browser combines baked interior diffuse light with two panoramic reflection maps and dynamic specular highlights. Surface textures encode height in red and roughness in green. Light positions and material properties are visual estimates.

## Rebuild

Use Python 3.11 for Blender 4.5 and Node 22 for the offline viewer. For the STL and print previews alone, install `requirements.txt` and run the first two Python scripts.

```sh
uv venv --python 3.11
source .venv/bin/activate
uv pip install -r requirements-blender.txt
python build_chapel.py
python preview.py
npm ci
make scene
make evaluate
```

`build_chapel.py` defines the architecture in decimetres. `walkthrough.py` builds the open interior, saves the packed Blender file, renders five PNGs and writes the local scene data. `lighting.py` bakes diffuse lighting for the interior into a second UV set before the browser build.
