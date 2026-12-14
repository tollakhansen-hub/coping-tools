// Run with: node .github/scripts/check-offline-assets.cjs
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");

const root = resolve(__dirname, "../..");
const read = path => readFileSync(resolve(root, path), "utf8");
const missing = [];
let pageCount = 0;

for (const prefix of ["", "/es"]) {
  // Both workers now pass their settings directly to the worker function.
  const worker = read((prefix + "/sw.js").slice(1));
  const settings = worker.match(/\)\((\{"cacheName":.*\})\);\s*$/s);
  if (!settings) throw new Error("Cannot read worker settings for " + prefix + "/sw.js");
  const { core, pages: routes, offline } = JSON.parse(settings[1]);
  const cached = new Set(core);
  for (const route of [...routes, offline]) {
    if (!cached.has(route)) missing.push(route);
  }
  const pages = [...routes, offline + ".html"];
  pageCount += pages.length;
  for (const route of pages) {
    const pagePath = route.slice(1) + (route.endsWith("/") ? "index.html" : "");
    const html = read(pagePath);
    for (const [, asset] of html.matchAll(/(?:src|href)=["'](\/[^"']+\.(?:css|js)(?:\?[^"']*)?)["']/g)) {
      if (!cached.has(asset)) missing.push(route + " → " + asset);
    }
  }
}

if (missing.length) {
  console.error("Missing offline assets:\n" + missing.join("\n"));
  process.exitCode = 1;
} else {
  console.log("Offline stylesheets and scripts are listed for " + pageCount + " pages.");
}
