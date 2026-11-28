"use strict";
const assert = require("node:assert/strict");
const test = require("node:test");
const fs = require("node:fs");
const path = require("node:path");
const docs = require("../lib/documents.cjs");
const { byId } = require("../lib/reference.cjs");

test("every published Faxback document has a stable route and source identity", () => {
  assert.ok(docs.documents.length > 0);
  const ids = new Set();
  for (const entry of docs.documents) {
    assert.equal(entry.id, "faxback-" + String(entry.number).padStart(5, "0"));
    assert.match(entry.slug, new RegExp("^historical-documents/faxback-0*" + entry.number + "$"));
    assert.equal(ids.has(entry.id), false);
    ids.add(entry.id);
    assert.match(entry.source_url, /^http:\/\/ftp\.oldskool\.org\/pub\/tvdog\/tandy1000\/faxback\/\d{5}\.(txt|pdf)$/);
    assert.match(entry.source_sha256, /^[0-9a-f]{64}$/);
    const original = entry.assets.find((asset) => asset.role === "original");
    assert.ok(original, entry.id + " lacks an original");
    assert.equal(original.sha256, entry.source_sha256);
    const file = path.join(__dirname, "../src/assets/faxback", entry.id, original.path);
    assert.equal(fs.existsSync(file), true);
    for (const link of entry.research_links) assert.ok(byId.has(link.page_id), link.page_id);
  }
});

test("third-party rights are stated and project licensing is excluded", () => {
  const html = docs.renderIndex();
  assert.match(html, /Third-party historical material/);
  assert.match(html, /not offered under the project's GPL/);
  for (const entry of docs.documents) {
    const page = docs.renderDocument(entry);
    assert.match(page, /Third-party historical document/);
    assert.match(page, /not covered by the project.*GPL or Creative Commons licenses/);
    assert.match(page, /Download the original/);
    assert.doesNotMatch(page, /<script/i);
  }
});

test("source text is labelled separately from OCR", () => {
  const textDocument = docs.documents.find((entry) => entry.text_status === "original-digital-text");
  assert.ok(textDocument);
  const html = docs.renderDocument(textDocument);
  assert.match(html, /Original digital text \(source text, not OCR\)/);
  assert.match(html, /<pre class="faxback-text" tabindex="0">/);
  const scan = docs.documents.find((entry) => entry.source_format === "pdf");
  assert.ok(scan);
  assert.match(docs.renderDocument(scan), /No transcription available/);
});

test("search records expose documents with their number and text", () => {
  const records = docs.searchRecords();
  assert.equal(records.length, docs.documents.length);
  for (const record of records) {
    assert.equal(record.section, "documents");
    assert.match(record.url, /^\/historical-documents\/faxback-\d{4,5}\/$/);
  }
  const record = records.find((item) => item.id === "faxback-04347");
  assert.match(record.text, /260-2839/);
});

test("navigation adds one compact documents hub", () => {
  const section = docs.navigationSection();
  assert.equal(section.id, "documents");
  assert.equal(section.hub.slug, "historical-documents");
  assert.equal(section.pages.length, docs.documents.length);
});
