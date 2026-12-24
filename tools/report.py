#!/usr/bin/env python3
"""从 Cloudflare D1 拉取 hits 日志并生成分类汇总 markdown。"""
import argparse
import collections
import datetime
import json
import os
import re
import sys
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent


def load_env():
    env = dict(os.environ)
    f = ROOT / "tools" / "cf.env"
    if f.exists():
        for line in f.read_text().splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env.setdefault(k.strip(), v.strip())
    return env


def d1_query(env, sql, params=None):
    account = env["CF_ACCOUNT_ID"]
    token = env["CF_API_TOKEN"]
    dbid = env["CF_D1_DB_ID"]
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/d1/database/{dbid}/query"
    body = json.dumps({"sql": sql, "params": params or []}).encode()
    req = urllib.request.Request(url, data=body, headers={
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.loads(r.read().decode())
    if not data.get("success"):
        raise SystemExit(f"D1 query failed: {data.get('errors')}")
    return data["result"][0]["results"]


def fetch_rows(env, days):
    since = int((datetime.datetime.now(datetime.timezone.utc)
                 - datetime.timedelta(days=days)).timestamp())
    rows, off = [], 0
    while True:
        chunk = d1_query(
            env,
            "SELECT * FROM hits WHERE epoch >= ? ORDER BY id ASC LIMIT 1000 OFFSET ?",
            [since, off],
        )
        rows.extend(chunk)
        if len(chunk) < 1000:
            break
        off += 1000
    return rows


def ua_label(ua):
    if not ua:
        return "(empty)"
    return ua[:110]


AI_NAME_RE = re.compile(
    r"ClaudeBot|Claude-User|Claude-SearchBot|Claude-Web|anthropic-ai|GPTBot|OAI-SearchBot|ChatGPT-User|"
    r"PerplexityBot|Perplexity-User|CCBot|Bytespider|Amazonbot|AI2Bot|cohere-ai|Diffbot|YouBot|"
    r"MistralAI(?:-User)?|DuckAssistBot|ImagesiftBot|Omgilibot|omgili|Timpibot|VelenPublicWebCrawler|"
    r"Webzio(?:-Extended)?|ICC-Crawler|Google-CloudVertexBot|DeepSeekBot|PanguBot|Meta-External(?:Agent|Fetcher)?"
)
AI_DISALLOW = ("/trap/", "/admin", "/api/internal", "/_private")


def ai_bot_name(ua):
    m = AI_NAME_RE.search(ua or "")
    return m.group(0) if m else None


def _disallowed(path):
    return path == "/trap" or any(path.startswith(p) for p in AI_DISALLOW)


def _max_window(epochs, sec):
    best = j = 0
    for i in range(len(epochs)):
        while epochs[i] - epochs[j] >= sec:
            j += 1
        best = max(best, i - j + 1)
    return best


def _fmt8(ts):
    return (datetime.datetime.fromtimestamp(ts, datetime.timezone.utc)
            + datetime.timedelta(hours=8)).strftime("%m-%d %H:%M")


def build_compliance(rows):
    policy_ts = None
    pf = ROOT / "tools" / "policy.json"
    if pf.exists():
        policy_ts = json.loads(pf.read_text()).get("start_epoch")

    L = ["## AI 爬虫合规审计", ""]
    if policy_ts:
        L.append(f"规则生效：{_fmt8(policy_ts)} (UTC+8)。robots.txt 的 AI 组 Disallow `/trap/ /admin /api/internal /_private` 并声明 `Crawl-delay: 10`。")
        L.append("")
    L.append("「违规」＝ AI 爬虫请求了 robots 禁止的路径；「超速 IP」＝ 同一 IP 在 10 秒内发出超过 1 个请求（无视 Crawl-delay: 10）。")
    L.append("")

    by_bot = collections.defaultdict(list)
    for r in rows:
        if "selftest" in (r.get("query") or ""):
            continue
        if r.get("ua_class") == "ai":
            by_bot[ai_bot_name(r.get("ua") or "") or "(unknown-ai)"].append(r)
    if not by_bot:
        L.append("_窗口内没有 AI 爬虫请求_")
        L.append("")
        return L

    L.append("| AI Bot | 请求 | 违规 | 峰值/1s | 峰值/10s | 峰值/60s | IP | 超速 IP | 首见→末见 (UTC+8) |")
    L.append("|---|---:|---:|---:|---:|---:|---:|---:|---|")
    details = []
    for name, rs in sorted(by_bot.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        es = sorted(r["epoch"] for r in rs)
        viol = [r for r in rs
                if (r.get("rule_state") == "robots-disallowed")
                or (r.get("rule_state") is None and _disallowed(r["path"]))]
        by_ip = collections.defaultdict(list)
        for r in rs:
            by_ip[r["ip"]].append(r["epoch"])
        over = sum(1 for e in by_ip.values() if _max_window(sorted(e), 10) > 1)
        L.append(f"| {name} | {len(rs)} | {len(viol)} | {_max_window(es, 1)} | {_max_window(es, 10)} | "
                 f"{_max_window(es, 60)} | {len(by_ip)} | {over} | {_fmt8(es[0])}→{_fmt8(es[-1])} |")
        if viol:
            details.append((name, collections.Counter(r["path"] for r in viol)))
    L.append("")
    if details:
        L.append("### 违规明细")
        L.append("")
        for name, c in details:
            items = ", ".join(f"`{p}`×{n}" for p, n in c.most_common(10))
            L.append(f"- **{name}**: {items}")
        L.append("")
    return L


def build_report(rows, days):
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    L = []
    L.append(f"# 爬虫观测报告 · 最近 {days} 天")
    L.append("")
    L.append(f"生成时间：{now} · 共 **{len(rows)}** 条请求，独立 IP **{len({r['ip'] for r in rows})}** 个")
    L.append("")

    by_class = collections.Counter(r["ua_class"] for r in rows)
    L.append("## 按 UA 分类")
    L.append("")
    L.append("| 分类 | 请求数 | 说明 |")
    L.append("|---|---:|---|")
    desc = {"search": "搜索引擎", "ai": "AI 爬虫", "seo": "SEO 爬虫",
            "scanner": "扫描器/脚本", "browser": "浏览器", "other": "其他",
            "empty": "空 UA"}
    for k, v in by_class.most_common():
        L.append(f"| {k} | {v} | {desc.get(k, '')} |")
    L.append("")

    L.append("## 顶级 UA（Top 20）")
    L.append("")
    for ua, n in collections.Counter(ua_label(r["ua"]) for r in rows).most_common(20):
        L.append(f"- `{n}` × {ua.replace('`', '')}")
    L.append("")

    L.append("## 热门路径（Top 20）")
    L.append("")
    for p, n in collections.Counter(r["path"] for r in rows).most_common(20):
        L.append(f"- `{n}` × `{p}`")
    L.append("")

    L.append("## 蜜罐路径命中")
    L.append("")
    hp = [r for r in rows if r["kind"] == "honeypot"]
    if hp:
        L.append("| 路径 | 次数 | 谁在扫（UA 分类） |")
        L.append("|---|---:|---|")
        agg = collections.defaultdict(lambda: collections.Counter())
        for r in hp:
            agg[r["path"]][r["ua_class"]] += 1
        for p, c in sorted(agg.items(), key=lambda kv: -sum(kv[1].values())):
            who = ", ".join(f"{k}×{v}" for k, v in c.most_common())
            L.append(f"| `{p}` | {sum(c.values())} | {who} |")
    else:
        L.append("_还没有蜜罐路径被踩过_")
    L.append("")

    L.extend(build_compliance(rows))

    L.append("## 热点 IP（Top 15）")
    L.append("")
    ip_counter = collections.Counter(r["ip"] for r in rows)
    for ip, n in ip_counter.most_common(15):
        sample = next((r for r in rows if r["ip"] == ip), None)
        org = sample["as_org"] if sample else ""
        country = sample["country"] if sample else ""
        L.append(f"- `{n}` × {ip} ({country} {org})".rstrip())
    L.append("")

    L.append("## 按小时（UTC+8）")
    L.append("")
    hours = collections.Counter()
    for r in rows:
        t = datetime.datetime.fromtimestamp(r["epoch"], datetime.timezone.utc) + datetime.timedelta(hours=8)
        hours[t.strftime("%m-%d %H")] += 1
    for hh in sorted(hours):
        L.append(f"- {hh}: {hours[hh]}")
    L.append("")

    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--out", default="")
    args = ap.parse_args()
    env = load_env()
    rows = fetch_rows(env, args.days)
    md = build_report(rows, args.days)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M")
    out = pathlib.Path(args.out) if args.out else ROOT / "reports" / f"report-{stamp}.md"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(md)
    print(md)
    print(f"\n[saved] {out}", file=sys.stderr)


if __name__ == "__main__":
    main()
