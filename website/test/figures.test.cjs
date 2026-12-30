"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {
  readFigures, renderFigureSet, injectFigures, displayFor,
} = require("../lib/figures.cjs");

function oneImage() {
  return {
    id: "ui.calendar.day-view",
    page_id: "formats.calendar",
    section_heading: "Evidence and provenance",
    path: "calendar.png",
    width: 640, height: 480,
    alt: 'Calendar with a yellow "selected" event <test>',
    caption: "Synthetic appointment and controls",
  };
}
function historicalImage() {
  return {
    id: "history.hx-1988-offer",
    page_id: "history.chronology",
    section_heading: "The 1988 HX catalog offer",
    path: "calendar.png",
    width: 742, height: 745,
    origin: "historical-advertising-excerpt",
    source_url: "https://example.org/catalog.pdf#page=9",
    publisher: "Tandy Corporation / Radio Shack",
    publication_title: "1988 Tandy Computer Catalog",
    publication_date: "1988",
    page_reference: "printed p. 9",
    provenance: "Synthetic test provenance",
    attribution: "Tandy Corporation, 1988 catalog, printed p. 9.",
    alt: 'Catalog listing with a "$699" price <test>',
    caption: "The catalog advertised the 1000 HX with Personal DeskMate 2 included.",
    rights_note: "Third-party historical advertising; publisher rights retained.",
  };
}
function withAsset(fn) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "deskmate-figures-"));
  fs.writeFileSync(path.join(dir, "calendar.png"), "test image stub");
  try { fn(dir); } finally { fs.rmSync(dir, {recursive: true, force: true}); }
}

test("manifest reader accepts absent or valid published image manifest", () => {
  assert.ok(Array.isArray(readFigures()));
});

test("figure renderer escapes alt/caption and honors hosting path", () => withAsset((dir) => {
  const image = oneImage();
  const html = renderFigureSet([image], (x) => "/deskmate-formats" + x, dir);
  assert.match(html, /src="\/deskmate-formats\/assets\/reference\/calendar.png"/);
  assert.match(html, /selected&quot; event &lt;test&gt;/);
  assert.match(html, /loading="lazy"/);
  assert.match(html, /width="640" height="480"/);
  assert.doesNotMatch(html, /<test>/);
}));

test("the Fil2dbf evidence figure loads eagerly", () => {
  const figure = readFigures().find((item) => item.id === "ui.historical-utilities.fil2dbf-field-name");
  assert.ok(figure);
  assert.match(renderFigureSet([figure], (url) => url), /loading="eager"/);
});

test("injection follows first explanatory paragraph at matching heading", () => withAsset((dir) => {
  const tokens = [
    {type: "heading_open"},
    {type: "inline", content: "Evidence and provenance"},
    {type: "heading_close"},
    {type: "paragraph_open"},
    {type: "inline", content: "Explains evidence."},
    {type: "paragraph_close"},
  ];
  injectFigures(tokens, "formats.calendar", [oneImage()], (x) => x, dir);
  assert.equal(tokens[6].type, "reference_figure_block");
  assert.match(tokens[6].content, /Synthetic appointment/);
  assert.equal(tokens.length, 7);
}));

test("missing/ambiguous placement is rejected instead of silently dropping images", () => withAsset((dir) => {
  assert.throws(() => injectFigures([], "formats.calendar", [oneImage()], (x) => x, dir),
    /section not found/);
  const tokens = [
    {type:"heading_open"}, {type:"inline", content:"Evidence and provenance"}, {type:"heading_close"},
    {type:"heading_open"}, {type:"inline", content:"Evidence and provenance"}, {type:"heading_close"}
  ];
  assert.throws(() => injectFigures(tokens, "formats.calendar", [oneImage()], (x) => x, dir),
    /Ambiguous/);
}));

test("historical advertising renders attribution, source link and required notice", () => withAsset((dir) => {
  const html = renderFigureSet([historicalImage()], (x) => x, dir);
  assert.match(html, /Tandy Corporation, 1988 catalog, printed p\. 9\./);
  assert.match(html, /aria-label="Open historical excerpt in image viewer: /);
  assert.match(html, /class="reference-figure reference-figure-historical"/);
  assert.match(html, /href="https:\/\/example\.org\/catalog\.pdf#page=9"/);
  assert.match(html, /Source: Tandy Corporation \/ Radio Shack, 1988 Tandy Computer Catalog, printed p\. 9/);
  assert.match(html,
    /Third-party historical material; publisher rights retained and not covered by the project's GPL or Creative Commons licenses\./);
  assert.match(html, /Provenance: Synthetic test provenance/);
  assert.doesNotMatch(html, /2026-11-27 authorization/);
  assert.doesNotMatch(html, /Limited attributed excerpt under/);
  assert.match(html, /\$699&quot; price &lt;test&gt;/);
  assert.match(html, /data-figure-viewer/);
  assert.match(html, /data-rendering="smooth"/);
  assert.match(html, /data-aspect-w="742" data-aspect-h="745"/);
  assert.doesNotMatch(html, /--figure-aspect-ratio/);
}));

test("documentary capture captions omit internal rights notes and generic fallback", () => withAsset((dir) => {
  const html = renderFigureSet([{
    ...oneImage(),
    origin: "documentary-software-ui-capture",
    rights_note: "Historical UI documentation under the operator's 2026-11-21 documentary-image " +
      "authorization. Original interface: Tandy Corporation. Original vendor rights are retained.",
  }], (x) => x, dir);
  assert.match(html, /Synthetic appointment and controls/);
  assert.match(html, /data-figure-viewer/);
  assert.doesNotMatch(html, /reference-figure-credit/);
  assert.doesNotMatch(html, /2026-11-21|documentary-image authorization|rights retained/i);
  assert.doesNotMatch(html, /Documentary capture of original software|publisher interface rights/i);
}));

test("synthetic illustrations do not print internal manifest notes as credits", () => withAsset((dir) => {
  const html = renderFigureSet([{
    ...oneImage(),
    id: "ui.sample.illustration",
    origin: "synthetic-project-illustration",
    rights_note: "Original synthetic card and independent reconstruction.",
  }], (x) => x, dir);
  assert.doesNotMatch(html, /reference-figure-credit/);
  assert.doesNotMatch(html, /independent reconstruction/);
}));

test("incomplete or misclassified historical advertising is rejected", () => withAsset((dir) => {
  const missing = historicalImage();
  delete missing.publisher;
  assert.throws(() => renderFigureSet([missing], (x) => x, dir), /Invalid historical advertising entry/);
  assert.throws(() => renderFigureSet([{...historicalImage(), id: "ui.hx-1988-offer"}], (x) => x, dir),
    /Invalid historical advertising entry/);
  assert.throws(() => renderFigureSet([{...historicalImage(), origin: "documentary-software-ui-capture"}],
    (x) => x, dir), /Invalid documentary capture entry/);
}));

test("unlisted path traversal and missing files do not render", () => withAsset((dir) => {
  assert.throws(() => renderFigureSet([{...oneImage(), path:"../escape.png"}], (x)=>x, dir));
}));

test("display metadata separates stored pixels from historical proportions", () => withAsset((dir) => {
  const widescreen = {
    ...oneImage(), width: 640, height: 200,
    display_aspect_ratio: "4:3", pixel_aspect_ratio: "5:12",
  };
  const html = renderFigureSet([widescreen], (x) => x, dir);
  assert.match(html, /width="640" height="200"/);
  assert.match(html, /style="--figure-aspect-ratio: 4 \/ 3"/);
  assert.match(html, /data-aspect-w="4" data-aspect-h="3"/);
  assert.match(html, /data-display-ratio="4:3"/);
  assert.match(html, /data-rendering="pixelated"/);
  const display = displayFor(widescreen);
  assert.equal(display.cssAspectRatio, "4 / 3");
  assert.equal(display.pixelAspectRatio, "5:12");
  assert.equal(display.pixelated, true);

  const crop = {
    ...oneImage(), id: "ui.calendar.crop", width: 327, height: 130,
    display_aspect_ratio: "intrinsic",
  };
  const cropHtml = renderFigureSet([crop], (x) => x, dir);
  assert.doesNotMatch(cropHtml, /--figure-aspect-ratio/);
  assert.match(cropHtml, /data-aspect-w="327" data-aspect-h="130"/);
  assert.match(cropHtml, /data-rendering="pixelated"/);
  assert.equal(displayFor(crop).displayAspectRatio, null);

  const illustration = {
    ...oneImage(), id: "ui.sample.illustration", width: 918, height: 1188,
    origin: "synthetic-project-illustration", display_aspect_ratio: "intrinsic",
  };
  const illustrationHtml = renderFigureSet([illustration], (x) => x, dir);
  assert.match(illustrationHtml, /class="reference-figure reference-figure-illustration"/);
  assert.match(illustrationHtml, /data-rendering="smooth"/);
  assert.doesNotMatch(illustrationHtml, /--figure-aspect-ratio/);
  assert.equal(displayFor(illustration).pixelated, false);
}));

test("inconsistent or malformed aspect metadata is rejected", () => withAsset((dir) => {
  const item = { ...oneImage(), width: 640, height: 200 };
  assert.throws(() => displayFor({ ...item, display_aspect_ratio: "4/3" }),
    /Invalid display aspect ratio/);
  assert.throws(() => displayFor({ ...item, pixel_aspect_ratio: "0:1" }),
    /Invalid pixel aspect ratio/);
  assert.throws(() => displayFor({
    ...item, display_aspect_ratio: "4:3", pixel_aspect_ratio: "1:1",
  }), /Inconsistent display and pixel aspect ratios/);
  assert.throws(() => displayFor({
    ...item, display_aspect_ratio: "intrinsic", pixel_aspect_ratio: "5:12",
  }), /Intrinsic display aspect ratio conflicts/);
  // A pixel aspect ratio alone still derives the intended display ratio.
  assert.equal(displayFor({ ...item, pixel_aspect_ratio: "5:12" }).cssAspectRatio,
    "4 / 3");
}));

test("published manifest annotates non-square modes, crops and natural images", () => {
  const manifest = JSON.parse(fs.readFileSync(
    path.join(__dirname, "..", "reference-images.json"), "utf8"));
  const nonSquare = { "640x200": "5:12", "640x225": "15:32", "720x400": "20:27" };
  let fullScreen = 0, nonSquareCount = 0, cropped = 0, natural = 0;
  for (const item of manifest.images) {
    const size = item.width + "x" + item.height;
    assert.match(item.sha256, /^[0-9a-f]{64}$/, item.id);
    assert.match(item.source_sha256, /^[0-9a-f]{64}$/, item.id);
    if (item.origin === "historical-advertising-excerpt" ||
        item.origin === "synthetic-project-illustration") {
      natural += 1;
      assert.equal(item.display_aspect_ratio, "intrinsic", item.id);
      assert.equal(item.pixel_aspect_ratio, undefined, item.id);
      assert.equal(displayFor(item).pixelated, false, item.id);
      continue;
    }
    if (item.origin !== "documentary-software-ui-capture") continue;
    if (size === "640x480") {
      fullScreen += 1;
      assert.equal(item.display_aspect_ratio, undefined, item.id);
      assert.equal(displayFor(item).cssAspectRatio, null, item.id);
      assert.ok(closeEnough(displayFor(item).aspectWidth / displayFor(item).aspectHeight, 4 / 3),
        item.id);
    } else if (nonSquare[size]) {
      nonSquareCount += 1;
      assert.equal(item.display_aspect_ratio, "4:3", item.id);
      assert.equal(item.pixel_aspect_ratio, nonSquare[size], item.id);
      assert.equal(item.transformation?.crop_xyxy ?? null, null, item.id);
      assert.equal(displayFor(item).cssAspectRatio, "4 / 3", item.id);
    } else {
      cropped += 1;
      assert.equal(item.display_aspect_ratio, "intrinsic", item.id);
      assert.equal(displayFor(item).cssAspectRatio, null, item.id);
      assert.equal(displayFor(item).pixelated, true, item.id);
    }
  }
  assert.ok(fullScreen > 0 && nonSquareCount > 0 && cropped > 0 && natural > 0);
});

function closeEnough(actual, expected) {
  return Math.abs(actual - expected) < 1e-9;
}

test("shared viewer dialog and styles honor figure proportions without fixed 4:3", () => {
  const base = fs.readFileSync(
    path.join(__dirname, "..", "src", "_includes", "base.njk"), "utf8");
  const css = fs.readFileSync(
    path.join(__dirname, "..", "src", "assets", "site-layout.css"), "utf8");
  assert.match(base, /<dialog id="figure-viewer"/);
  assert.match(base, /aria-labelledby="figure-viewer-title"/);
  assert.match(base, /class="figure-viewer-original"/);
  assert.match(base, /class="figure-viewer-download" download/);
  assert.match(base, /assets\/image-viewer\.js/);
  assert.match(css, /aspect-ratio:\s*var\(--figure-aspect-ratio,\s*auto\)/);
  assert.doesNotMatch(css, /\.reference-figure[^{]*\{[^}]*aspect-ratio:\s*4\s*\/\s*3/);
  assert.doesNotMatch(css, /\.home-hero-image[^{]*\{[^}]*aspect-ratio:\s*4\s*\/\s*3/);
  assert.match(css, /figcaption/);
  assert.match(css,
    /\.figure-viewer-close:hover\s*\{[^}]*background:\s*var\(--bs-body-color,\s*#aaaaaa\)/);
  assert.doesNotMatch(css,
    /\.figure-viewer-close:hover\s*\{[^}]*background:\s*currentColor/);
});
