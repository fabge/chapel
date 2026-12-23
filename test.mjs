import assert from "node:assert/strict";
import { chromium } from "playwright-core";
import { readFileSync } from "node:fs";
import { pathToFileURL } from "node:url";
const browser = await chromium.launch({
  channel: "chrome",
  args: ["--enable-unsafe-swiftshader"],
});
try {
  const page = await browser.newPage({
    hasTouch: true,
    viewport: { width: 1280, height: 720 },
  });
  const errors = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text().slice(0, 800));
  });
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto(pathToFileURL("Walk.html").href);
  await page.waitForFunction(() => window.loaded);
  assert.equal(await page.locator("#loading").count(), 0);
  await page.getByText("Map credits").click();
  assert.ok(await page.getByText("dl-de/by-2-0").isVisible());
  await page.getByText("Map credits").click();
  const input = await page.context().newCDPSession(page);
  const forward = page.getByRole("button", { name: "Forward" });
  const { x, y, width, height } = await forward.boundingBox();
  const touchPoints = [{ x: x + width / 2, y: y + height / 2 }];
  const frame = () =>
    page.screenshot({ clip: { x: 400, y: 140, width: 480, height: 360 } });
  await page.waitForTimeout(300);
  const first = await frame();
  await page.evaluate(() => dispatchEvent(new Event("resize")));
  await page.waitForTimeout(300);
  assert.ok(
    first.equals(await frame()),
    "The first view should be complete without moving",
  );
  for (const type of ["touchEnd", "touchCancel"]) {
    const before = await frame();
    await input.send("Input.dispatchTouchEvent", {
      type: "touchStart",
      touchPoints,
    });
    await page.waitForTimeout(1400);
    assert.equal(await page.evaluate(() => getSelection().toString()), "");
    await input.send("Input.dispatchTouchEvent", { type, touchPoints: [] });
    await page.waitForTimeout(200);
    const stopped = await frame();
    assert.ok(
      !stopped.equals(before),
      "Holding Forward should move the camera",
    );
    await page.waitForTimeout(250);
    assert.ok(stopped.equals(await frame()), type + " should stop movement");
  }
  await page.click("#aisle");
  const initial = await frame();
  await input.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: 640, y: 360 }],
  });
  await input.send("Input.dispatchTouchEvent", {
    type: "touchMove",
    touchPoints: [{ x: 740, y: 420 }],
  });
  await input.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  const panned = await frame();
  assert.ok(!panned.equals(initial), "A swipe should pan");
  await page.click("#aisle");
  await page.mouse.click(640, 360);
  await page.waitForFunction(() => document.pointerLockElement);
  await page.mouse.move(740, 360);
  assert.ok(
    !initial.equals(await frame()),
    "The locked mouse should turn the view without a button",
  );
  await page.evaluate(() => document.exitPointerLock());
  await page.waitForFunction(() => !document.pointerLockElement);
  const released = await frame();
  await page.mouse.move(540, 300);
  assert.ok(
    released.equals(await frame()),
    "The free mouse should leave the view alone",
  );
  await page.click("#aisle");
  await page.evaluate(() => new Promise(requestAnimationFrame));
  const walking = await frame();
  await page.keyboard.press("f");
  const altitude = async () =>
    parseFloat(await page.locator("#height").innerText());
  await page.waitForFunction(
    () => parseFloat(document.querySelector("#height").innerText) > 20,
  );
  const startHeight = await altitude();
  const aerial = await frame();
  assert.ok(!walking.equals(aerial));
  await page.keyboard.down("Space");
  await page.waitForTimeout(500);
  await page.keyboard.up("Space");
  const raised = await altitude();
  assert.ok(raised > startHeight);
  await page.keyboard.down("Shift");
  await page.waitForTimeout(500);
  await page.keyboard.up("Shift");
  assert.ok((await altitude()) < raised);
  await page.keyboard.press("Escape");
  assert.ok(
    walking.equals(await frame()),
    "Escape should restore the walking camera",
  );
  await page.tap("#flight");
  const rise = await page.getByRole("button", { name: "Rise" }).boundingBox();
  await input.send("Input.dispatchTouchEvent", {
    type: "touchStart",
    touchPoints: [{ x: rise.x + 10, y: rise.y + 10 }],
  });
  await page.waitForTimeout(500);
  await input.send("Input.dispatchTouchEvent", {
    type: "touchEnd",
    touchPoints: [],
  });
  assert.ok((await altitude()) > startHeight);
  await page.tap("#flight");
  assert.ok(
    walking.equals(await frame()),
    "Walk should restore the walking camera",
  );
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
  assert.deepEqual(errors, []);
  const unsupported = await browser.newPage();
  await unsupported.addInitScript(() => {
    HTMLCanvasElement.prototype.getContext = () => null;
  });
  await unsupported.goto(pathToFileURL("Walk.html").href);
  await unsupported.getByText("could not start").waitFor();
} finally {
  await browser.close();
}
