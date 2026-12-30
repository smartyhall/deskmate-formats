"use strict";
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const { chromium, firefox, webkit } = require("playwright");
const { serve } = require("../../lib/serve.cjs");

const ROOT = path.resolve(__dirname, "../../..");
const SITE_DIR = path.join(ROOT, "website", "_site");
const MANIFEST_PATH = path.join(ROOT, "website", "reference-images.json");
const PAGE_MAP_PATH = path.join(ROOT, "docs", "site", "page-map.json");
const ENGINES = { chromium, firefox, webkit };
const ENGINE_NAMES = ["chromium", "firefox", "webkit"];
const VIEWPORTS = [
  { name: "desktop", width: 1280, height: 900, deviceScaleFactor: 1 },
  { name: "mobile", width: 390, height: 844, deviceScaleFactor: 3 },
];
const SMOOTH_ORIGINS = new Set([
  "historical-advertising-excerpt",
  "synthetic-project-illustration",
  "publisher-distributed-illustration",
]);
const CASES = [
  { route: "/", ids: ["ui.desktop.launcher"] },
  {
    route: "/installation/evolution-atlas/",
    ids: [
      "ui.evolution.pdm2-desktop",
      "ui.evolution.hx-calendar",
      "ui.evolution.ex-desktop-late",
      "ui.evolution.orig-menu",
      "ui.evolution.hx-rom-initial",
      "ui.evolution.ii3000-menu",
      "ui.evolution.ii3000-calendar-atlas",
      "ui.evolution.300-desktop",
    ],
  },
  {
    route: "/installation/deskmate-305/",
    ids: ["ui.installation-305.destination", "ui.installation-305.printer"],
  },
  {
    route: "/installation/deskmate-303/",
    ids: ["ui.installation-303.installer-banner", "ui.installation-303.installer-reset"],
  },
  {
    route: "/history/chronology/",
    ids: [
      "history.hx-1988-offer",
      "history.software-listing-1988",
      "history.sl-rom-ad-1988",
    ],
  },
  { route: "/research/print-companion/", ids: ["ui.print-companion.lab-moon-card"] },
  {
    route: "/applications/profiles/first-publisher/",
    ids: ["ui.first-publisher.overview"],
  },
  {
    route: "/applications/application-library/first-publisher/",
    ids: ["ui.first-publisher.reopened"],
  },
  {
    route: "/applications/profiles/quicken-release-3/",
    ids: ["ui.quicken3.overview"],
  },
  {
    route: "/applications/application-library/quicken-release-3/",
    ids: ["ui.quicken3.write-check"],
  },
  {
    route: "/installation/deskmate-305-ninedisk/",
    ids: ["ui.release-atlas-305ninedisk.banner"],
  },
  {
    route: "/applications/application-library/print-magic/",
    ids: ["ui.print-magic.text-card"],
  },
  {
    route: "/research/filer-index-reconstruction/",
    ids: ["ui.filer.fr01e-find-ge"],
  },
];

const THIRD_PARTY_NOTICE = "Third-party historical material; publisher rights retained";
const INTERNAL_BOILERPLATE = /operator's 2026-11-21|documentary-image authorization|rights retained|Documentary capture of original software|publisher interface rights/i;

function assertCreditPolicy(caption, item, label) {
  assert.equal(caption.includes(item.rights_note), false,
    label + ": internal manifest rights note is not exposed");
  if (item.origin === "historical-advertising-excerpt") {
    assert.ok(caption.includes(item.attribution), label + ": attribution preserved");
    assert.ok(caption.includes(item.provenance), label + ": provenance preserved");
    assert.ok(caption.includes(item.publisher), label + ": publisher preserved");
    assert.ok(caption.includes(THIRD_PARTY_NOTICE), label + ": required third-party notice");
    assert.doesNotMatch(caption, /2026-11-27 authorization|Limited attributed excerpt/i,
      label + ": operator authorization wording is not exposed");
  } else {
    assert.doesNotMatch(caption, INTERNAL_BOILERPLATE,
      label + ": no routine authorization or vendor-rights boilerplate");
  }
}

function closeEnough(actual, expected, tolerance = 0.02) {
  return Math.abs(actual - expected) <= tolerance * expected;
}
function numericRatio(value) {
  const match = /^([1-9]\d*):([1-9]\d*)$/.exec(value || "");
  return match ? Number(match[1]) / Number(match[2]) : null;
}
function expectedDisplayRatio(item) {
  if (item.display_aspect_ratio && item.display_aspect_ratio !== "intrinsic") {
    const ratio = numericRatio(item.display_aspect_ratio);
    assert.ok(ratio, "invalid display ratio metadata for " + item.id);
    return ratio;
  }
  return item.width / item.height;
}
function expectedSmooth(item) {
  return SMOOTH_ORIGINS.has(item.origin);
}
function selectorFor(id) {
  return 'figure[data-figure-id="' + id + '"]';
}

async function waitForImage(page, selector) {
  await page.locator(selector).scrollIntoViewIfNeeded();
  await page.waitForFunction((target) => {
    const image = document.querySelector(target);
    return Boolean(image && image.complete && image.naturalWidth > 0);
  }, selector + " img", { timeout: 10000 });
}

function verifyEmbedded(observation, item, viewport, route) {
  const label = `${item.id} embedded (${viewport.name} ${route})`;
  assert.equal(observation.naturalWidth, item.width, label + ": natural width");
  assert.equal(observation.naturalHeight, item.height, label + ": natural height");
  assert.equal(observation.attrWidth, item.width, label + ": width attribute");
  assert.equal(observation.attrHeight, item.height, label + ": height attribute");
  const expectedRatio = expectedDisplayRatio(item);
  const actualRatio = observation.width / observation.height;
  assert.ok(closeEnough(actualRatio, expectedRatio),
    `${label}: displayed ratio ${actualRatio.toFixed(4)} != ${expectedRatio.toFixed(4)}`);
  assert.ok(observation.width > 0 && observation.height > 0, label + ": image has size");
  assert.ok(observation.left >= -0.5, label + ": image starts inside the viewport");
  assert.ok(observation.right <= viewport.width + 0.5,
    `${label}: image right ${observation.right} fits viewport ${viewport.width}`);
  assert.ok(observation.scrollWidth <= viewport.width + 1,
    `${label}: page has no horizontal overflow`);
  assert.notEqual(observation.objectFit, "cover", label + ": image is not cropped");
  if (expectedSmooth(item)) {
    assert.notEqual(observation.imageRendering, "pixelated",
      label + ": historical/illustration rendering is not pixelated");
  } else {
    assert.equal(observation.imageRendering, "pixelated",
      label + ": screenshot rendering is crisp");
  }
  if (route === "/") {
    assert.ok(observation.caption.includes("Original DeskMate 3.05 desktop"),
      label + ": homepage caption preserved");
  } else {
    assert.ok(observation.caption.includes(item.caption), label + ": caption preserved");
  }
  assertCreditPolicy(observation.caption, item, label);
  assert.ok(new URL(observation.triggerHref).pathname.endsWith(observation.original),
    label + ": trigger keeps original link");
  assert.ok(observation.triggerLabel.includes("image viewer"),
    label + ": trigger announces the viewer");
}

function verifyExpanded(observation, item, originalHash, viewport, route) {
  const label = `${item.id} expanded (${viewport.name} ${route})`;
  assert.equal(observation.open, true, label + ": dialog is open");
  assert.ok(observation.dialogLeft >= -0.5 && observation.dialogTop >= -0.5,
    label + ": dialog stays inside the viewport origin");
  assert.ok(observation.dialogRight <= viewport.width + 0.5,
    `${label}: dialog right ${observation.dialogRight} fits ${viewport.width}`);
  assert.ok(observation.dialogBottom <= viewport.height + 0.5,
    `${label}: dialog bottom ${observation.dialogBottom} fits ${viewport.height}`);
  const expectedRatio = expectedDisplayRatio(item);
  const actualRatio = observation.width / observation.height;
  assert.ok(closeEnough(actualRatio, expectedRatio),
    `${label}: displayed ratio ${actualRatio.toFixed(4)} != ${expectedRatio.toFixed(4)}`);
  assert.equal(observation.naturalWidth, item.width, label + ": original width");
  assert.equal(observation.naturalHeight, item.height, label + ": original height");
  assert.ok(observation.width > 0 && observation.height > 0, label + ": viewer image has size");
  assert.ok(observation.left >= -0.5 && observation.top >= -0.5,
    label + ": viewer image starts inside the viewport");
  assert.ok(observation.right <= viewport.width + 0.5,
    `${label}: viewer image right ${observation.right} fits ${viewport.width}`);
  assert.ok(observation.bottom <= viewport.height + 0.5,
    `${label}: viewer image bottom ${observation.bottom} fits ${viewport.height}`);
  assert.ok(observation.width <= observation.stageWidth + 0.5,
    label + ": viewer image fits the stage width");
  assert.ok(observation.height <= observation.stageHeight + 0.5,
    label + ": viewer image fits the stage height");
  assert.notEqual(observation.objectFit, "cover", label + ": viewer image is not cropped");
  if (expectedSmooth(item)) {
    assert.notEqual(observation.imageRendering, "pixelated",
      label + ": viewer keeps smooth historical rendering");
  } else {
    assert.equal(observation.imageRendering, "pixelated",
      label + ": viewer keeps crisp pixels");
  }
  assert.equal(observation.originalHref, observation.triggerHref,
    label + ": original link points at the original PNG");
  assert.ok(observation.originalText.includes(`${item.width} × ${item.height} pixels`),
    label + ": original link names the stored dimensions");
  assert.equal(observation.downloadHref, observation.triggerHref,
    label + ": download link points at the original PNG");
  assert.equal(observation.downloadName, path.basename(item.path),
    label + ": download suggests the original filename");
  assert.equal(originalHash, item.sha256, label + ": original PNG bytes keep their hash");
  if (route === "/") {
    assert.ok(observation.caption.includes("Original DeskMate 3.05 desktop"),
      label + ": viewer homepage caption preserved");
  } else {
    assert.ok(observation.caption.includes(item.caption), label + ": viewer caption preserved");
  }
  assertCreditPolicy(observation.caption, item, label);
  if (item.origin === "historical-advertising-excerpt") {
    assert.ok(observation.captionLinks.includes(item.source_url),
      label + ": viewer keeps the original source link");
  }
  assert.ok(observation.meta.includes(`Original PNG: ${item.width} × ${item.height} pixels`),
    label + ": viewer records stored dimensions");
  if (item.display_aspect_ratio && item.display_aspect_ratio !== "intrinsic") {
    assert.ok(observation.meta.includes(`historical display proportions ${item.display_aspect_ratio}`),
      label + ": viewer states the historical display proportions");
  } else {
    assert.ok(observation.meta.includes("natural proportions"),
      label + ": viewer states natural proportions");
  }
  assert.ok(observation.activeInside, label + ": focus enters the dialog");
}

async function embeddedObservation(page, id) {
  const selector = selectorFor(id);
  await waitForImage(page, selector);
  return page.evaluate((target) => {
    const figure = document.querySelector(target);
    const image = figure.querySelector("img");
    const trigger = figure.querySelector("a[data-figure-viewer]");
    const rect = image.getBoundingClientRect();
    const style = getComputedStyle(image);
    return {
      naturalWidth: image.naturalWidth,
      naturalHeight: image.naturalHeight,
      attrWidth: Number(image.getAttribute("width")),
      attrHeight: Number(image.getAttribute("height")),
      left: rect.left,
      right: rect.right,
      top: rect.top,
      bottom: rect.bottom,
      width: rect.width,
      height: rect.height,
      objectFit: style.objectFit,
      imageRendering: style.imageRendering,
      caption: figure.querySelector("figcaption").textContent,
      triggerHref: trigger.href,
      original: trigger.dataset.original,
      triggerLabel: trigger.getAttribute("aria-label") || "",
      scrollWidth: document.documentElement.scrollWidth,
    };
  }, selector);
}

async function expandedObservation(page) {
  return page.evaluate(() => {
    const dialog = document.getElementById("figure-viewer");
    const stage = dialog.querySelector(".figure-viewer-stage");
    const image = dialog.querySelector(".figure-viewer-image");
    const original = dialog.querySelector(".figure-viewer-original");
    const download = dialog.querySelector(".figure-viewer-download");
    const dialogRect = dialog.getBoundingClientRect();
    const stageRect = stage.getBoundingClientRect();
    const imageRect = image.getBoundingClientRect();
    const style = getComputedStyle(image);
    const caption = dialog.querySelector(".figure-viewer-caption");
    return {
      open: dialog.open,
      dialogLeft: dialogRect.left,
      dialogTop: dialogRect.top,
      dialogRight: dialogRect.right,
      dialogBottom: dialogRect.bottom,
      stageWidth: stageRect.width,
      stageHeight: stageRect.height,
      left: imageRect.left,
      top: imageRect.top,
      right: imageRect.right,
      bottom: imageRect.bottom,
      width: imageRect.width,
      height: imageRect.height,
      naturalWidth: image.naturalWidth,
      naturalHeight: image.naturalHeight,
      objectFit: style.objectFit,
      imageRendering: style.imageRendering,
      originalHref: original.href,
      originalText: original.textContent,
      downloadHref: download.href,
      downloadName: download.getAttribute("download"),
      caption: caption.textContent,
      captionLinks: [...caption.querySelectorAll("a")].map((link) => link.href),
      meta: dialog.querySelector(".figure-viewer-meta").textContent,
      activeInside: dialog.contains(document.activeElement),
    };
  });
}

async function openAndCheckFigure(page, item, trigger, options) {
  const { viewport, route, originalHashes } = options;
  const embedded = await embeddedObservation(page, item.id);
  verifyEmbedded(embedded, item, viewport, route);

  if (options.keyboardOpen) {
    await trigger.focus();
    await page.keyboard.press("Enter");
  } else {
    await trigger.click();
  }
  await page.waitForFunction(() => {
    const dialog = document.getElementById("figure-viewer");
    if (!dialog || !dialog.open) return false;
    const image = dialog.querySelector(".figure-viewer-image");
    return Boolean(image && image.complete && image.naturalWidth > 0);
  }, null, { timeout: 10000 });

  const expanded = await expandedObservation(page);
  expanded.triggerHref = embedded.triggerHref;
  if (!originalHashes.has(embedded.triggerHref)) {
    const response = await fetch(embedded.triggerHref);
    assert.equal(response.status, 200, item.id + ": original PNG responds");
    const bytes = Buffer.from(await response.arrayBuffer());
    originalHashes.set(embedded.triggerHref,
      crypto.createHash("sha256").update(bytes).digest("hex"));
  }
  verifyExpanded(expanded, item, originalHashes.get(embedded.triggerHref), viewport, route);

  if (options.testDownload) {
    const [download] = await Promise.all([
      page.waitForEvent("download"),
      page.locator("#figure-viewer .figure-viewer-download").click(),
    ]);
    assert.equal(download.suggestedFilename(), path.basename(item.path),
      item.id + ": downloaded filename");
    const filePath = await download.path();
    const bytes = fs.readFileSync(filePath);
    assert.equal(crypto.createHash("sha256").update(bytes).digest("hex"), item.sha256,
      item.id + ": downloaded PNG matches the unmodified original");
  }

  if (options.keyboardOpen) {
    await page.locator("#figure-viewer .figure-viewer-close").click();
  } else {
    await page.keyboard.press("Escape");
  }
  await page.waitForFunction(() => {
    const dialog = document.getElementById("figure-viewer");
    return dialog && !dialog.open;
  });
  await page.waitForFunction((selector) => {
    const trigger = document.querySelector(selector + " a[data-figure-viewer]");
    return Boolean(trigger && document.activeElement === trigger);
  }, selectorFor(item.id), { timeout: 5000 });
}

test("documentary figures keep intended proportions in embedded and expanded views",
  { timeout: 300000 }, async (t) => {
    assert.ok(fs.existsSync(SITE_DIR), "Build website/_site before the browser test");
    const manifest = JSON.parse(fs.readFileSync(MANIFEST_PATH, "utf8"));
    const items = new Map(manifest.images.map((image) => [image.id, image]));
    const pageMap = JSON.parse(fs.readFileSync(PAGE_MAP_PATH, "utf8"));
    const routeById = new Map(pageMap.pages.map((entry) => [entry.id, "/" + entry.slug + "/"]));
    for (const pageCase of CASES) {
      for (const id of pageCase.ids) {
        const item = items.get(id);
        assert.ok(item, "unknown test image " + id);
        if (pageCase.route !== "/") {
          assert.equal(routeById.get(item.page_id), pageCase.route,
            id + " belongs on " + routeById.get(item.page_id));
        }
      }
    }

    const server = await serve(SITE_DIR);
    const originalHashes = new Map();
    try {
      for (const engineName of ENGINE_NAMES) {
        await t.test(engineName, async () => {
          const browser = await ENGINES[engineName].launch();
          try {
            for (const viewport of VIEWPORTS) {
              const context = await browser.newContext({
                viewport: { width: viewport.width, height: viewport.height },
                deviceScaleFactor: viewport.deviceScaleFactor,
                acceptDownloads: true,
              });
              const page = await context.newPage();
              const errors = [];
              page.on("pageerror", (error) => errors.push(String(error.message || error)));
              for (const pageCase of CASES) {
                await page.goto(server.url + pageCase.route, { waitUntil: "load" });
                for (let index = 0; index < pageCase.ids.length; index += 1) {
                  const id = pageCase.ids[index];
                  const item = items.get(id);
                  const trigger = page.locator(selectorFor(id) + " a[data-figure-viewer]");
                  assert.equal(await trigger.count(), 1,
                    `${id} appears once on ${pageCase.route}`);
                  await openAndCheckFigure(page, item, trigger, {
                    viewport,
                    route: pageCase.route,
                    originalHashes,
                    keyboardOpen: pageCase.route === "/" && index === 0,
                    testDownload: engineName === "chromium" &&
                      viewport.name === "desktop" && pageCase.route === "/" && index === 0,
                  });
                }
              }
              assert.deepEqual(errors, [],
                `${engineName} ${viewport.name}: no page errors`);
              await context.close();
            }
          } finally {
            await browser.close();
          }
        });
      }
    } finally {
      await server.close();
    }
  });
