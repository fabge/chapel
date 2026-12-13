import { build } from "esbuild";
import { writeFileSync } from "node:fs";
const result = await build({
  entryPoints: ["viewer.js"],
  bundle: true,
  minify: true,
  write: false,
});
writeFileSync(
  "Walk.html",
  `<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Gerchsheim · Maria Königin des Friedens</title>
<style>body{margin:0;color:white;font:15px system-ui;touch-action:none;user-select:none}nav,aside{position:fixed;left:50%;transform:translateX(-50%);white-space:nowrap;background:#192627dd;padding:8px;border-radius:12px}nav{bottom:18px}aside{top:18px}button{color:white;background:#ffffff20;border:none;padding:10px 15px;border-radius:7px;cursor:pointer;font:inherit}button:hover{background:#ffffff44}@media(max-width:520px){button{padding:9px 5px}nav,aside{font-size:13px}}@media(min-width:900px){nav{left:auto;right:18px;transform:none}aside{left:18px;transform:none}}</style>
<aside><button id="outside">Approach</button> <button id="court">Cross</button> <button id="aisle">Inside</button> <button id="ceiling">Ceiling</button> <button id="review">Review</button></aside><output style="position:fixed;bottom:85px;left:5%;max-width:85%;background:#162626ed;padding:10px;border-radius:8px" hidden></output>
<nav>Drag to look · WASD &nbsp; <button data-key="KeyA">←</button> <button data-key="KeyW">↑</button> <button data-key="KeyS">↓</button> <button data-key="KeyD">→</button></nav>
<script>${result.outputFiles[0].text.replace(/[ \t]+$/gm, "")}</script>\n`,
);
