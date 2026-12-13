import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const browser = await chromium.launch({
  channel: "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(pathToFileURL("Walk.html").href);
  await page.waitForFunction(() => window.loaded);
  await page.click("#aisle");
  await page.evaluate(() => new Promise(requestAnimationFrame));
  await page.keyboard.press("r");
  page.once("dialog", (dialog) => dialog.accept("Check altar"));
  const download = page.waitForEvent("download");
  await page.mouse.click(640, 320);
  const raw = readFileSync(await (await download).path(), "utf8");
  const note = JSON.parse(raw);
  assert.equal(note.note, "Check altar");
  assert.equal(note.material, "Painting 17");
  assert.ok(note.screenshot.startsWith("data:image/jpeg;base64,"));
  await page.click("#outside");
  await page.evaluate((raw) => {
    const dataTransfer = new DataTransfer();
    dataTransfer.items.add(new File([raw], "saved.json"));
    window.dispatchEvent(new DragEvent("drop", { dataTransfer }));
  }, raw);
  await page.waitForSelector("output:visible");
  assert.match(await page.locator("output").innerText(), /Check altar/);
  await page.keyboard.down("b");
  await page.waitForSelector("img:visible");
  await page.keyboard.up("b");
  await page.keyboard.press("Escape");
  await page.waitForSelector("output", { state: "hidden" });
  await page.addStyleTag({ content: "aside,nav{display:none}" });
  const times = {};
  for (const [name, v] of Object.entries(
    JSON.parse(readFileSync("review/cameras.json")),
  )) {
    await page.setViewportSize({ width: v.size[0], height: v.size[1] });
    times[name] = await page.evaluate(async (v) => {
      window.showCamera(v);
      const tick = () => new Promise(requestAnimationFrame);
      await tick();
      const start = performance.now();
      for (let i = 0; i < 5; i++) await tick();
      return Math.round((performance.now() - start) / 5);
    }, v);
    await page.screenshot({ path: "review/" + name + "-Browser.png" });
  }
  assert.deepEqual(errors, []);
  writeFileSync("review/times.json", JSON.stringify(times));
} finally {
  await browser.close();
}
