import { build } from "esbuild";
import { gzipSync } from "node:zlib";
import { readFileSync, writeFileSync } from "node:fs";
const result = await build({
  entryPoints: ["viewer.js"],
  bundle: true,
  format: "esm",
  plugins: [
    {
      name: "scene",
      setup(builder) {
        builder.onLoad({ filter: /scene\.json$/ }, ({ path }) => ({
          contents: gzipSync(readFileSync(path), { level: 9 }),
          loader: "binary",
        }));
      },
    },
  ],
  minify: true,
  write: false,
});
const arrows = [
  ["A", "Left", -90],
  ["W", "Forward", 0],
  ["S", "Backward", 180],
  ["D", "Right", 90],
]
  .map(
    ([key, label, angle]) =>
      `<button data-key="Key${key}" aria-label="${label}"><svg aria-hidden="true" width="18" height="18" viewBox="0 0 20 20"><path transform="rotate(${angle} 10 10)" d="M10 17V3M4 9l6-6 6 6" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></svg></button>`,
  )
  .join(" ");
writeFileSync(
  "Walk.html",
  `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><link rel="icon" href="favicon.ico" sizes="16x16 32x32 48x48 64x64">
<link rel="apple-touch-icon" sizes="180x180" href="apple-touch-icon.png">
<meta name="apple-mobile-web-app-title" content="Gerchsheim">
<title>Gerchsheim · Maria Königin des Friedens</title>
<style>body:not(.steering) .steer,.steering .free{display:none}@media(pointer:coarse){.free{display:none}}@media not (pointer:coarse){.touch{display:none}}body{margin:0;color:white;font:15px system-ui;touch-action:none;user-select:none}nav,aside{position:fixed;left:50%;transform:translateX(-50%);white-space:nowrap;background:#192627dd;padding:8px;border-radius:12px}nav{bottom:18px}aside{top:18px}button{color:white;background:#ffffff20;border:none;padding:10px 15px;border-radius:7px;cursor:pointer;font:inherit}nav,nav button{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;touch-action:none}nav button:active{background:#ffffff55}@media(pointer:coarse){.keys{display:none}}nav svg{pointer-events:none;vertical-align:middle}button:hover{background:#ffffff44}@media(max-width:520px){button{padding:9px 5px}nav,aside{font-size:13px}}@media(min-width:900px){nav{left:auto;right:18px;transform:none}aside{left:18px;transform:none}}#flight{background:#356956}#flight[aria-pressed=true]{background:#f1ce84;color:#192627}body:not(.flying) .air,.flying .ground{display:none}#height{display:inline-block;min-width:4em;text-align:center;font-variant-numeric:tabular-nums}@media(max-width:750px){.shortcut{display:none}nav button{padding:12px 10px}aside{width:max-content;max-width:92vw;white-space:normal;text-align:center}nav{bottom:max(12px,env(safe-area-inset-bottom))}}@media(max-width:355px){nav button{padding:10px 7px}}details{position:fixed;bottom:18px;left:14px;background:#192627dd;border-radius:14px;font-size:12px;max-width:min(310px,80vw);padding:7px 10px}summary{cursor:pointer}details a{color:#ffe1a9}@media(max-width:899px){details{bottom:calc(86px + env(safe-area-inset-bottom))}}</style>
<details><summary>Map credits</summary>Geobasisdaten © Landesamt für Geoinformation und Landentwicklung Baden-Württemberg (LGL), <a href="https://opengeodata.lgl-bw.de/">Open GeoData</a> · <a href="https://www.govdata.de/dl-de/by-2-0">dl-de/by-2-0</a>. DOP20, DGM1, DOM1 and LoD2 cropped, resampled and adapted to the scene. Wind turbines and station positions © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors. Distant hills: © DLR e.V. 2010–2014 and © Airbus Defence and Space GmbH 2014–2018, provided under COPERNICUS by the European Union and ESA; all rights reserved. Sky and ground materials: <a href="https://polyhaven.com">Poly Haven</a>, CC0.</details>
<aside><button id="outside">Approach</button> <button id="court">Cross</button> <button id="aisle">Inside</button> <button id="ceiling">Ceiling</button> <button id="flight" aria-pressed="false" title="Toggle flight (F)">Fly</button> <button id="review" hidden>Review</button></aside><output style="position:fixed;bottom:85px;left:5%;max-width:85%;background:#162626ed;padding:10px;border-radius:8px" hidden></output>
<nav><span class="ground"><span class="touch">Drag to look</span><span class="free">Click to look around</span><span class="steer">Esc frees the mouse</span><span class="keys"> · WASD</span> &nbsp;</span><span class="air"><span class="shortcut keys">WASD · Space / Shift &nbsp;</span><span id="height"></span></span> ${arrows} <span class="air"><button data-key="Space">Rise</button> <button data-key="ShiftLeft">Lower</button></span></nav>
<div id="loading" role="status" style="position:fixed;inset:0;display:grid;place-content:center;text-align:center;background:#192627;gap:12px"><img width="96" height="96" style="border-radius:22px;margin:auto" src="data:image/png;base64,${readFileSync("apple-touch-icon.png", "base64")}" alt=""><span>Loading Gerchsheim…</span></div>
<script>for(const type of ["error","unhandledrejection"])addEventListener(type,()=>{const message=document.querySelector("#loading span");if(message)message.textContent="The walkthrough could not start. It needs a current browser with WebGL 2."})</script>
<script type="module">${result.outputFiles[0].text.replace(/[ \t]+$/gm, "")}</script>\n`,
);
