import { build } from "esbuild";
import { writeFileSync } from "node:fs";
const result = await build({
  entryPoints: ["viewer.js"],
  bundle: true,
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
  `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Gerchsheim · Maria Königin des Friedens</title>
<style>body{margin:0;color:white;font:15px system-ui;touch-action:none;user-select:none}nav,aside{position:fixed;left:50%;transform:translateX(-50%);white-space:nowrap;background:#192627dd;padding:8px;border-radius:12px}nav{bottom:18px}aside{top:18px}button{color:white;background:#ffffff20;border:none;padding:10px 15px;border-radius:7px;cursor:pointer;font:inherit}nav,nav button{-webkit-user-select:none;user-select:none;-webkit-touch-callout:none;touch-action:none}nav button:active{background:#ffffff55}nav svg{pointer-events:none;vertical-align:middle}button:hover{background:#ffffff44}@media(max-width:520px){button{padding:9px 5px}nav,aside{font-size:13px}}@media(min-width:900px){nav{left:auto;right:18px;transform:none}aside{left:18px;transform:none}}</style>
<aside><button id="outside">Approach</button> <button id="court">Cross</button> <button id="aisle">Inside</button> <button id="ceiling">Ceiling</button> <button id="review" hidden>Review</button></aside><output style="position:fixed;bottom:85px;left:5%;max-width:85%;background:#162626ed;padding:10px;border-radius:8px" hidden></output>
<nav>Drag to look · WASD &nbsp; ${arrows}</nav>
<script>${result.outputFiles[0].text.replace(/[ \t]+$/gm, "")}</script>\n`,
);
