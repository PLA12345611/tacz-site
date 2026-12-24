// 本地 Node 测试：模拟 ASSETS / DB，验证 worker 路由、蜜罐、日志字段
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const PUBLIC = path.join(ROOT, "public");
const worker = (await import(path.join(ROOT, "worker/index.js"))).default;

const TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".txt": "text/plain; charset=utf-8",
  ".xml": "application/xml; charset=utf-8",
};

const inserts = [];
const env = {
  ASSETS: {
    async fetch(request) {
      const u = new URL(request.url);
      let p = decodeURIComponent(u.pathname);
      if (p === "/") p = "/index.html";
      const f = path.join(PUBLIC, p);
      if (!f.startsWith(PUBLIC) || !fs.existsSync(f) || fs.statSync(f).isDirectory()) {
        return new Response("Not Found", { status: 404 });
      }
      return new Response(fs.readFileSync(f), {
        status: 200,
        headers: { "content-type": TYPES[path.extname(f)] || "application/octet-stream" },
      });
    },
  },
  DB: {
    prepare(sql) {
      return {
        bind(...vals) {
          return {
            async run() {
              inserts.push({ sql, vals });
              return { success: true };
            },
          };
        },
      };
    },
  },
};

const pending = [];
const ctx = { waitUntil(p) { pending.push(p); } };

async function call(p, headers = {}) {
  const req = new Request("https://tacz-site.example.workers.dev" + p, { headers });
  req.cf = {
    country: "US", city: "Ashburn", region: "Virginia",
    asn: 13335, asOrganization: "Cloudflare", colo: "IAD",
    httpProtocol: "HTTP/2", tlsVersion: "TLSv1.3",
  };
  const resp = await worker.fetch(req, env, ctx);
  const body = await resp.text();
  return { status: resp.status, type: resp.headers.get("content-type") || "", body };
}

const UA = {
  google: "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
  gpt: "Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko); compatible; GPTBot/1.2; +https://openai.com/gptbot",
  curl: "curl/8.5.0",
  chrome: "Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36",
};

const cases = [
  ["/", { "user-agent": UA.chrome }, 200, "TaCZ 模组小站"],
  ["/mods.json", { "user-agent": UA.chrome }, 200, '"mods"'],
  ["/.env", { "user-agent": UA.curl }, 200, "APP_ENV=production"],
  ["/.git/config", { "user-agent": UA.curl }, 200, "repositoryformatversion"],
  ["/game/77", { "user-agent": UA.google }, 200, "页面维护中"],
  ["/wp-login.php", { "user-agent": UA.curl }, 200, "wp-submit"],
  ["/admin", { "user-agent": UA.gpt }, 200, "Site Admin"],
  ["/backup.zip", { "user-agent": UA.curl }, 200, ""],
  ["/nope-xyz", { "user-agent": UA.google }, 404, "404"],
  ["/robots.txt", { "user-agent": UA.google }, 200, "Sitemap"],
  ["/sitemap.xml", { "user-agent": UA.google }, 200, "urlset"],
  ["/llms.txt", { "user-agent": UA.gpt }, 200, "TaCZ 模组小站"],
  ["/1d1ec2aa9bfadd9f4e63b53fa569cc15.txt", { "user-agent": UA.curl }, 200, "1d1ec2aa9bfadd9f4e63b53fa569cc15"],
  ["/about.html", { "user-agent": UA.chrome }, 200, "关于本站"],
  ["/trap/.env", { "user-agent": UA.gpt }, 200, "APP_ENV=production"],
  ["/trap/dataset/corpus-2026.jsonl", { "user-agent": UA.curl }, 200, "FAKE DATA FOR HONEYPOT"],
  ["/api/internal/token", { "user-agent": UA.curl }, 200, "int_fake"],
];

let fail = 0;
for (const [p, h, wantStatus, wantText] of cases) {
  const r = await call(p, h);
  const ok = r.status === wantStatus && r.body.includes(wantText);
  if (!ok) fail++;
  console.log(`${ok ? "PASS" : "FAIL"} ${String(r.status).padEnd(4)} ${p.padEnd(42)} ${r.type}`);
}

await Promise.all(pending);
console.log(`\nhits logged: ${inserts.length} (expected ${cases.length})`);
if (inserts.length !== cases.length) fail++;

const cols = ["ts", "epoch", "method", "host", "path", "query", "ua", "ip", "country", "city", "region", "asn", "as_org", "colo", "referer", "accept", "lang", "ch_ua", "proto", "tls", "bot_score", "verified_bot", "status", "kind", "ua_class", "extra", "rule_state"];
for (const row of inserts.slice(0, 3)) {
  const obj = {};
  cols.forEach((c, i) => { obj[c] = row.vals[i]; });
  console.log(JSON.stringify({ path: obj.path, ua_class: obj.ua_class, kind: obj.kind, status: obj.status, country: obj.country }));
}

const byClass = {};
for (const row of inserts) {
  const c = row.vals[cols.indexOf("ua_class")];
  byClass[c] = (byClass[c] || 0) + 1;
}
console.log("ua_class summary:", JSON.stringify(byClass));
const disallowed = inserts.filter((r) => r.vals[cols.indexOf("rule_state")] === "robots-disallowed");
console.log("robots-disallowed rows:", disallowed.length, disallowed.map((r) => r.vals[cols.indexOf("path")]));
console.log(fail ? `\n${fail} FAILURES` : "\nALL PASS");
process.exit(fail ? 1 : 0);
