// Runs server/worker.js on this PC for tests: node server/dev_server.mjs <port> <private key hex> <admin token>
// The keys live in memory only (a plain Map standing in for the KV namespace).
import http from "node:http";
import worker from "./worker.js";

const [port, privateKey, adminToken] = process.argv.slice(2);
const store = new Map();
const LICENSES = {
  async get(k) { return store.has(k) ? store.get(k) : null; },
  async put(k, v) { store.set(k, v); },
  async delete(k) { store.delete(k); },
  async list({ prefix }) {
    return { keys: [...store.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true };
  },
};
const env = { LICENSES, PRIVATE_KEY: privateKey, ADMIN_TOKEN: adminToken };

http.createServer(async (req, res) => {
  const chunks = [];
  for await (const c of req) chunks.push(c);
  const body = chunks.length ? Buffer.concat(chunks) : undefined;
  const r = new Request(`http://127.0.0.1:${port}${req.url}`, { method: req.method, headers: req.headers, body });
  const out = await worker.fetch(r, env);
  res.writeHead(out.status, Object.fromEntries(out.headers));
  res.end(Buffer.from(await out.arrayBuffer()));
}).listen(Number(port), "127.0.0.1", () => console.log(`listening ${port}`));
