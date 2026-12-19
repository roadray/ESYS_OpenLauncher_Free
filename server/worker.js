// ESYS_OpenLauncher_Free approval server (Cloudflare Worker + KV), for EXE builds made with
// installer\Build-EXE.ps1 -RequireLicense. Deployed by installer\license_tool.py deploy.
//
//   POST /v1/license        {key, pc}   the launcher / setup: binds an unused key to this PC (pc = hash of BIOS +
//                                       disk ids), then returns a signed token with the key's current last day.
//                                       A key bound to another PC is refused; the same PC may reinstall.
//   /v1/admin/*  (Authorization: Bearer ADMIN_TOKEN)  issue, set (period, release PC, revoke), get, list
//
// Secrets (wrangler secret put): PRIVATE_KEY (64 hex, the Ed25519 seed; its public key is in the build),
// ADMIN_TOKEN. KV namespace binding: LICENSES. Tokens are signed so the launcher can trust a saved one offline.

const ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";

function json(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" },
  });
}

function hexToBytes(hex) {
  const out = new Uint8Array(hex.length / 2);
  for (let i = 0; i < out.length; i++) out[i] = parseInt(hex.substr(i * 2, 2), 16);
  return out;
}

function b64(bytes) {
  let s = "";
  for (const b of bytes) s += String.fromCharCode(b);
  return btoa(s);
}

function today() {
  const d = new Date();
  return d.getUTCFullYear() * 10000 + (d.getUTCMonth() + 1) * 100 + d.getUTCDate();
}

function normKey(key) {
  const k = String(key || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  if (!k.startsWith("EOLF") || k.length !== 20) return "";
  return "EOLF-" + k.slice(4, 8) + "-" + k.slice(8, 12) + "-" + k.slice(12, 16) + "-" + k.slice(16, 20);
}

function normPc(pc) {
  const p = String(pc || "").toUpperCase().replace(/[^A-Z0-9]/g, "");
  return p.length === 20 ? p : "";
}

function newKey() {
  const r = new Uint8Array(16);
  crypto.getRandomValues(r);
  let s = "";
  for (const b of r) s += ALPHABET[b % 32];
  return normKey("EOLF" + s);
}

function validDay(v) {
  const n = Number(v);
  if (n === 0) return 0;
  if (!Number.isInteger(n) || n < 20000101 || n > 99991231) return null;
  return n;
}

let signingKey = null;
async function sign(env, text) {
  if (!signingKey) {
    // PKCS#8 wrapper for a raw Ed25519 seed
    const prefix = hexToBytes("302e020100300506032b657004220420");
    const seed = hexToBytes(String(env.PRIVATE_KEY || "").trim());
    if (seed.length !== 32) throw new Error("PRIVATE_KEY is not set");
    const pkcs8 = new Uint8Array(48);
    pkcs8.set(prefix);
    pkcs8.set(seed, 16);
    signingKey = await crypto.subtle.importKey("pkcs8", pkcs8, { name: "Ed25519" }, false, ["sign"]);
  }
  const sig = await crypto.subtle.sign({ name: "Ed25519" }, signingKey, new TextEncoder().encode(text));
  return b64(new Uint8Array(sig));
}

async function getRec(env, key) {
  const raw = await env.LICENSES.get("k:" + key);
  return raw ? JSON.parse(raw) : null;
}

async function putRec(env, key, rec) {
  await env.LICENSES.put("k:" + key, JSON.stringify(rec));
}

async function token(env, key, rec) {
  const payload = JSON.stringify({ k: key, pc: rec.pc, until: rec.until, today: today(), t: Date.now() });
  const body = b64(new TextEncoder().encode(payload));
  return body + "." + (await sign(env, payload));
}

async function license(req, env) {
  let body;
  try {
    body = await req.json();
  } catch {
    return json({ error: "bad_request" }, 400);
  }
  const key = normKey(body.key);
  const pc = normPc(body.pc);
  if (!key || !pc) return json({ error: "bad_request" }, 400);
  const rec = await getRec(env, key);
  if (!rec) return json({ error: "unknown_key" }, 404);
  if (rec.revoked) return json({ error: "revoked" }, 403);
  if (rec.pc && rec.pc !== pc) return json({ error: "other_pc" }, 409);
  const now = new Date().toISOString();
  if (!rec.pc) {
    rec.pc = pc;
    rec.activated = now;
  }
  rec.seen = now;
  await putRec(env, key, rec);
  return json({ ok: true, until: rec.until, token: await token(env, key, rec) });
}

function adminOk(req, env) {
  const want = String(env.ADMIN_TOKEN || "");
  const got = (req.headers.get("authorization") || "").replace(/^Bearer\s+/i, "");
  if (want.length < 16 || got.length !== want.length) return false;
  let diff = 0;
  for (let i = 0; i < want.length; i++) diff |= want.charCodeAt(i) ^ got.charCodeAt(i);
  return diff === 0;
}

async function admin(req, env, path) {
  if (!adminOk(req, env)) return json({ error: "unauthorized" }, 401);
  const body = req.method === "POST" ? await req.json().catch(() => ({})) : {};
  const url = new URL(req.url);
  if (path === "/v1/admin/issue") {
    const until = validDay(body.until ?? 0);
    if (until === null) return json({ error: "bad_until" }, 400);
    let key = newKey();
    while (await getRec(env, key)) key = newKey();
    const rec = { until, pc: "", note: String(body.note || "").slice(0, 200), created: new Date().toISOString() };
    await putRec(env, key, rec);
    return json({ key, ...rec });
  }
  const key = normKey(body.key || url.searchParams.get("key"));
  if (path === "/v1/admin/list") {
    const out = [];
    let cursor;
    do {
      const page = await env.LICENSES.list({ prefix: "k:", cursor });
      for (const k of page.keys) out.push({ key: k.name.slice(2), ...(await getRec(env, k.name.slice(2))) });
      cursor = page.list_complete ? undefined : page.cursor;
    } while (cursor);
    return json({ keys: out });
  }
  if (!key) return json({ error: "bad_key" }, 400);
  const rec = await getRec(env, key);
  if (!rec) return json({ error: "unknown_key" }, 404);
  if (path === "/v1/admin/get") return json({ key, ...rec });
  if (path === "/v1/admin/set") {
    if ("until" in body) {
      const until = validDay(body.until);
      if (until === null) return json({ error: "bad_until" }, 400);
      rec.until = until;
    }
    if (body.release_pc) {
      rec.pc = "";
      delete rec.activated;
    }
    if ("revoked" in body) rec.revoked = !!body.revoked;
    if ("note" in body) rec.note = String(body.note || "").slice(0, 200);
    rec.changed = new Date().toISOString();
    await putRec(env, key, rec);
    return json({ key, ...rec });
  }
  if (path === "/v1/admin/delete") {
    await env.LICENSES.delete("k:" + key);
    return json({ key, deleted: true });
  }
  return json({ error: "not_found" }, 404);
}

export default {
  async fetch(req, env) {
    const path = new URL(req.url).pathname.replace(/\/+$/, "");
    try {
      if (path === "/v1/license" && req.method === "POST") return await license(req, env);
      if (path.startsWith("/v1/admin/")) return await admin(req, env, path);
      if (path === "" || path === "/v1") return json({ service: "ESYS_OpenLauncher_Free approval", today: today() });
      return json({ error: "not_found" }, 404);
    } catch (e) {
      return json({ error: "server_error" }, 500);
    }
  },
};
