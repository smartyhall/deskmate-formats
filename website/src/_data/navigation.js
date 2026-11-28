const { sections } = require("../../lib/reference.cjs");
const { navigationSection } = require("../../lib/documents.cjs");

module.exports = sections.concat([navigationSection()]);
