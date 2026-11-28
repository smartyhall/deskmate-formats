#!/usr/bin/env node
"use strict";
/** Print the historical-document hub and every reviewed document route. */
const fs = require("node:fs");
const path = require("node:path");

function documentRoutes(manifestPath) {
  const spec = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  if (spec.schema_version !== 1 || !Array.isArray(spec.documents)) {
    throw new Error("unsupported Faxback document manifest");
  }
  const routes = ["/historical-documents/"];
  for (const entry of spec.documents) {
    if (typeof entry.slug !== "string" ||
        !/^historical-documents\/faxback-[0-9]+\/$/.test(entry.slug + "/")) {
      throw new Error("invalid historical-document route");
    }
    routes.push("/" + entry.slug + "/");
  }
  return routes;
}

if (require.main === module) {
  const root = path.resolve(__dirname, "..", "..");
  process.stdout.write(documentRoutes(
    path.join(root, "website", "faxback-documents.json")).join(","));
}

module.exports = { documentRoutes };
