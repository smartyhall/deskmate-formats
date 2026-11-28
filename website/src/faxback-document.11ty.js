"use strict";
const {
  renderDocument, canonicalFor, documentBreadcrumbs, navigationSection,
} = require("../lib/documents.cjs");

module.exports = class FaxbackDocument {
  data() {
    return {
      pagination: { data: "historicalDocuments", size: 1, alias: "entry" },
      permalink: (data) => data.entry.slug + "/index.html",
      layout: "base.njk",
      eleventyComputed: {
        title: (data) => data.entry.title,
        summary: (data) => data.entry.summary,
        currentId: (data) => data.entry.id,
        currentSection: () => navigationSection(),
        breadcrumbs: (data) => documentBreadcrumbs(data.entry),
        canonicalUrl: (data) => canonicalFor(data.entry),
      },
    };
  }
  render(data) {
    return renderDocument(data.entry);
  }
};
