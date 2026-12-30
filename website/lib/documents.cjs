"use strict";
// Reviewed historical documents are published from their own manifest. They are
// third-party source material, not project-licensed documentation.
const fs = require("node:fs");
const path = require("node:path");
const { ROOT, byId, pageUrl, siteUrl, SITE_ORIGIN } = require("./reference.cjs");

const MANIFEST = path.join(ROOT, "website", "faxback-documents.json");
const ASSETS = path.join(ROOT, "website", "src", "assets", "faxback");
const THIRD_PARTY = "LicenseRef-Third-Party-Tandy-Faxback";
const SOURCE_PREFIX = "http://ftp.oldskool.org/pub/tvdog/tandy1000/faxback/";
const TEXT_STATUSES = new Set(["original-digital-text", "reviewed-ocr", "unavailable"]);

function fail(message) {
  throw new Error("Faxback document manifest: " + message);
}
function readManifest() {
  if (!fs.existsSync(MANIFEST)) return { schema_version: 1, documents: [] };
  const spec = JSON.parse(fs.readFileSync(MANIFEST, "utf8"));
  if (spec.schema_version !== 1 || !Array.isArray(spec.documents))
    fail("unsupported schema");
  const ids = new Set(), numbers = new Set(), slugs = new Set();
  for (const entry of spec.documents) {
    if (!/^faxback-[0-9]{5}$/.test(entry.id) || ids.has(entry.id)) fail("invalid id");
    if (!Number.isInteger(entry.number) || entry.number < 1 || numbers.has(entry.number))
      fail("invalid document number");
    if (typeof entry.slug !== "string" ||
        !new RegExp("^historical-documents/faxback-0*" + entry.number + "$").test(entry.slug) ||
        slugs.has(entry.slug)) fail("invalid slug");
    if (entry.id !== "faxback-" + String(entry.number).padStart(5, "0")) fail("id/number mismatch");
    for (const key of ["title", "catalog_title", "publisher", "summary", "document_type",
      "source_format", "source_url", "rights_note", "provenance", "text_status"]) {
      if (typeof entry[key] !== "string" || !entry[key].trim()) fail("missing " + key);
    }
    if (!entry.source_url.startsWith(SOURCE_PREFIX)) fail("unapproved source URL");
    if (!["txt", "pdf"].includes(entry.source_format)) fail("unsupported source format");
    if (!TEXT_STATUSES.has(entry.text_status)) fail("unreviewed or unknown text status");
    if (!/^[0-9a-f]{64}$/.test(entry.source_sha256) ||
        !Number.isInteger(entry.source_size) || entry.source_size < 1)
      fail("invalid source identity");
    if (!Number.isInteger(entry.page_count) || entry.page_count < 1) fail("invalid page count");
    if (!Array.isArray(entry.assets) || entry.assets.length === 0) fail("missing assets");
    const originals = [], textAssets = [], pageImages = [];
    for (const asset of entry.assets) {
      if (!/^[a-z0-9][a-z0-9_.-]*$/.test(asset.path) || asset.path.includes(".."))
        fail("unsafe asset path");
      if (!/^[0-9a-f]{64}$/.test(asset.sha256) || !Number.isInteger(asset.size) || asset.size < 1)
        fail("invalid asset identity");
      const location = path.join(ASSETS, entry.id, asset.path);
      if (!fs.existsSync(location)) fail("missing asset " + entry.id + "/" + asset.path);
      if (fs.statSync(location).size !== asset.size) fail("asset size mismatch " + asset.path);
      if (asset.role === "page-image" &&
          (!Number.isInteger(asset.width) || !Number.isInteger(asset.height) ||
           !Number.isInteger(asset.page) || asset.page < 1)) fail("missing dimensions");
      if (asset.role === "original") originals.push(asset);
      else if (asset.role === "source-text") textAssets.push(asset);
      if (asset.role === "page-image") pageImages.push(asset);
      if (!["original", "source-text", "page-image"].includes(asset.role))
        fail("unknown asset role");
    }
    if (originals.length !== 1) fail("expected exactly one original");
    const original = originals[0];
    if (original.sha256 !== entry.source_sha256 || original.size !== entry.source_size)
      fail("original does not match source identity");
    if (path.extname(original.path).toLowerCase() !== "." + entry.source_format)
      fail("original format disagrees with source");
    if (entry.source_format === "pdf" && original.pages !== entry.page_count)
      fail("original page count disagrees");
    if (textAssets.length > 1) fail("duplicate text derivatives");
    if (entry.text_status === "unavailable" && textAssets.length)
      fail("unavailable text has a derivative");
    if (entry.text_status !== "unavailable") {
      if (textAssets.length !== 1) fail("text status needs one derivative");
      if (textAssets[0].pages !== entry.page_count ||
          textAssets[0].text_quality !== entry.text_status)
        fail("text derivative coverage is inconsistent");
    }
    if (entry.source_format === "pdf") {
      const pages = pageImages.map((item) => item.page).sort((a, b) => a - b);
      if (pages.length !== entry.page_count || pages.some((page, index) => page !== index + 1))
        fail("page images must cover every page");
    } else if (pageImages.length) fail("text documents do not need page images");
    if (typeof entry.review_note !== "string" || !entry.review_note.trim())
      fail("missing review note");
    for (const link of entry.research_links || []) {
      if (!byId.has(link.page_id)) fail("unknown research page " + link.page_id);
    }
    ids.add(entry.id); numbers.add(entry.number); slugs.add(entry.slug);
  }
  return spec;
}

const manifest = readManifest();
const documents = Object.freeze(manifest.documents);
const byNumber = new Map(documents.map((entry) => [entry.number, entry]));
const bySlug = new Map(documents.map((entry) => [entry.slug, entry]));

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, (character) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[character]));
}
function asset(entry, role, pageNumber) {
  return entry.assets.find((item) => item.role === role &&
    (pageNumber === undefined || item.page === pageNumber));
}
function assetUrl(entry, item) {
  return siteUrl("/assets/faxback/" + entry.id + "/" + item.path);
}
function documentUrl(entry) {
  return siteUrl("/" + entry.slug + "/");
}
function canonicalFor(entry) {
  return SITE_ORIGIN + "/" + entry.slug + "/";
}
function navigationSection() {
  return {
    id: "documents",
    title: "Historical documents",
    shortTitle: "Documents",
    hub: { id: "documents.index", slug: "historical-documents", title: "Historical documents" },
    pages: documents.map((entry) => ({ id: entry.id, slug: entry.slug, title: entry.title })),
    subsections: [{ title: "Tandy Faxback", pages: documents.map((entry) => ({
      id: entry.id, slug: entry.slug, title: entry.title,
    })) }],
  };
}
function identityRows(entry) {
  const rows = [
    ["Faxback document", String(entry.number).padStart(5, "0")],
    ["Archive index title", entry.catalog_title],
    ["Publisher", entry.publisher],
    ["Document type", entry.document_type.replace(/-/g, " ")],
    ["Original source", entry.source_url],
  ];
  if (entry.printed_date) rows.push(["Date printed", entry.printed_date]);
  if (entry.revision) rows.push(["Revision", entry.revision]);
  if ((entry.catalog_numbers || []).length)
    rows.push(["Radio Shack catalog numbers", entry.catalog_numbers.join(", ")]);
  if ((entry.hardware_models || []).length)
    rows.push(["Hardware", entry.hardware_models.join(", ")]);
  if ((entry.software_products || []).length)
    rows.push(["Software", entry.software_products.join(", ")]);
  rows.push(["Original size", entry.source_size.toLocaleString("en-US") + " bytes"]);
  rows.push(["Original SHA-256", entry.source_sha256]);
  return rows.map(([label, value]) => {
    const rendered = label === "Original source"
      ? '<a href="' + escapeHtml(value) + '" rel="noreferrer">' + escapeHtml(value) + "</a>"
      : escapeHtml(value);
    return "<tr><th scope=\"row\">" + escapeHtml(label) + "</th><td>" + rendered + "</td></tr>";
  }).join("");
}
const TEXT_STATUS = {
  "original-digital-text": "Original digital text (source text, not OCR)",
  "reviewed-ocr": "Reviewed archival transcription of the scan",
  unavailable: "No transcription available",
};
function renderText(entry) {
  const item = asset(entry, "source-text");
  const status = TEXT_STATUS[entry.text_status] || entry.text_status;
  if (!item) {
    return '<section id="text" aria-labelledby="text-heading"><h2 id="text-heading">Text</h2>' +
      '<p class="alert alert-warning" role="note"><strong>' + escapeHtml(status) + ".</strong> " +
      escapeHtml(entry.text_note || "Inspect the original facsimile above.") + "</p></section>";
  }
  const body = fs.readFileSync(path.join(ASSETS, entry.id, item.path), "utf8");
  return '<section id="text" aria-labelledby="text-heading"><h2 id="text-heading">Text</h2>' +
    '<p class="faxback-text-status"><strong>' + escapeHtml(status) + "</strong>" +
    (entry.text_note ? " — " + escapeHtml(entry.text_note) : "") + "</p>" +
    '<pre class="faxback-text" tabindex="0">' + escapeHtml(body) + "</pre>" +
    '<p><a href="' + escapeHtml(assetUrl(entry, item)) + '">Open the normalized UTF-8 text derivative</a>. ' +
    "The byte-exact original remains available above.</p></section>";
}
function renderFacsimile(entry) {
  const images = entry.assets.filter((item) => item.role === "page-image")
    .sort((left, right) => left.page - right.page);
  if (!images.length) return "";
  const figures = images.map((item) =>
    '<figure class="faxback-page"><a href="' + escapeHtml(assetUrl(entry, item)) +
    '" aria-label="Open page ' + item.page + ' at full size">' +
    '<img src="' + escapeHtml(assetUrl(entry, item)) + '" alt="' +
    escapeHtml(entry.title + ", scanned page " + item.page) + '" width="' + item.width +
    '" height="' + item.height + '" loading="lazy" decoding="async"></a>' +
    '<figcaption>Scanned page ' + item.page + " of " + entry.page_count + ".</figcaption></figure>"
  ).join("");
  return '<section id="facsimile" aria-labelledby="facsimile-heading">' +
    '<h2 id="facsimile-heading">Original facsimile</h2>' +
    '<p>The page images are rendered from the preserved source PDF. The PDF download keeps the ' +
    "original page order and notices.</p>" + figures + "</section>";
}
function renderResearch(entry) {
  const links = (entry.research_links || []).map((link) => {
    const page = byId.get(link.page_id);
    return '<li><a href="' + escapeHtml(pageUrl(page)) + '">' + escapeHtml(link.label) +
      "</a></li>";
  });
  const related = (entry.related_numbers || []).map((number) => byNumber.get(number))
    .filter(Boolean).map((item) => '<li><a href="' + escapeHtml(documentUrl(item)) + '">Faxback ' +
      String(item.number).padStart(5, "0") + ": " + escapeHtml(item.title) + "</a></li>");
  return '<section id="research" aria-labelledby="research-heading">' +
    '<h2 id="research-heading">Related project research</h2><ul>' + links.join("") + "</ul>" +
    (related.length ? '<h3>Related documents</h3><ul>' + related.join("") + "</ul>" : "") +
    "</section>";
}
function renderDocument(entry) {
  const original = asset(entry, "original");
  return '<p class="eyebrow">Tandy Faxback document ' + String(entry.number).padStart(5, "0") + "</p>" +
    "<h1>" + escapeHtml(entry.title) + "</h1>" +
    '<p class="lead">' + escapeHtml(entry.summary) + "</p>" +
    '<div class="alert alert-warning" role="note"><strong>Third-party historical document.</strong> ' +
    escapeHtml(entry.rights_note) + "</div>" +
    '<section id="identity" aria-labelledby="identity-heading"><h2 id="identity-heading">Identity and provenance</h2>' +
    '<div class="table-scroll" tabindex="0"><table class="table"><tbody>' +
    identityRows(entry) + "</tbody></table></div>" +
    '<p class="faxback-download"><a class="btn btn-primary" href="' + escapeHtml(assetUrl(entry, original)) +
    '">Download the original ' + escapeHtml(entry.source_format.toUpperCase()) + "</a></p>" +
    "<p>" + escapeHtml(entry.provenance) + "</p></section>" +
    renderFacsimile(entry) + renderText(entry) +
    '<section id="quality" aria-labelledby="quality-heading"><h2 id="quality-heading">Text quality and review</h2>' +
    '<div class="table-scroll" tabindex="0"><table class="table"><tbody>' +
    "<tr><th scope=\"row\">Text status</th><td>" + escapeHtml(TEXT_STATUS[entry.text_status] || entry.text_status) + "</td></tr>" +
    "<tr><th scope=\"row\">Review</th><td>" + escapeHtml(entry.review_note) + "</td></tr>" +
    "<tr><th scope=\"row\">Pages</th><td>" + entry.page_count + "</td></tr>" +
    "</tbody></table></div></section>" +
    renderResearch(entry) +
    '<p class="source-note"><a href="' + siteUrl("/historical-documents/") + '">All historical documents</a></p>';
}

function renderIndex() {
  const rows = documents.map((entry) =>
    "<tr><td><a href=\"" + escapeHtml(documentUrl(entry)) + "\">" +
    String(entry.number).padStart(5, "0") + "</a></td><td>" +
    "<a href=\"" + escapeHtml(documentUrl(entry)) + "\">" + escapeHtml(entry.title) + "</a></td>" +
    "<td>" + escapeHtml(entry.document_type.replace(/-/g, " ")) + "</td>" +
    "<td>" + escapeHtml(entry.source_format.toUpperCase()) + "</td></tr>").join("");
  return "<h1>Historical documents</h1>" +
    "<p>Selected Tandy Faxback technical-support documents, published with their original " +
    "source identity and a page-level quality statement. Coverage is deliberately limited to " +
    "material connected to completed project research; the private catalog is broader.</p>" +
    '<div class="alert alert-warning" role="note"><strong>Third-party historical material.</strong> ' +
    "These documents remain the property of Tandy Corporation, Radio Shack or their successors. " +
    "They are not public domain and are not offered under the project's GPL or Creative Commons " +
    "licenses. See <a href=\"https://github.com/smartyhall/deskmate-formats/blob/main/LICENSING.md\">" +
    "project licensing and third-party rights</a>.</div>" +
    '<div class="table-scroll" tabindex="0"><table class="table"><thead><tr>' +
    "<th scope=\"col\">Number</th><th scope=\"col\">Document</th>" +
    "<th scope=\"col\">Type</th><th scope=\"col\">Original</th></tr></thead><tbody>" +
    rows + "</tbody></table></div>" +
    "<p>Each page states whether its text is original digital source text, a reviewed " +
    "transcription, or unavailable. A scan can be inspected before its transcription " +
    "is ready.</p>";
}
function searchRecords() {
  return documents.map((entry) => {
    const textAsset = asset(entry, "source-text");
    let text = entry.summary + " " + entry.catalog_title;
    if (textAsset) {
      text += " " + fs.readFileSync(path.join(ASSETS, entry.id, textAsset.path), "utf8")
        .replace(/\s+/g, " ").slice(0, 15000);
    }
    return {
      id: entry.id,
      title: entry.title,
      role: "historical-document",
      section: "documents",
      url: documentUrl(entry),
      text,
    };
  });
}
function documentBreadcrumbs(entry) {
  return [
    { label: "Home", href: siteUrl("/") },
    { label: "Historical documents", href: siteUrl("/historical-documents/") },
    { label: entry.title },
  ];
}
module.exports = {
  THIRD_PARTY, documents, byNumber, bySlug, navigationSection, documentUrl,
  canonicalFor, renderDocument, renderIndex, searchRecords, documentBreadcrumbs,
  escapeHtml,
};
