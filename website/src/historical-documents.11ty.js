"use strict";
const { renderIndex, navigationSection } = require("../lib/documents.cjs");
const { SITE_ORIGIN, siteUrl } = require("../lib/reference.cjs");

module.exports = class HistoricalDocuments {
  data() {
    return {
      permalink: "historical-documents/index.html",
      layout: "base.njk",
      title: "Historical documents",
      summary: "Selected Tandy Faxback technical-support documents with provenance and text-quality status.",
      currentId: "documents.index",
      currentSection: navigationSection(),
      canonicalUrl: SITE_ORIGIN + "/historical-documents/",
      breadcrumbs: [
        { label: "Home", href: siteUrl("/") },
        { label: "Historical documents" },
      ],
    };
  }
  render() {
    return renderIndex();
  }
};
