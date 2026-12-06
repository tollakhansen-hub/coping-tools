// Run with: node .github/scripts/check-offline-assets.cjs
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { runInNewContext } = require("node:vm");

const root = resolve(__dirname, "../..");
const read = path => readFileSync(resolve(root, path), "utf8");
const missing = [];
let pageCount = 0;

for (const prefix of ["", "/es"]) {
  const spanish = prefix === "/es";
  const core = runInNewContext(
    read((prefix + "/sw.js").slice(1)) + "\n[...CORE]",
    { self: { addEventListener() {} } }
  );
  const cached = new Set(core);
  const pages = [...core.filter(path => path.endsWith("/")), prefix + "/offline.html"];
  pageCount += pages.length;
  for (const route of pages) {
    const pagePath = route.slice(1) + (route.endsWith("/") ? "index.html" : "");
    const html = read(pagePath);
    for (const [, asset] of html.matchAll(/(?:src|href)=["'](\/(?:es\/)?assets\/[^"']+\.(?:css|js)(?:\?[^"']*)?)["']/g)) {
      // The Spanish worker caches by pathname. The English worker uses exact URLs.
      const key = spanish ? asset.split("?")[0] : asset;
      if (!cached.has(key)) missing.push(route + " → " + asset);
    }
  }
}

if (missing.length) {
  console.error("Missing offline assets:\n" + missing.join("\n"));
  process.exitCode = 1;
} else {
  console.log("Offline stylesheets and scripts are listed for " + pageCount + " pages.");
}
