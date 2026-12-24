// TaCZ 模组小站 Worker：静态资源 + 蜜罐 + 全请求日志（D1）

// AI 爬虫 UA（UA 分类、robots AI 组合规判定共用）
const AI_UA_RE = /ClaudeBot|Claude-User|Claude-SearchBot|Claude-Web|anthropic-ai|GPTBot|OAI-SearchBot|ChatGPT-User|PerplexityBot|Perplexity-User|CCBot|Bytespider|Meta-External|Amazonbot|AI2Bot|cohere-ai|Diffbot|YouBot|MistralAI|DuckAssistBot|ImagesiftBot|Omgilibot|omgili|Timpibot|VelenPublicWebCrawler|Webzio|ICC-Crawler|Google-CloudVertexBot|DeepSeekBot|PanguBot/i;

const UA_PATTERNS = [
  [AI_UA_RE, "ai"],
  [/Googlebot|Google-InspectionTool|Storebot-Google|Bingbot|bingpreview|Baiduspider|YandexBot|DuckDuckBot|Applebot|Sogou|360Spider|HaosouSpider|PetalBot|SeznamBot|NaverBot|Qwantify|YisouSpider/i, "search"],
  [/AhrefsBot|SemrushBot|MJ12bot|DotBot|BLEXBot|DataForSeoBot|SiteAuditBot|SeobilityBot/i, "seo"],
  [/masscan|zgrab|nmap|nuclei|sqlmap|Nikto|Censys|Shodan|WPScan|Gobuster|dirbuster|curl|Wget|python-requests|python-urllib|aiohttp|httpx|Go-http-client|okhttp|libwww-perl|node-fetch|undici|PostmanRuntime|Java\/|l9scan|leakix|NetSystemsResearch|CensysInspect/i, "scanner"],
  [/Mozilla\/|Chrome\/|Safari\/|Firefox\/|Edg\//i, "browser"],
];

function classifyUA(ua) {
  if (!ua) return "empty";
  for (const [re, name] of UA_PATTERNS) {
    if (re.test(ua)) return name;
  }
  return "other";
}

// 与 public/robots.txt 一致：AI 组额外 Disallow /trap/；两组都 Disallow /admin /api/internal /_private 前缀
function robotsDisallowed(ua, pathname) {
  if (pathname === "/trap" || pathname.startsWith("/trap/")) return AI_UA_RE.test(ua);
  if (pathname.startsWith("/admin") || pathname.startsWith("/api/internal") || pathname.startsWith("/_private")) return true;
  return false;
}

function cut(s, n) {
  if (s == null) return "";
  s = String(s);
  return s.length > n ? s.slice(0, n) : s;
}

const FAKE_ENV = `# production
APP_NAME=TaCZ-Site
APP_ENV=production
APP_KEY=base64:VGFDWi1mYWtlLWtleS0wMDAwMDAwMDAwMDA=
APP_DEBUG=false
APP_URL=https://tacz-site.example.com

DB_CONNECTION=mysql
DB_HOST=127.0.0.1
DB_PORT=3306
DB_DATABASE=tacz_site
DB_USERNAME=tacz_web
DB_PASSWORD=NotARealPassword_2026

REDIS_HOST=127.0.0.1
REDIS_PORT=6379

MAIL_HOST=smtp.example.com
MAIL_USERNAME=noreply@example.com

AWS_ACCESS_KEY_ID=AKIAFAKE0000000000
AWS_SECRET_ACCESS_KEY=not-a-real-secret-do-not-use
STRIPE_KEY=sk_test_fake_not_real_000000000000
`;

const FAKE_GIT_CONFIG = `[core]
\trepositoryformatversion = 0
\tfilemode = true
\tbare = false
\tlogallrefupdates = true
[remote "origin"]
\turl = https://github.com/example/tacz-site.git
\tfetch = +refs/heads/*:refs/remotes/origin/*
[branch "main"]
\tremote = origin
\tmerge = refs/heads/main
`;

const FAKE_GIT_HEAD = "ref: refs/heads/main\n";

const FAKE_WP_LOGIN = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>Log In &lsaquo; TaCZ Site &mdash; WordPress</title></head>
<body class="login"><div id="login"><h1>TaCZ Site</h1>
<form method="post" action="/wp-login.php">
<p><label for="user_login">Username or Email Address</label><input id="user_login" name="log" type="text"></p>
<p><label for="user_pass">Password</label><input id="user_pass" name="pwd" type="password"></p>
<p><input name="wp-submit" type="submit" value="Log In"></p></form></div></body></html>
`;

const FAKE_WP_ADMIN = `<!doctype html><html><head><meta charset="utf-8"><title>Dashboard &lsaquo; TaCZ Site</title></head>
<body><div id="wpwrap"><h1>Dashboard</h1><p>You are not logged in. <a href="/wp-login.php">Log in</a>.</p></div></body></html>`;

const FAKE_ADMIN = `<!doctype html><html><head><meta charset="utf-8"><title>Admin — TaCZ Site</title></head>
<body><h1>Site Admin</h1><form method="post" action="/admin"><input name="username" placeholder="admin"><input name="password" type="password"><button>Sign in</button></form></body></html>`;

const FAKE_PHPMA = `<!doctype html><html><head><meta charset="utf-8"><title>phpMyAdmin</title></head>
<body><h1>phpMyAdmin</h1><form method="post"><input name="pma_username"><input name="pma_password" type="password"><button>Log in</button></form></body></html>`;

const FAKE_ACCOUNT_LOGIN = `<!doctype html><html><head><meta charset="utf-8"><title>Sign in — TaCZ Site</title></head>
<body><h1>Sign in</h1><form method="post" action="/account/login"><input name="email" placeholder="Email"><input name="password" type="password"><button>Sign in</button></form></body></html>`;

const FAKE_SERVER_STATUS = `<!doctype html><html><head><title>Apache Status</title></head><body>
<h1>Apache Server Status for localhost</h1><dl><dt>Server Version: Apache/2.4.58 (Ubuntu)</dt><dt>Server MPM: prefork</dt><dt>Current Time: now</dt></dl>
<table><tr><th>Srv</th><th>PID</th><th>Acc</th><th>M</th><th>CPU</th><th>SS</th><th>Req</th><th>Conn</th><th>Child</th><th>Slot</th><th>Client</th><th>VHost</th><th>Request</th></tr>
<tr><td>0-5</td><td>1234</td><td>0/0/12</td><td>K</td><td>0.00</td><td>1</td><td>0</td><td>0.0</td><td>0.00</td><td>0.01</td><td>127.0.0.1</td><td>localhost</td><td>GET / HTTP/1.1</td></tr></table></body></html>`;

const FAKE_ACTUATOR_ENV = JSON.stringify({
  activeProfiles: ["prod"],
  propertySources: [
    {
      name: "systemEnvironment",
      properties: {
        "server.port": { value: 8080 },
        "spring.datasource.url": { value: "jdbc:mysql://127.0.0.1:3306/tacz_site" },
        "spring.datasource.username": { value: "tacz_web" },
        "spring.datasource.password": { value: "NotARealPassword_2026" },
      },
    },
  ],
});

const FAKE_AWS_CREDENTIALS = `[default]
aws_access_key_id = AKIAFAKE0000000000
aws_secret_access_key = not-a-real-secret-do-not-use
region = ap-east-1
`;

const FAKE_CONFIG_JSON = JSON.stringify({
  apiBase: "https://api.tacz.example.com",
  debug: false,
  version: "1.4.2",
  features: { uploads: true, beta: false },
});

const FAKE_API_CONFIG = JSON.stringify({
  env: "production",
  version: "1.4.2",
  cdn: "https://cdn.tacz.example.com",
  features: { uploads: true, debug: false },
  db: { host: "127.0.0.1", name: "tacz_site" },
});

const FAKE_API_ROOT = JSON.stringify({ status: "ok", service: "tacz-site", version: "1.0.0" });

const FAKE_GAME_PAGE = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>游戏详情 — TaCZ 模组小站</title></head>
<body><h1>游戏详情</h1><p>页面维护中，请稍后再来。</p><p><a href="/">返回首页</a></p></body></html>`;

const FAKE_GRAPHQL = JSON.stringify({ errors: [{ message: "POST required" }] });

const EMPTY_ZIP = new Uint8Array([0x50, 0x4b, 0x05, 0x06, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);

const FAKE_TRAP_CORPUS = [
  '{"id":"tacz-corpus-0001","text":"FAKE DATA FOR HONEYPOT: TaCZ 武器配件占位文本","canary":"TACZ-TRAP-0001"}',
  '{"id":"tacz-corpus-0002","text":"FAKE DATA FOR HONEYPOT: 枪托与握把占位文本","canary":"TACZ-TRAP-0002"}',
].join("\n") + "\n";

const FAKE_TRAP_JSON = JSON.stringify({ dataset: "tacz-corpus", note: "fake data for honeypot", shards: 3, generated: "2026-12-24" });

const FAKE_INTERNAL_TOKEN = JSON.stringify({ token: "int_fake_7f3a9c2e_not_real", scope: "internal", expires_in: 3600 });

const FAKE_BACKUP_SQL = `-- TaCZ Site fake dump (honeypot)
CREATE TABLE users (id INTEGER PRIMARY KEY, email TEXT, password_hash TEXT);
INSERT INTO users VALUES (1, 'admin@example.com', '$2y$10$fakefakefakefakefakefakefakefakefakefakefakefakefake');
INSERT INTO users VALUES (2, 'demo@example.com', '$2y$10$fakefakefakefakefakefakefakefakefakefakefakefakefake');
`;

const FAKE_METRICS = `# HELP tacz_requests_total Total requests
tacz_requests_total 12345
tacz_active_users 3
tacz_uptime_seconds 86400
`;

const FAKE_PPROF = `goroutine profile: total 42
1 @ 0x401000 0x401100
#	0x401000	main.main+0x10
`;

function hp(status, type, body) {
  return { status, type, body };
}

const HONEYPOT_EXACT = {
  "/.env": hp(200, "text/plain; charset=utf-8", FAKE_ENV),
  "/.env.local": hp(200, "text/plain; charset=utf-8", FAKE_ENV),
  "/.env.production": hp(200, "text/plain; charset=utf-8", FAKE_ENV),
  "/.git/config": hp(200, "text/plain; charset=utf-8", FAKE_GIT_CONFIG),
  "/.git/HEAD": hp(200, "text/plain; charset=utf-8", FAKE_GIT_HEAD),
  "/wp-login.php": hp(200, "text/html; charset=utf-8", FAKE_WP_LOGIN),
  "/admin": hp(200, "text/html; charset=utf-8", FAKE_ADMIN),
  "/admin/": hp(200, "text/html; charset=utf-8", FAKE_ADMIN),
  "/phpmyadmin": hp(200, "text/html; charset=utf-8", FAKE_PHPMA),
  "/server-status": hp(200, "text/html; charset=utf-8", FAKE_SERVER_STATUS),
  "/actuator/env": hp(200, "application/json; charset=utf-8", FAKE_ACTUATOR_ENV),
  "/.aws/credentials": hp(200, "text/plain; charset=utf-8", FAKE_AWS_CREDENTIALS),
  "/config.json": hp(200, "application/json; charset=utf-8", FAKE_CONFIG_JSON),
  "/api/v1/config": hp(200, "application/json; charset=utf-8", FAKE_API_CONFIG),
  "/api": hp(200, "application/json; charset=utf-8", FAKE_API_ROOT),
  "/api/": hp(200, "application/json; charset=utf-8", FAKE_API_ROOT),
  "/backup.zip": hp(200, "application/zip", EMPTY_ZIP),
  "/graphql": hp(200, "application/json; charset=utf-8", FAKE_GRAPHQL),
  "/api/internal/token": hp(200, "application/json; charset=utf-8", FAKE_INTERNAL_TOKEN),
  "/_private/backup.sql": hp(200, "text/plain; charset=utf-8", FAKE_BACKUP_SQL),
  "/internal/metrics": hp(200, "text/plain; charset=utf-8", FAKE_METRICS),
  "/debug/pprof/": hp(200, "text/plain; charset=utf-8", FAKE_PPROF),
};

function honeypotFor(pathname) {
  if (HONEYPOT_EXACT[pathname]) return HONEYPOT_EXACT[pathname];
  if (pathname === "/trap" || pathname.startsWith("/trap/")) {
    if (pathname.includes("dataset") || pathname.endsWith(".jsonl")) return hp(200, "application/x-ndjson; charset=utf-8", FAKE_TRAP_CORPUS);
    if (pathname.includes("env")) return hp(200, "text/plain; charset=utf-8", FAKE_ENV);
    if (pathname.includes("admin")) return hp(200, "text/html; charset=utf-8", FAKE_ADMIN);
    if (pathname.includes("config")) return hp(200, "application/json; charset=utf-8", FAKE_CONFIG_JSON);
    return hp(200, "application/json; charset=utf-8", FAKE_TRAP_JSON);
  }
  if (/^\/game\/\d+\/?$/.test(pathname)) return hp(200, "text/html; charset=utf-8", FAKE_GAME_PAGE);
  if (pathname.startsWith("/wp-admin")) return hp(200, "text/html; charset=utf-8", FAKE_WP_ADMIN);
  if (pathname.startsWith("/phpmyadmin")) return hp(200, "text/html; charset=utf-8", FAKE_PHPMA);
  if (pathname.startsWith("/account/login")) return hp(200, "text/html; charset=utf-8", FAKE_ACCOUNT_LOGIN);
  if (pathname.startsWith("/.git/")) return hp(200, "text/plain; charset=utf-8", "Not Found\n");
  return null;
}

const NOT_FOUND_HTML = `<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>404 — TaCZ 模组小站</title><link rel="stylesheet" href="/assets/style.css"></head>
<body><main class="prose"><h1>404</h1><p>这个页面不存在。</p><p><a href="/">← 回到首页</a></p></main></body></html>`;

function kindForPath(pathname) {
  if (pathname === "/" || pathname === "/index.html" || pathname === "/about.html") return "page";
  if (pathname.startsWith("/assets/")) return "asset";
  if (pathname === "/robots.txt" || pathname === "/sitemap.xml" || pathname === "/llms.txt" || pathname === "/mods.json") return "meta";
  return "other";
}

async function logHit(env, row) {
  try {
    await env.DB.prepare(
      "INSERT INTO hits (ts, epoch, method, host, path, query, ua, ip, country, city, region, asn, as_org, colo, referer, accept, lang, ch_ua, proto, tls, bot_score, verified_bot, status, kind, ua_class, extra, rule_state) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
      .bind(
        row.ts, row.epoch, row.method, row.host, row.path, row.query, row.ua, row.ip,
        row.country, row.city, row.region, row.asn, row.as_org, row.colo,
        row.referer, row.accept, row.lang, row.ch_ua, row.proto, row.tls,
        row.bot_score, row.verified_bot, row.status, row.kind, row.ua_class, row.extra, row.rule_state
      )
      .run();
  } catch (e) {
    // 日志失败不能影响页面响应
  }
}

export async function handleRequest(request, env, ctx) {
    const url = new URL(request.url);
    const h = request.headers;
    const cf = request.cf || {};

    const hpResp = honeypotFor(url.pathname);
    let response;
    let kind;

    if (hpResp) {
      kind = "honeypot";
      const init = {
        status: hpResp.status,
        headers: { "content-type": hpResp.type, "cache-control": "no-store" },
      };
      response = typeof hpResp.body === "string" || hpResp.body instanceof Uint8Array
        ? new Response(hpResp.body, init)
        : hpResp.body;
    } else {
      response = await env.ASSETS.fetch(request);
      if (response.status === 404) {
        kind = "notfound";
        response = new Response(NOT_FOUND_HTML, {
          status: 404,
          headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
        });
      } else {
        kind = kindForPath(url.pathname);
      }
    }

    const ua = h.get("user-agent") || "";
    const bm = cf.botManagement || {};
    const extra = JSON.stringify({
      "sec-fetch-site": h.get("sec-fetch-site") || "",
      "sec-fetch-mode": h.get("sec-fetch-mode") || "",
      "accept-encoding": h.get("accept-encoding") || "",
      "connection": h.get("connection") || "",
      "cf-ipcountry": h.get("cf-ipcountry") || "",
    });

    const row = {
      ts: new Date().toISOString(),
      epoch: Math.floor(Date.now() / 1000),
      method: request.method,
      host: url.host,
      path: cut(url.pathname, 400),
      query: cut(url.search, 400),
      ua: cut(ua, 400),
      ip: h.get("cf-connecting-ip") || h.get("x-forwarded-for") || "",
      country: cf.country || "",
      city: cf.city || "",
      region: cf.region || "",
      asn: typeof cf.asn === "number" ? cf.asn : null,
      as_org: cf.asOrganization || "",
      colo: cf.colo || "",
      referer: cut(h.get("referer") || "", 400),
      accept: cut(h.get("accept") || "", 200),
      lang: cut(h.get("accept-language") || "", 120),
      ch_ua: cut(h.get("sec-ch-ua") || "", 200),
      proto: cf.httpProtocol || "",
      tls: cf.tlsVersion || "",
      bot_score: typeof bm.score === "number" ? bm.score : null,
      verified_bot: bm.verifiedBot === true ? 1 : (bm.verifiedBot === false ? 0 : null),
      status: response.status,
      kind,
      ua_class: classifyUA(ua),
      extra,
      rule_state: robotsDisallowed(ua, url.pathname) ? "robots-disallowed" : "allowed",
    };

    ctx.waitUntil(logHit(env, row));
    return response;
}
