"use strict";
/**
 * Cross-engine qualification runner.
 *
 * A rendering is accepted only when the document answered 200, the requested
 * route is the one that rendered (canonical path and title), the viewport is
 * the requested one, and loading settled. Everything else is a finding.
 *
 * The runner is deliberately backend-neutral: `base` is any HTTP origin, so the
 * same procedure runs against a local build, a GitHub Actions job, or an
 * approved remote browser service that speaks the same contract.
 */
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { chromium, firefox, webkit } = require("playwright");
const { ENGINES, parseEngineList, discoverEngines } = require("./engines.cjs");
const { PROFILES, parseProfileList, contextOptions } = require("./profiles.cjs");
const { runChecks } = require("./checks.cjs");

const playwright = { chromium, firefox, webkit };
const DEFAULT_TIMEOUT = 30000;
const SERIOUS = new Set(["serious", "critical"]);
// Firefox refuses a screenshot taller than 32,767 device pixels. Leave a small
// margin for rounding and capture anything taller as viewport strips.
const MAX_SCREENSHOT_DEVICE_HEIGHT = 32767;
const SCREENSHOT_DEVICE_MARGIN = 512;

/**
 * Decide between one full-page image and overlapping viewport strips.
 *
 * The strip plan keeps the requested viewport, so responsive layout, sticky
 * elements and every accessibility check see exactly what a single capture
 * would. It only bounds the raster size.
 */
function screenshotPlan({ pageHeight, viewportHeight, deviceScaleFactor }) {
  const page = Math.max(1, Math.ceil(Number(pageHeight) || 0));
  const viewport = Math.max(1, Math.floor(Number(viewportHeight) || 1));
  const dpr = Number(deviceScaleFactor) > 0 ? Number(deviceScaleFactor) : 1;
  const limitCss = Math.max(1, Math.floor((MAX_SCREENSHOT_DEVICE_HEIGHT - SCREENSHOT_DEVICE_MARGIN) / dpr));
  if (page <= limitCss) {
    return { tiled: false, pageHeight: page, limitCss, tiles: [{ offset: 0, height: page }] };
  }
  const strip = Math.min(viewport, limitCss);
  // Split the page into the fewest strips that each fit, then size them evenly.
  // The final strip is pinned to the page end, so the strips overlap slightly
  // and no row of content falls between two captures.
  const count = Math.ceil(page / strip);
  const height = Math.ceil(page / count);
  const tiles = [];
  for (let index = 0; index < count - 1; index += 1) {
    tiles.push({ offset: index * height, height });
  }
  tiles.push({ offset: page - height, height });
  return { tiled: true, pageHeight: page, limitCss, tiles };
}

function slug(value) {
  return value.replace(/^\/|\/$/g, "").replace(/[^a-z0-9]+/gi, "-") || "home";
}

function normalizeRoute(value) {
  if (typeof value !== "string") return null;
  let pathname;
  try {
    pathname = new URL(value, "https://example.invalid").pathname;
  } catch {
    return null;
  }
  if (!pathname.startsWith("/")) return null;
  return pathname.endsWith("/") ? pathname : pathname + "/";
}

/** Load routes and titles from a reviewed page map, home and search included. */
function canonicalMatches(value, expectedOrigin, route) {
  try {
    const url = new URL(value);
    return url.origin === new URL(expectedOrigin).origin && !url.search && !url.hash && normalizeRoute(url.href) === route;
  } catch {
    return false;
  }
}

function pagesFromMap(mapPath, documentManifest) {
  const map = JSON.parse(fs.readFileSync(mapPath, "utf8"));
  const pages = [{ route: "/", title: "DeskMate Reference" }];
  for (const entry of map.pages) pages.push({ route: `/${entry.slug}/`, title: entry.title, id: entry.id });
  pages.push({ route: "/search/", title: "Search" });
  if (documentManifest && fs.existsSync(documentManifest)) {
    const spec = JSON.parse(fs.readFileSync(documentManifest, "utf8"));
    pages.push({ route: "/historical-documents/", title: "Historical documents" });
    for (const entry of spec.documents || []) {
      pages.push({ route: `/${entry.slug}/`, title: entry.title, id: entry.id });
    }
  }
  return pages;
}

function parsePages(value, mapPath, documentManifest) {
  if (!mapPath) throw new Error("qualification needs --page-map");
  const pages = pagesFromMap(mapPath, documentManifest);
  const byRoute = new Map(pages.map((page) => [page.route, page]));
  if (byRoute.size !== pages.length) throw new Error("duplicate page-map route");
  for (const route of byRoute.keys()) validateRoute(route);
  if (!value || value === "all") return pages;
  const routes = String(value).split(",").map((route) => route.trim());
  if (!routes.length || routes.some((route) => !route)) throw new Error("empty route");
  return [...new Set(routes.map(validateRoute))].map((route) => {
    const page = byRoute.get(route);
    if (!page) throw new Error(`unknown page-map route: ${route}`);
    return page;
  });
}

function validateRoute(value) {
  if (typeof value !== "string" || !/^\/(?:[a-z0-9]+(?:-[a-z0-9]+)*(?:\/[a-z0-9]+(?:-[a-z0-9]+)*)*\/?)?$/.test(value)) {
    throw new Error("invalid qualification route");
  }
  return value.endsWith("/") ? value : value + "/";
}

function renderingState(result) {
  if (result.problems.length) return "failed";
  if (result.checks?.some((check) => check.inconclusive)) return "inconclusive";
  return "passed";
}

async function captureScreenshots(tab, options, name) {
  const metrics = await tab.evaluate(() => ({
    height: document.documentElement.scrollHeight,
    viewport: window.innerHeight,
    dpr: window.devicePixelRatio,
  }));
  const plan = screenshotPlan({
    pageHeight: metrics.height,
    viewportHeight: metrics.viewport,
    deviceScaleFactor: metrics.dpr,
  });
  const capture = async (file, fullPage, offset) => {
    if (offset) {
      await tab.evaluate((y) => {
        document.documentElement.style.scrollBehavior = "auto";
        window.scrollTo(0, y);
      }, offset);
      await tab.evaluate(() => new Promise((resolve) => {
        requestAnimationFrame(() => requestAnimationFrame(resolve));
      }));
    }
    await tab.screenshot({ path: path.join(options.out, file), fullPage });
    const bytes = fs.readFileSync(path.join(options.out, file));
    return { file, sha256: crypto.createHash("sha256").update(bytes).digest("hex"), bytes: bytes.length };
  };
  if (!plan.tiled) {
    const shot = await capture(`${name}.png`, true, 0);
    return { ...shot, tiled: false, page_height_css: plan.pageHeight, limit_css: plan.limitCss };
  }
  const tiles = [];
  for (let index = 0; index < plan.tiles.length; index += 1) {
    const tile = plan.tiles[index];
    const file = `${name}-part-${String(index + 1).padStart(2, "0")}.png`;
    const shot = await capture(file, false, tile.offset);
    tiles.push({ ...shot, offset: tile.offset });
  }
  await tab.evaluate(() => window.scrollTo(0, 0));
  return { ...tiles[0], tiled: true, page_height_css: plan.pageHeight, limit_css: plan.limitCss, tiles };
}

async function qualifyPage(context, page, options, engine, profile) {
  const started = Date.now();
  const consoleMessages = [];
  const failedRequests = [];
  const pageErrors = [];

  const tab = await context.newPage();
  tab.on("console", (message) => {
    if (["error", "warning"].includes(message.type())) {
      consoleMessages.push({ type: message.type(), text: message.text().slice(0, 300) });
    }
  });
  tab.on("pageerror", (error) => pageErrors.push(String(error.message || error).slice(0, 300)));
  tab.on("requestfailed", (request) => {
    failedRequests.push({ url: request.url(), error: request.failure()?.errorText || "failed" });
  });

  if (profile.media) await tab.emulateMedia(profile.media);

  const url = options.base.replace(/\/$/, "") + page.route;
  let response = null;
  try {
    response = await tab.goto(url, { waitUntil: "load", timeout: options.timeout });
    await tab.waitForLoadState("networkidle", { timeout: Math.min(options.timeout, 10000) });
  } catch (error) {
    const result = {
      engine, engineVersion: null, profile: profile.name, page,
      status: response ? response.status() : null,
      problems: [`${response ? "network settle failed" : "navigation failed"}: ${String(error.message || error).split("\n")[0]}`],
      checks: [], console: consoleMessages, failedRequests, pageErrors,
      durationMs: Date.now() - started,
    };
    await tab.close();
    return result;
  }

  const status = response ? response.status() : null;
  const observed = await tab.evaluate(() => ({
    path: location.pathname,
    origin: location.origin,
    title: document.title,
    canonical: (document.querySelector('link[rel="canonical"]') || {}).href || null,
    width: window.innerWidth,
    height: window.innerHeight,
    scrollWidth: document.documentElement.scrollWidth,
    devicePixelRatio: window.devicePixelRatio,
  }));

  const problems = [];
  if (status !== 200) problems.push(`document answered ${status}`);
  if (observed.origin !== new URL(options.base).origin) problems.push(`rendered origin ${observed.origin}, expected ${new URL(options.base).origin}`);
  if (normalizeRoute(observed.path) !== page.route) {
    problems.push(`rendered ${observed.path}, expected ${page.route}`);
  }
  const canonicalOrigin = options.canonicalOrigin || options.base;
  if (!canonicalMatches(observed.canonical, canonicalOrigin, page.route)) {
    problems.push(`canonical ${observed.canonical} does not establish ${new URL(canonicalOrigin).origin}${page.route}`);
  }
  if (page.title && !observed.title.includes(page.title)) {
    problems.push(`title ${JSON.stringify(observed.title)} lacks ${JSON.stringify(page.title)}`);
  }
  const requested = profile.context.viewport;
  if (requested && (observed.width !== requested.width || observed.height !== requested.height)) {
    problems.push(`viewport ${observed.width}x${observed.height}, requested ${requested.width}x${requested.height}`);
  }
  for (const failure of failedRequests) problems.push(`request failed: ${failure.url} (${failure.error})`);
  for (const error of pageErrors) problems.push(`page error: ${error}`);

  const checks = await runChecks(tab, profile.checks);
  for (const check of checks) if (!check.ok) problems.push(`${check.name}: ${check.detail}`);

  for (const message of consoleMessages) {
    if (message.type === "error") problems.push(`console error: ${message.text}`);
  }

  // axe-core needs scripting; a no-JavaScript profile reports that it could not
  // run rather than recording a silent pass.
  let axe = null;
  if (options.axe && profile.context.javaScriptEnabled === false) {
    axe = { skipped: "axe requires JavaScript; not run for this profile" };
  } else if (options.axe) {
    try {
      const { AxeBuilder } = require("@axe-core/playwright");
      const analysis = await new AxeBuilder({ page: tab }).analyze();
      axe = {
        violations: analysis.violations.map((violation) => ({
          id: violation.id,
          impact: violation.impact,
          help: violation.help,
          nodes: violation.nodes.length,
          targets: violation.nodes.slice(0, 3).map((node) => node.target.join(" ")),
        })),
        passes: analysis.passes.length,
        incomplete: analysis.incomplete.length,
      };
      for (const violation of axe.violations) {
        if (SERIOUS.has(violation.impact)) {
          problems.push(`axe ${violation.impact}: ${violation.id} (${violation.nodes} node(s))`);
        }
      }
    } catch (error) {
      axe = { error: String(error.message || error).split("\n")[0] };
      problems.push(`axe failed: ${axe.error}`);
    }
  }

  const name = `${engine}-${profile.name}-${slug(page.route)}`;
  const screenshot = await captureScreenshots(tab, options, name);

  await tab.close();
  return {
    engine,
    profile: profile.name,
    page,
    status,
    url,
    observed,
    checks,
    axe,
    console: consoleMessages,
    failedRequests,
    pageErrors,
    screenshot,
    durationMs: Date.now() - started,
    problems,
  };
}

async function qualify(options) {
  fs.mkdirSync(options.out, { recursive: true });
  const engineNames = parseEngineList(options.engines);
  const profileNames = parseProfileList(options.profiles);
  const pages = parsePages(options.pages, options.pageMap, options.documentManifest);
  const availability = await discoverEngines(playwright, engineNames);

  const results = [];
  const skipped = [];
  for (const engine of availability) {
    if (!engine.available) {
      skipped.push({ engine: engine.name, reason: engine.reason });
      continue;
    }
    const browser = await playwright[ENGINES[engine.name].launch.name].launch(
      ENGINES[engine.name].launch.channel ? { channel: ENGINES[engine.name].launch.channel } : {},
    );
    const version = browser.version();
    try {
      for (const profileName of profileNames) {
        const profile = { ...PROFILES[profileName], name: profileName };
        for (const page of pages) {
          const context = await browser.newContext(contextOptions(profile));
          try {
            const result = await qualifyPage(context, page, options, engine.name, profile);
            result.engineVersion = version;
            results.push(result);
            const state = renderingState(result);
            console.log(`${engine.name} ${profileName} ${page.route}: ${state}`);
          } finally {
            await context.close();
          }
        }
      }
    } finally {
      await browser.close();
    }
  }

  const summary = {
    generated_at: new Date().toISOString(),
    base: options.base,
    revision: process.env.GITHUB_SHA || null,
    engines: availability,
    skipped,
    profiles: profileNames,
    pages: pages.map((page) => page.route),
    totals: {
      requested: engineNames.length * profileNames.length * pages.length,
      renderings: results.length,
      passed: results.filter((result) => renderingState(result) === "passed").length,
      failed: results.filter((result) => renderingState(result) === "failed").length,
      inconclusive: results.filter((result) => renderingState(result) === "inconclusive").length,
      axeViolations: results.reduce((total, result) => total + (result.axe?.violations?.length || 0), 0),
    },
  };
  fs.writeFileSync(path.join(options.out, "qualification-summary.json"),
    JSON.stringify({ summary, results }, null, 2) + "\n", "utf8");
  return { summary, results };
}

module.exports = {
  qualify, canonicalMatches, pagesFromMap, normalizeRoute, validateRoute, parsePages,
  renderingState, slug, screenshotPlan, DEFAULT_TIMEOUT, SERIOUS,
  MAX_SCREENSHOT_DEVICE_HEIGHT,
};
