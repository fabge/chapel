import { chromium } from "playwright-core";
import { readFileSync, writeFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const browser = await chromium.launch({
  channel: "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage();
  await page.goto(pathToFileURL("Walk.html").href);
  await page.waitForFunction(() => window.loaded);
  await page.addStyleTag({ content: "aside,nav,details{display:none}" });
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
  writeFileSync("review/times.json", JSON.stringify(times));
} finally {
  await browser.close();
}
