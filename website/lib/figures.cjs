"use strict";
// Website-only illustrated-reference adapter. Historical Markdown remains canonical.
const fs = require("node:fs");
const path = require("node:path");
const manifestPath = path.join(__dirname, "..", "reference-images.json");
const assetRoot = path.join(__dirname, "..", "src", "assets", "reference");
const RATIO_PATTERN = /^([1-9]\d*):([1-9]\d*)$/;
const SMOOTH_ORIGINS = new Set([
  "historical-advertising-excerpt",
  "synthetic-project-illustration",
  "publisher-distributed-illustration",
]);

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
  }[c]));
}
function parseRatio(value, label, id) {
  const match = typeof value === "string" ? RATIO_PATTERN.exec(value) : null;
  if (!match) throw new Error("Invalid " + label + " for illustrated-reference entry " + id);
  const width = Number(match[1]);
  const height = Number(match[2]);
  if (!Number.isSafeInteger(width) || !Number.isSafeInteger(height) || width <= 0 || height <= 0)
    throw new Error("Invalid " + label + " for illustrated-reference entry " + id);
  return { width, height };
}
function gcd(left, right) {
  let a = left, b = right;
  while (b) [a, b] = [b, a % b];
  return a;
}
function reducedRatio(width, height) {
  const divisor = gcd(width, height);
  return { width: width / divisor, height: height / divisor };
}
/**
 * Separate stored pixel dimensions from intended historical display proportions.
 * A manifest entry may declare `display_aspect_ratio: "4:3"` (with an optional
 * consistent `pixel_aspect_ratio`) for non-square-pixel graphics and text modes,
 * or `display_aspect_ratio: "intrinsic"` for cropped captures, illustrations
 * and historical excerpts. Omitting it uses the stored proportions (square VGA
 * controls and other natural images).
 */
function displayFor(item) {
  if (!Number.isInteger(item.width) || !Number.isInteger(item.height) ||
      item.width <= 0 || item.height <= 0)
    throw new Error("Invalid illustrated-reference entry " + item.id);
  const pixelAspect = item.pixel_aspect_ratio === undefined
    ? null : parseRatio(item.pixel_aspect_ratio, "pixel aspect ratio", item.id);
  const explicitIntrinsic = item.display_aspect_ratio === "intrinsic";
  let declared = null;
  if (item.display_aspect_ratio !== undefined && !explicitIntrinsic)
    declared = parseRatio(item.display_aspect_ratio, "display aspect ratio", item.id);
  if (explicitIntrinsic && pixelAspect && pixelAspect.width !== pixelAspect.height)
    throw new Error("Intrinsic display aspect ratio conflicts with non-square pixels for " +
      "illustrated-reference entry " + item.id);
  if (declared && pixelAspect) {
    const derived = (item.width * pixelAspect.width) / (item.height * pixelAspect.height);
    const expected = declared.width / declared.height;
    if (Math.abs(derived - expected) > 1e-9 * Math.max(1, expected))
      throw new Error("Inconsistent display and pixel aspect ratios for illustrated-reference entry " +
        item.id);
  }
  let display = declared;
  if (!display && pixelAspect && pixelAspect.width !== pixelAspect.height) {
    const derived = reducedRatio(item.width * pixelAspect.width,
      item.height * pixelAspect.height);
    display = { width: derived.width, height: derived.height };
  }
  const aspect = display
    ? reducedRatio(display.width, display.height)
    : reducedRatio(item.width, item.height);
  const smooth = SMOOTH_ORIGINS.has(item.origin);
  return {
    aspectWidth: aspect.width,
    aspectHeight: aspect.height,
    displayAspectRatio: display ? aspect.width + ":" + aspect.height : null,
    pixelAspectRatio: pixelAspect
      ? pixelAspect.width + ":" + pixelAspect.height : null,
    cssAspectRatio: display ? aspect.width + " / " + aspect.height : null,
    pixelated: !smooth,
    viewerTitle: item.origin === "historical-advertising-excerpt"
      ? "Historical excerpt viewer"
      : smooth ? "Illustration viewer" : "Screenshot viewer",
    viewerKind: item.origin === "historical-advertising-excerpt"
      ? "historical excerpt" : smooth ? "illustration" : "screenshot",
  };
}
function aspectStyle(display) {
  return display.cssAspectRatio
    ? ' style="--figure-aspect-ratio: ' + display.cssAspectRatio + '"' : "";
}
function viewerAttributes(item, url, display = displayFor(item)) {
  return ' data-figure-viewer data-figure-id="' + escapeHtml(item.id) +
    '" data-original="' + escapeHtml(url) +
    '" data-original-width="' + item.width +
    '" data-original-height="' + item.height +
    '" data-aspect-w="' + display.aspectWidth +
    '" data-aspect-h="' + display.aspectHeight +
    '" data-rendering="' + (display.pixelated ? "pixelated" : "smooth") +
    '" data-viewer-title="' + escapeHtml(display.viewerTitle) +
    '"' + (display.displayAspectRatio
      ? ' data-display-ratio="' + escapeHtml(display.displayAspectRatio) + '"' : "");
}
function readFigures() {
  if (!fs.existsSync(manifestPath)) return [];
  const document = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  if (document.schema_version !== 1 || !Array.isArray(document.images))
    throw new Error("Invalid reference image manifest");
  return document.images.filter((image) => image.page_id && image.section_heading);
}
// Required notice for published historical advertising excerpts. The general
// third-party rights declaration is centralized in LICENSING.md and the site
// footer; ordinary screenshots do not repeat it beneath each figure.
const HISTORICAL_RIGHTS_NOTICE = "Third-party historical material; publisher rights " +
  "retained and not covered by the project's GPL or Creative Commons licenses.";

function figureCredit(item) {
  if (item.origin === "historical-advertising-excerpt") {
    if (!/^history\./.test(item.id) ||
        typeof item.source_url !== "string" || !/^https:\/\//.test(item.source_url) ||
        !["publisher", "publication_title", "publication_date", "page_reference",
          "attribution", "provenance", "rights_note"]
          .every((key) => typeof item[key] === "string" && item[key].trim()))
      throw new Error("Invalid historical advertising entry " + item.id);
    const source = escapeHtml(item.publisher) + ", " + escapeHtml(item.publication_title) +
      ", " + escapeHtml(item.page_reference);
    return ' <small class="reference-figure-credit">' + escapeHtml(item.attribution) +
      ' <a href="' + escapeHtml(item.source_url) + '" rel="noreferrer">Source: ' + source +
      '</a>. ' + HISTORICAL_RIGHTS_NOTICE +
      ' <span class="reference-figure-provenance">Provenance: ' +
      escapeHtml(item.provenance) + '</span></small>';
  }
  if (item.origin === "documentary-software-ui-capture" && !/^ui\./.test(item.id))
    throw new Error("Invalid documentary capture entry " + item.id);
  // The manifest rights_note and provenance fields are internal records for
  // reviewers and audits. Ordinary captions end at the editorial caption; the
  // expanded viewer repeats the same caption and credit.
  return "";
}
function renderFigureSet(items, siteUrl, assets = assetRoot) {
  const figures = items.map((item) => {
    if (!/^[a-z0-9][a-z0-9_.\/-]*\.png$/.test(item.path) ||
        item.path.split("/").includes("..") ||
        typeof item.alt !== "string" || !item.alt.trim() ||
        typeof item.caption !== "string" || !item.caption.trim() ||
        (item.loading !== undefined && !["lazy", "eager"].includes(item.loading)))
      throw new Error("Invalid illustrated-reference entry " + item.id);
    const display = displayFor(item);
    const filename = path.join(assets, item.path);
    if (!fs.existsSync(filename))
      throw new Error("Missing approved illustrated-reference PNG " + item.path);
    const url = siteUrl("/assets/reference/" + item.path);
    const historical = item.origin === "historical-advertising-excerpt";
    const illustration = SMOOTH_ORIGINS.has(item.origin) && !historical;
    const label = "Open " + display.viewerKind + " in image viewer: " + item.alt;
    const className = "reference-figure" +
      (historical ? " reference-figure-historical"
        : illustration ? " reference-figure-illustration" : "");
    return '<figure class="' + className + '" data-figure-id="' + escapeHtml(item.id) + '"' +
      aspectStyle(display) + '>' +
      '<a class="reference-figure-open" href="' + escapeHtml(url) + '"' +
      viewerAttributes(item, url, display) +
      ' aria-label="' + escapeHtml(label) + '">' +
      '<img src="' + escapeHtml(url) + '" alt="' + escapeHtml(item.alt) +
      '" width="' + item.width + '" height="' + item.height +
      '" loading="' + (item.loading ?? "lazy") + '" decoding="async"></a>' +
      '<figcaption>' + escapeHtml(item.caption) + figureCredit(item) +
      '</figcaption></figure>';
  }).join("");
  return '<div class="reference-figures" aria-label="Illustrated interface evidence">' +
    figures + '</div>';
}
function injectFigures(tokens, pageId, items, siteUrl, assets = assetRoot) {
  const groups = new Map();
  for (const item of items) {
    if (item.page_id !== pageId) continue;
    const name = item.section_heading;
    if (!name || typeof name !== "string")
      throw new Error("Missing screenshot section heading: " + item.id);
    if (!groups.has(name)) groups.set(name, []);
    groups.get(name).push(item);
  }
  const seen = new Set();
  for (let index = 0; index < tokens.length - 2; index++) {
    if (tokens[index].type !== "heading_open" ||
        tokens[index + 1].type !== "inline" ||
        tokens[index + 2].type !== "heading_close")
      continue;
    const heading = tokens[index + 1].content.trim();
    if (!groups.has(heading)) continue;
    if (seen.has(heading)) throw new Error("Ambiguous illustrated-reference heading: " + heading);
    seen.add(heading);
    let insertAt = index + 3;
    // Keep the explanatory paragraph before a figure group when available.
    if (tokens[insertAt]?.type === "paragraph_open") {
      const closing = tokens.findIndex((t, j) => j > insertAt && t.type === "paragraph_close");
      if (closing >= 0) insertAt = closing + 1;
    }
    const block = {
      type: "reference_figure_block", tag: "", nesting: 0,
      block: true, hidden: false, content: renderFigureSet(groups.get(heading), siteUrl, assets)
    };
    tokens.splice(insertAt, 0, block);
    index = insertAt;
  }
  for (const heading of groups.keys()) {
    if (!seen.has(heading)) throw new Error(
      "Approved screenshot section not found for " + pageId + ": " + heading
    );
  }
}
module.exports = {
  escapeHtml, readFigures, figureCredit, renderFigureSet, injectFigures,
  displayFor, aspectStyle, viewerAttributes,
};
