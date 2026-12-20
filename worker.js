import { DurableObject } from "cloudflare:workers";

const INSTALL_EVENTS = new Set(["pressed", "accepted", "installed", "appleFirstOpen", "firstOpen"]);
const MAX_EVENT_BYTES = 256;
const FEEDBACK_PAGES = new Set(["/body-wont-settle/", "/mind-wont-stop/", "/too-much-at-once/", "/feel-low-or-shut-down/", "/something-has-happened/"]);
const FEEDBACK_CHOICES = new Set(["yes", "no"]);
const RESOURCE_ACTIONS = ["copy", "print", "pdf"];
const SHARE_ACTIONS = ["copyLink", "qrPng", "qrSvg"];
const RESOURCE_TARGETS = new Map([
  ...[...FEEDBACK_PAGES].map(page => [page, RESOURCE_ACTIONS]),
  ...["all", "section-1", "section-2", "section-3", "section-4", "section-5"].map(
    section => ["/practical-support/#" + section, RESOURCE_ACTIONS]
  ),
  ...["all-five-guides", "practical-support", ...[...FEEDBACK_PAGES].map(page => page.slice(1, -1))].map(
    guide => ["/share/#" + guide, SHARE_ACTIONS]
  ),
  ...["embed-widget", "embed-button", "embed-selector"].map(kind => ["/share/#" + kind, ["copyEmbed"]])
]);
const RECENT_STATS_START = "date('now', '-179 days')";
const validResourceAction = payload =>
  payload && !Array.isArray(payload) && Object.keys(payload).length === 2 &&
  RESOURCE_TARGETS.get(payload.page)?.includes(payload.action);
const OWNER_COOKIE = "__Secure-coping-owner";
const OWNER_SESSION_SECONDS = 30 * 24 * 60 * 60;

// Nonces also let Cloudflare attach its JavaScript detection code without
// requiring unsafe-inline. Only trusted static asset HTML is rewritten below.
const contentSecurityPolicy = (nonce) => [
  "default-src 'self'",
  `script-src 'self'${nonce ? ` 'nonce-${nonce}'` : ""} https://static.cloudflareinsights.com https://challenges.cloudflare.com`,
  "script-src-attr 'none'",
  "connect-src 'self' https://cloudflareinsights.com https://challenges.cloudflare.com",
  "style-src 'self'",
  "style-src-attr 'none'",
  "font-src 'self'",
  "img-src 'self' data:",
  "frame-src https://challenges.cloudflare.com",
  "worker-src 'self'",
  "manifest-src 'self'",
  "object-src 'none'",
  "base-uri 'none'",
  "frame-ancestors 'none'",
  "form-action 'none'"
].join("; ");


function apiResponse(body, status, extraHeaders = {}) {
  return new Response(body, {
    status,
    headers: { "Cache-Control": "no-store", ...extraHeaders },
  });
}

async function readInstallEvent(request) {
  const length = request.headers.get("Content-Length");
  if (length !== null && (!/^\d+$/.test(length) || Number(length) > MAX_EVENT_BYTES)) {
    return { error: apiResponse("Request body too large", 413) };
  }
  if (request.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase() !== "application/json") {
    return { error: apiResponse("Expected application/json", 415) };
  }
  if (!request.body) return { error: apiResponse("Invalid event", 400) };

  const reader = request.body.getReader();
  const chunks = [];
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_EVENT_BYTES) {
        reader.cancel().catch(() => {});
        return { error: apiResponse("Request body too large", 413) };
      }
      chunks.push(value);
    }
    const bytes = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) {
      bytes.set(chunk, offset);
      offset += chunk.byteLength;
    }
    const payload = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    if (!payload || Array.isArray(payload) ||
        Object.keys(payload).length !== 1 || !INSTALL_EVENTS.has(payload.event)) {
      return { error: apiResponse("Invalid event", 400) };
    }
    return { event: payload.event };
  } catch {
    return { error: apiResponse("Invalid event", 400) };
  } finally {
    reader.releaseLock();
  }
}


async function readToolFeedback(request) {
  const length = request.headers.get("Content-Length");
  if (length !== null && (!/^\d+$/.test(length) || Number(length) > MAX_EVENT_BYTES)) {
    return { error: apiResponse("Request body too large", 413) };
  }
  if (request.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase() !== "application/json") {
    return { error: apiResponse("Expected application/json", 415) };
  }
  if (!request.body) return { error: apiResponse("Invalid feedback", 400) };
  const reader = request.body.getReader();
  const chunks = [];
  let size = 0;
  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > MAX_EVENT_BYTES) {
        reader.cancel().catch(() => {});
        return { error: apiResponse("Request body too large", 413) };
      }
      chunks.push(value);
    }
    const bytes = new Uint8Array(size);
    let offset = 0;
    for (const chunk of chunks) {
      bytes.set(chunk, offset);
      offset += chunk.byteLength;
    }
    const payload = JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes));
    if (!payload || Array.isArray(payload) || Object.keys(payload).length !== 2 ||
        !FEEDBACK_PAGES.has(payload.page) || !FEEDBACK_CHOICES.has(payload.answer)) {
      return { error: apiResponse("Invalid feedback", 400) };
    }
    return { page: payload.page, answer: payload.answer };
  } catch {
    return { error: apiResponse("Invalid feedback", 400) };
  } finally {
    reader.releaseLock();
  }
}


async function readBoundedJson(request, maxBytes) {
  const length = request.headers.get("Content-Length");
  if (length !== null && (!/^\d+$/.test(length) || Number(length) > maxBytes)) {
    return { error: apiResponse("Request body too large", 413) };
  }
  if (request.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase() !== "application/json") {
    return { error: apiResponse("Expected application/json", 415) };
  }
  if (!request.body) return { error: apiResponse("Invalid request", 400) };
  const reader = request.body.getReader();
  let bytes = new Uint8Array(0);
  try {
    const parts = [];
    let size = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > maxBytes) {
        reader.cancel().catch(() => {});
        return { error: apiResponse("Request body too large", 413) };
      }
      parts.push(value);
    }
    bytes = new Uint8Array(size);
    let offset = 0;
    for (const part of parts) { bytes.set(part, offset); offset += part.byteLength; }
    return { payload: JSON.parse(new TextDecoder("utf-8", { fatal: true }).decode(bytes)) };
  } catch {
    return { error: apiResponse("Invalid request", 400) };
  } finally {
    reader.releaseLock();
  }
}

function fixedTimeEqual(a, b) {
  if (typeof a !== "string" || typeof b !== "string") return false;
  let diff = a.length ^ b.length;
  for (let i = 0, n = Math.max(a.length, b.length); i < n; i++) {
    diff |= (a.charCodeAt(i) || 0) ^ (b.charCodeAt(i) || 0);
  }
  return diff === 0;
}

async function sessionSignature(secret, expires) {
  const encoding = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw", encoding.encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]
  );
  const signed = await crypto.subtle.sign("HMAC", key, encoding.encode("coping-owner-stats-v1:" + expires));
  return btoa(String.fromCharCode(...new Uint8Array(signed)))
    .replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

async function hasOwnerSession(request, secret) {
  if (!secret) return false;
  const cookie = request.headers.get("Cookie") || "";
  const match = cookie.match(/(?:^|;\s*)__Secure-coping-owner=([^;]+)/);
  if (!match) return false;
  const parts = match[1].split(".");
  if (parts.length !== 2 || !/^\d{10}$/.test(parts[0]) || !/^[A-Za-z0-9_-]{43}$/.test(parts[1])) return false;
  const expires = Number(parts[0]);
  const now = Math.floor(Date.now() / 1000);
  if (expires <= now || expires > now + OWNER_SESSION_SECONDS) return false;
  return fixedTimeEqual(parts[1], await sessionSignature(secret, expires));
}

function ownerCookie(value, maxAge) {
  return OWNER_COOKIE + "=" + value + "; Path=/api/owner-stats; HttpOnly; Secure; SameSite=Strict; Max-Age=" + maxAge;
}

export class InstallStats extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS install_stats (
        event TEXT PRIMARY KEY,
        count INTEGER NOT NULL DEFAULT 0
      )
    `);
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS daily_install_stats (
        day TEXT NOT NULL,
        event TEXT NOT NULL,
        count INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, event)
      )
    `);
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS tool_feedback (
        day TEXT NOT NULL,
        page TEXT NOT NULL,
        answer TEXT NOT NULL,
        count INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, page, answer)
      )
    `);
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS guide_actions (
        day TEXT NOT NULL,
        page TEXT NOT NULL,
        action TEXT NOT NULL,
        count INTEGER NOT NULL DEFAULT 0,
        PRIMARY KEY (day, page, action)
      )
    `);
  }

  readInstallTotals() {
    const totals = { pressed: 0, accepted: 0, installed: 0, appleFirstOpen: 0, firstOpen: 0 };
    for (const row of this.sql.exec("SELECT event, count FROM install_stats")) {
      if (Object.hasOwn(totals, row.event)) totals[row.event] = Number(row.count);
    }
    return totals;
  }

  async fetch(request) {

    if (new URL(request.url).pathname === "/guide") {
      if (request.method !== "POST") return apiResponse("Method not allowed", 405, { Allow: "POST" });
      const { payload, error } = await readBoundedJson(request, MAX_EVENT_BYTES);
      if (error) return error;
      if (!validResourceAction(payload)) {
        return apiResponse("Invalid action", 400);
      }
      const day = new Date().toISOString().slice(0, 10);
      this.sql.exec(
        "INSERT INTO guide_actions (day, page, action, count) VALUES (?, ?, ?, 1) " +
        "ON CONFLICT(day, page, action) DO UPDATE SET count = count + 1",
        day, payload.page, payload.action
      );
      return apiResponse(null, 204);
    }

    if (new URL(request.url).pathname === "/owner") {
      if (request.method !== "GET") return apiResponse("Method not allowed", 405, { Allow: "GET" });
      const feedbackByPage = Object.fromEntries([...FEEDBACK_PAGES].map(page => [page, { yes: 0, no: 0 }]));
      const guideByPage = Object.fromEntries([...FEEDBACK_PAGES].map(page => [page, { print: 0, pdf: 0 }]));
      const actionsByResource = {};
      const actionsLast180Days = {};
      const feedbackLast180Days = {};
      for (const row of this.sql.exec(`
        SELECT page, answer, SUM(count) AS count,
          SUM(CASE WHEN day >= ${RECENT_STATS_START} THEN count ELSE 0 END) AS recent
        FROM tool_feedback GROUP BY page, answer
      `)) {
        if (FEEDBACK_PAGES.has(row.page) && FEEDBACK_CHOICES.has(row.answer)) {
          feedbackByPage[row.page][row.answer] = Number(row.count);
          (feedbackLast180Days[row.page] ??= {})[row.answer] = Number(row.recent);
        }
      }
      for (const row of this.sql.exec(`
        SELECT page, action, SUM(count) AS count,
          SUM(CASE WHEN day >= ${RECENT_STATS_START} THEN count ELSE 0 END) AS recent
        FROM guide_actions GROUP BY page, action
      `)) {
        if (!RESOURCE_TARGETS.get(row.page)?.includes(row.action)) continue;
        (actionsByResource[row.page] ??= {})[row.action] = Number(row.count);
        (actionsLast180Days[row.page] ??= {})[row.action] = Number(row.recent);
        if (guideByPage[row.page] && Object.hasOwn(guideByPage[row.page], row.action)) {
          guideByPage[row.page][row.action] = Number(row.count);
        }
      }
      const feedbackLast30Days = [...this.sql.exec(
        "SELECT day, page, answer, count FROM tool_feedback WHERE day >= date('now', '-29 days') ORDER BY day DESC, page, answer"
      )].map(row => ({ day: row.day, page: row.page, answer: row.answer, count: Number(row.count) }));
      const guideLast30Days = [...this.sql.exec(
        "SELECT day, page, action, count FROM guide_actions WHERE day >= date('now', '-29 days') ORDER BY day DESC, page, action"
      )].filter(row => FEEDBACK_PAGES.has(row.page) && (row.action === "print" || row.action === "pdf"))
        .map(row => ({ day: row.day, page: row.page, action: row.action, count: Number(row.count) }));
      const installsLast180Days = {};
      for (const row of this.sql.exec(`SELECT event, SUM(count) AS count FROM daily_install_stats
        WHERE day >= ${RECENT_STATS_START} GROUP BY event`)) {
        if (INSTALL_EVENTS.has(row.event)) installsLast180Days[row.event] = Number(row.count);
      }
      const [coverage] = this.sql.exec(`
        SELECT
          (SELECT MIN(day) FROM guide_actions WHERE action NOT IN ('print', 'pdf') OR page LIKE '/practical-support/#%') AS resources,
          (SELECT MIN(day) FROM daily_install_stats) AS installs
      `);
      return Response.json({
        feedback: { byPage: feedbackByPage, last30Days: feedbackLast30Days, last180Days: feedbackLast180Days },
        guides: { byPage: guideByPage, last30Days: guideLast30Days },
        actions: { byResource: actionsByResource, last180Days: actionsLast180Days },
        installs: this.readInstallTotals(),
        installsLast180Days,
        coverage
      }, { headers: { "Cache-Control": "no-store" } });
    }

    if (new URL(request.url).pathname === "/feedback") {
      if (request.method === "POST") {
        const { page, answer, error } = await readToolFeedback(request);
        if (error) return error;
        const day = new Date().toISOString().slice(0, 10);
        this.sql.exec(
          `INSERT INTO tool_feedback (day, page, answer, count)
           VALUES (?, ?, ?, 1)
           ON CONFLICT(day, page, answer) DO UPDATE SET count = count + 1`,
          day, page, answer
        );
        return apiResponse(null, 204);
      }
      if (request.method === "GET") {
        const byPage = Object.fromEntries([...FEEDBACK_PAGES].map(page => [page, { yes: 0, no: 0 }]));
        for (const row of this.sql.exec(
          "SELECT page, answer, SUM(count) AS count FROM tool_feedback GROUP BY page, answer"
        )) {
          if (byPage[row.page] && row.answer in byPage[row.page]) {
            byPage[row.page][row.answer] = Number(row.count);
          }
        }
        const last30Days = [...this.sql.exec(
          "SELECT day, page, answer, count FROM tool_feedback WHERE day >= date('now', '-29 days') ORDER BY day DESC, page, answer"
        )].map(row => ({ day: row.day, page: row.page, answer: row.answer, count: Number(row.count) }));
        return Response.json({ byPage, last30Days }, {
          headers: { "Cache-Control": "no-store" },
        });
      }
      return apiResponse("Method not allowed", 405, { Allow: "GET, POST" });
    }

    if (request.method === "POST") {
      const { event, error } = await readInstallEvent(request);
      if (error) return error;

      this.ctx.storage.transactionSync(() => {
        this.sql.exec(
          `INSERT INTO install_stats (event, count)
           VALUES (?, 1)
           ON CONFLICT(event) DO UPDATE SET count = count + 1`,
          event
        );
        this.sql.exec(
          `INSERT INTO daily_install_stats (day, event, count)
           VALUES (date('now'), ?, 1)
           ON CONFLICT(day, event) DO UPDATE SET count = count + 1`,
          event
        );
      });
      return apiResponse(null, 204);
    }

    if (request.method === "GET") {
      return Response.json(this.readInstallTotals(), {
        headers: { "Cache-Control": "no-store" },
      });
    }

    return apiResponse("Method not allowed", 405, { Allow: "GET, POST" });
  }
}

async function forwardInstallStats(env, request) {
  try {
    return await installStatsStub(env).fetch(request);
  } catch {
    return apiResponse("Counter temporarily unavailable", 503);
  }
}

function installStatsStub(env) {
  const id = env.INSTALL_STATS.idFromName("global");
  return env.INSTALL_STATS.get(id);
}

// Preserve canonical URLs and honour an explicit device-local language choice.
const PUBLIC_LANGUAGE_PAGES = new Set(["/","/about/","/body-wont-settle/","/copyright/","/feel-low-or-shut-down/","/for-organisations/","/how-tools-are-chosen/","/mind-wont-stop/","/not-sure/","/practical-support/","/privacy/","/share/","/something-has-happened/","/too-much-at-once/","/update-history/"]);
const LANGUAGE_COOKIE = "__Host-coping-language";
function preferredLanguage(request) {
  const saved = (request.headers.get("Cookie") || "").split(";").map(x => x.trim()).find(x => x.startsWith(LANGUAGE_COOKIE + "="))?.slice(LANGUAGE_COOKIE.length + 1);
  if (saved === "en" || saved === "es") return saved;
  let best = "en", quality = 0;
  for (const entry of (request.headers.get("Accept-Language") || "").split(",")) {
    const [tag, weight] = entry.trim().split(";");
    const q = weight === undefined ? 1 : Number(weight.trim().split("=")[1]);
    if (tag && q > quality && q <= 1) { quality = q; best = tag.toLowerCase().split("-")[0]; }
  }
  return best;
}
function redirectForLanguage(request, url) {
  if (url.hostname !== "coping.tools" || !["GET","HEAD"].includes(request.method)) return null;
  const base = url.pathname.startsWith("/es/") ? url.pathname.slice(3) : url.pathname;
  if (!PUBLIC_LANGUAGE_PAGES.has(base)) return null;
  const lang = url.searchParams.get("lang");
  const headers = new Headers({"Cache-Control":"private, no-store","Vary":"Cookie, Accept-Language, Sec-Fetch-Site"});
  if (lang === "en" || lang === "es") {
    url.pathname = lang === "es" ? "/es" + base : base;
    url.searchParams.delete("lang");
    headers.set("Location",url.toString());
    headers.set("Set-Cookie",LANGUAGE_COOKIE+"="+lang+"; Path=/; Max-Age=2592000; Secure; HttpOnly; SameSite=Lax");
    return new Response(null,{status:303,headers});
  }
  if (url.pathname === "/" && request.headers.get("Sec-Fetch-Site") !== "same-origin" && preferredLanguage(request) === "es") {
    url.pathname = "/es/";
    headers.set("Location",url.toString());
    return new Response(null,{status:302,headers});
  }
  return null;
}

async function handleRequest(request, env) {
    const url = new URL(request.url);

    if (url.protocol === "http:") {
      url.protocol = "https:";
      return Response.redirect(url.toString(), 301);
    }

    if ((url.pathname === "/es-review" || url.pathname.startsWith("/es-review/")) &&
        url.pathname !== "/es-review/sw.js") {
      const suffix = url.pathname.slice("/es-review".length);
      url.pathname = suffix === "/LEEME-FUNDADEPS.txt"
        ? "/es/"
        : "/es" + (suffix || "/").replace(/^\/(offline|404)\.html$/, "/$1");
      if (/^\/es\/[a-z-]+$/.test(url.pathname) && !/^\/es\/(offline|404)$/.test(url.pathname)) {
        url.pathname += "/";
      }
      return Response.redirect(url.toString(), 308);
    }

    // Canonicalise only published pages. Leave assets, APIs and unknown paths alone.
    const page = url.pathname === "/es" ? "" :
      url.pathname.startsWith("/es/") ? url.pathname.slice(3) : url.pathname;
    if (["GET", "HEAD"].includes(request.method) && PUBLIC_LANGUAGE_PAGES.has(page + "/")) {
      url.pathname += "/";
      return Response.redirect(url.toString(), 308);
    }

    const languageResponse = redirectForLanguage(request, url);
    if (languageResponse) return languageResponse;

    if (url.pathname === "/api/guide-event") {
      if (request.method !== "POST") return apiResponse("Method not allowed", 405, { Allow: "POST" });
      if (request.headers.get("Origin") !== url.origin) return apiResponse("Forbidden", 403);
      const { payload, error } = await readBoundedJson(request, MAX_EVENT_BYTES);
      if (error) return error;
      if (!validResourceAction(payload)) {
        return apiResponse("Invalid action", 400);
      }
      // Forward only the validated action and route, never visitor headers or identifiers.
      return forwardInstallStats(env, new Request("https://install-stats.internal/guide", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ page: payload.page, action: payload.action })
      }));
    }

    if (url.pathname === "/api/owner-stats/login") {
      if (request.method !== "POST") return apiResponse("Method not allowed", 405, { Allow: "POST" });
      if (request.headers.get("Origin") !== url.origin) return apiResponse("Forbidden", 403);
      if (!env.STATS_READ_TOKEN) return apiResponse("Owner access not configured", 503);
      const { payload, error } = await readBoundedJson(request, 1024);
      if (error) return error;
      if (!payload || Array.isArray(payload) || Object.keys(payload).length !== 1 ||
          !fixedTimeEqual(payload.token, env.STATS_READ_TOKEN)) {
        return apiResponse("Incorrect statistics token", 401);
      }
      const expires = Math.floor(Date.now() / 1000) + OWNER_SESSION_SECONDS;
      const cookie = ownerCookie(expires + "." + await sessionSignature(env.STATS_READ_TOKEN, expires), OWNER_SESSION_SECONDS);
      return apiResponse(null, 204, { "Set-Cookie": cookie });
    }

    if (url.pathname === "/api/owner-stats/logout") {
      if (request.method !== "POST") return apiResponse("Method not allowed", 405, { Allow: "POST" });
      if (request.headers.get("Origin") !== url.origin) return apiResponse("Forbidden", 403);
      return apiResponse(null, 204, { "Set-Cookie": ownerCookie("", 0) });
    }

    if (url.pathname === "/api/owner-stats") {
      if (request.method !== "GET") return apiResponse("Method not allowed", 405, { Allow: "GET" });
      if (!await hasOwnerSession(request, env.STATS_READ_TOKEN)) return apiResponse("Not authorized", 401);
      return forwardInstallStats(env, new Request("https://install-stats.internal/owner", { method: "GET" }));
    }

    if (url.pathname === "/api/tool-feedback") {
      if (request.method !== "POST") {
        return apiResponse("Method not allowed", 405, { Allow: "POST" });
      }
      if (request.headers.get("Origin") !== url.origin) {
        return apiResponse("Forbidden", 403);
      }
      const { page, answer, error } = await readToolFeedback(request);
      if (error) return error;
      // Store only the page, choice and UTC day: do not forward client headers.
      return forwardInstallStats(env,
        new Request("https://install-stats.internal/feedback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ page, answer }),
        })
      );
    }

    if (url.pathname === "/api/tool-feedback-stats") {
      if (request.method !== "GET") {
        return apiResponse("Method not allowed", 405, { Allow: "GET" });
      }
      if (!env.STATS_READ_TOKEN ||
          request.headers.get("Authorization") !== `Bearer ${env.STATS_READ_TOKEN}`) {
        return apiResponse("Not found", 404);
      }
      return forwardInstallStats(env,
        new Request("https://install-stats.internal/feedback", { method: "GET" })
      );
    }

    if (url.pathname === "/api/install-event") {
      if (request.method !== "POST") {
        return apiResponse("Method not allowed", 405, { Allow: "POST" });
      }

      if (request.headers.get("Origin") !== url.origin) {
        return apiResponse("Forbidden", 403);
      }

      const { event, error } = await readInstallEvent(request);
      if (error) return error;

      // Forward only the validated aggregate event, without visitor headers.
      return forwardInstallStats(env,
        new Request("https://install-stats.internal/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ event }),
        })
      );
    }

    if (url.pathname === "/api/install-stats") {
      if (request.method !== "GET") {
        return apiResponse("Method not allowed", 405, { Allow: "GET" });
      }
      // No read token configured: the statistics endpoint is private by default.
      // A maintainer can configure STATS_READ_TOKEN as a Cloudflare Worker secret.
      if (!env.STATS_READ_TOKEN ||
          request.headers.get("Authorization") !== `Bearer ${env.STATS_READ_TOKEN}`) {
        return apiResponse("Not found", 404);
      }

      return forwardInstallStats(env,
        new Request("https://install-stats.internal/", { method: "GET" })
      );
    }

    // A 304 must not pair an old cached HTML body with a new CSP nonce.
    // Fetch complete HTML so its body and policy are generated together.
    const lastSegment = url.pathname.split("/").pop();
    if (!lastSegment || !lastSegment.includes(".") || lastSegment.endsWith(".html")) {
      const headers = new Headers(request.headers);
      headers.delete("If-None-Match");
      headers.delete("If-Modified-Since");
      return env.ASSETS.fetch(new Request(request, { headers }));
    }
    return env.ASSETS.fetch(request);
}

export default {
  async fetch(request, env) {
    const response = await handleRequest(request, env);
    const url = new URL(request.url);
    if (url.protocol !== "https:") {
      return response;
    }

    const headers = new Headers(response.headers);
    if (url.hostname === "coping.tools" && (url.pathname === "/" || url.pathname === "/es/")) {
      const vary = headers.get("Vary");
      headers.set("Vary", [vary, "Cookie", "Accept-Language", "Sec-Fetch-Site"].filter(Boolean).join(", "));
      if (response.ok) headers.set("Content-Language", url.pathname === "/es/" ? "es" : "en");
    }
    // Apply the same CSP on previews; restrict the longer HTTPS commitment
    // to the production hostname, without includeSubDomains or preload.
    if (url.hostname === "coping.tools") {
      headers.set("Strict-Transport-Security", "max-age=15552000");
    }
    headers.set("X-Content-Type-Options", "nosniff");
    headers.set("X-Frame-Options", "DENY");
    headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
    headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=()");
    const isHTML = headers.get("Content-Type")?.toLowerCase().includes("text/html");
    if (isHTML) headers.set("Content-Type", "text/html; charset=utf-8");
    if (url.hostname === "coping.tools" && response.ok && !isHTML &&
        (url.pathname.startsWith("/assets/") || url.pathname.startsWith("/es/assets/"))) {
      headers.set("Cache-Control", "public, max-age=31536000, immutable");
    }
    if (url.pathname === "/sw.js" || url.pathname === "/es/sw.js" || url.pathname === "/manifest.webmanifest" || url.pathname === "/es/manifest.webmanifest") headers.set("Cache-Control", "no-cache");
    const isOwnerDashboard = isHTML && (
      url.pathname === "/private-stats/" ||
      url.pathname === "/private-stats" ||
      url.pathname === "/private-stats/index.html"
    );
    // Private statistics are for the maintainer, not part of the audience:
    // prevent Cloudflare's automatic Web Analytics beacon from executing here.
    // The site's normal policy permits the beacon, so this must be route-specific.
    // Keep external analytics scripts off the allowlist and do not grant them
    // a nonce via the normal HTMLRewriter on this page.
    if (isOwnerDashboard) {
      headers.set("Cache-Control", "private, no-store, no-transform");
      headers.set("X-Robots-Tag", "noindex, nofollow, noarchive");
      headers.set("Referrer-Policy", "no-referrer");
      headers.set("Content-Security-Policy", [
        "default-src 'none'",
        "script-src 'self' https://challenges.cloudflare.com",
        "script-src-elem 'self' https://challenges.cloudflare.com",
        "script-src-attr 'none'",
        "connect-src 'self' https://challenges.cloudflare.com",
        "style-src 'self'",
        "font-src 'self'",
        "img-src 'self' data:",
        "frame-src https://challenges.cloudflare.com",
        "worker-src 'none'",
        "manifest-src 'none'",
        "object-src 'none'",
        "base-uri 'none'",
        "frame-ancestors 'none'",
        "form-action 'none'"
      ].join("; "));
      headers.delete("Content-Security-Policy-Report-Only");
      headers.delete("ETag");
      headers.delete("Last-Modified");
      headers.delete("Content-Length");
      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers,
      });
    }
    const nonce = isHTML ? btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(24)))) : null;
    headers.set("Content-Security-Policy", contentSecurityPolicy(nonce));
    headers.delete("Content-Security-Policy-Report-Only");
    if (isHTML) {
      // Keep CSP nonce and body together; do not enable edge caching of HTML.
      // The production response policy permits browser caching of public pages.
      headers.set("Cache-Control", url.hostname === "coping.tools" && response.ok
        ? "public, max-age=3600, stale-while-revalidate=86400"
        : "private, no-cache");
      headers.delete("ETag");
      headers.delete("Last-Modified");
      headers.delete("Content-Length");
    }
    const secured = new Response(response.body, {
      status: response.status,
      statusText: response.statusText,
      headers,
    });
    if (!isHTML || !response.body) return secured;
    return new HTMLRewriter()
      .on("script", { element(element) { element.setAttribute("nonce", nonce); } })
      .transform(secured);
  },
};
