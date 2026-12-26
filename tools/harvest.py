#!/usr/bin/env python3
"""TaCZ 模组导航采集器：Modrinth API + CurseForge API + GitHub API。

纪律：单线程串行、全局请求间隔 >= 1.0s、声明 UA、每个域先读 robots.txt
（urllib.robotparser：Disallow / Crawl-delay / Request-rate），不下载安装包，
只取元数据、正文（body/description/README）与图标 URL。

用法：.venv/bin/python tools/harvest.py
输出：tools/harvest-raw.json
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tools" / "harvest-raw.json"
UA = "tacz-site-harvester/1.0 (+https://tacz.pages.dev/about)"
MIN_INTERVAL = 1.0
CF_GAME_MINECRAFT = 432
CF_CLASS = {"mod": 6, "modpack": 4471, "resourcepack": 12}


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


ENV = load_env()

MR_QUERIES = [
    "tacz", "timeless and classics", "tacz gun pack", "tacz addon", "tacz compat",
    "tacz tweaks", "tacz resource pack", "tacz 1.21", "tacz 1.20.1", "tacz pack",
    "tacz expansion", "重工铸造", "冲锋陷阵", "EFT", "Tarkov", "麦块夫",
]
CF_QUERIES_FULL = ["tacz", "timeless and classics"]
CF_QUERIES_NAMED = ["重工铸造", "冲锋陷阵", "麦块夫", "EFT", "TACZ 官包", "TACZ 原包"]
GH_QUERIES = [
    "tacz", "tacz gun pack", "timeless and classics", "tacz modpack",
    "tacz addon", "tacz 枪包", "tacz 重工铸造", "tacz EFT",
]


# ---------------------------------------------------------------- polite http

class RobotsDenied(Exception):
    pass


class SourceBlocked(Exception):
    pass


class Polite:
    def __init__(self):
        self.last = 0.0
        self.n = 0
        self.robots = {}
        self.host_delay = {}
        self.robots_notes = {}

    def _pace(self, host):
        delay = self.host_delay.get(host, MIN_INTERVAL)
        wait = self.last + delay - time.time()
        if wait > 0:
            time.sleep(wait)

    def _raw(self, url, headers=None, attempt=0):
        host = urllib.parse.urlsplit(url).hostname or ""
        self._pace(host)
        req = urllib.request.Request(url, headers={"User-Agent": UA, **(headers or {})})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                data = r.read()
                self.last = time.time()
                self.n += 1
                return data
        except urllib.error.HTTPError as e:
            self.last = time.time()
            self.n += 1
            if e.code == 429:
                ra = e.headers.get("Retry-After")
                wait = min(float(ra), 60.0) if (ra and ra.isdigit()) else 30.0
                time.sleep(wait)
                return self._raw(url, headers)
            raise
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            self.last = time.time()
            if attempt < 2:
                time.sleep(3 * (attempt + 1))
                return self._raw(url, headers, attempt + 1)
            raise

    def _robots_for(self, scheme, host):
        if host in self.robots:
            return self.robots[host]
        rp = urllib.robotparser.RobotFileParser()
        try:
            body = self._raw(f"{scheme}://{host}/robots.txt").decode("utf-8", "replace")
            if body.lstrip().lower().startswith("<!doctype") or "<html" in body[:200].lower():
                rp.parse([])
                self.robots_notes[host] = "robots.txt blocked/HTML -> treated as no robots (API host)"
            else:
                rp.parse(body.splitlines())
                self.robots_notes[host] = f"robots.txt parsed ({len(body)} bytes)"
        except urllib.error.HTTPError as e:
            rp.parse([])
            self.robots_notes[host] = f"robots.txt HTTP {e.code} -> no robots"
        except Exception as e:  # noqa: BLE001
            rp.parse([])
            self.robots_notes[host] = f"robots.txt error {e} -> no robots"
        cd = rp.crawl_delay(UA) or 0
        rr = rp.request_rate(UA)
        if rr:
            cd = max(cd, rr.seconds / max(rr.requests, 1))
        self.host_delay[host] = max(MIN_INTERVAL, float(cd or 0))
        self.robots[host] = rp
        return rp

    def get(self, url, headers=None, expect_json=True):
        scheme, host = urllib.parse.urlsplit(url)[:2]
        rp = self._robots_for(scheme, host)
        if not rp.can_fetch(UA, url):
            raise RobotsDenied(url)
        try:
            data = self._raw(url, headers)
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SourceBlocked(f"{e.code} {url}") from e
            if e.code == 404:
                return None
            raise
        if not expect_json:
            return data.decode("utf-8", "replace")
        return json.loads(data)


P = Polite()


# ---------------------------------------------------------------- link mining

URL_RE = re.compile(r"https?://[^\s<>\"')\]}>，。；、]+")


def classify_links(text):
    out = {"source": set(), "art": set(), "download": set(), "community": set(), "other": set()}
    if not text:
        return {k: [] for k in out}
    for u in URL_RE.findall(text):
        u = u.rstrip(".,;:")
        h = (urllib.parse.urlsplit(u).hostname or "").lower()
        if any(h == d or h.endswith("." + d) for d in
               ("github.com", "gitlab.com", "gitee.com", "codeberg.org", "bitbucket.org")):
            out["source"].add(u)
        elif any(d in h for d in ("artstation.com", "pixiv.net", "bilibili.com", "b23.tv",
                                  "deviantart.com", "behance.net", "huaban.com", "twitter.com", "x.com")):
            out["art"].add(u)
        elif any(d in h for d in ("drive.google.com", "mega.nz", "dropbox.com", "pan.baidu.com",
                                  "lanzou", "123pan.com", "mediafire.com", "modrinth.com",
                                  "curseforge.com", "githubusercontent.com")):
            out["download"].add(u)
        elif any(d in h for d in ("discord.gg", "discord.com", "qq.com", "t.me", "kook.top",
                                  "afdian.com", "patreon.com", "ko-fi.com", "爱发电")):
            out["community"].add(u)
        else:
            out["other"].add(u)
    return {k: sorted(v) for k, v in out.items()}


# ---------------------------------------------------------------- modrinth

def harvest_modrinth():
    items = {}
    queries = []
    for q in MR_QUERIES:
        url = "https://api.modrinth.com/v2/search?" + urllib.parse.urlencode({"query": q, "limit": 20})
        try:
            d = P.get(url)
        except (SourceBlocked, RobotsDenied) as e:
            print("modrinth search stopped:", e)
            break
        if not d:
            continue
        queries.append({"q": q, "hits": d.get("total_hits")})
        for h in d.get("hits", []):
            pid = h["project_id"]
            it = items.setdefault(pid, {
                "source": "modrinth", "id": pid, "slug": h.get("slug"), "title": h.get("title"),
                "summary": h.get("description"), "type": h.get("project_type"),
                "downloads": h.get("downloads"), "follows": h.get("follows"),
                "updated": h.get("date_modified"),
                "license": h.get("license") if isinstance(h.get("license"), str) else (h.get("license") or {}).get("id"),
                "game_versions": h.get("versions") or [], "categories": h.get("categories") or [],
                "icon_url": h.get("icon_url"), "author": h.get("author"),
                "page_url": f"https://modrinth.com/{h.get('project_type')}/{h.get('slug')}",
                "download_url": f"https://modrinth.com/{h.get('project_type')}/{h.get('slug')}/versions",
                "queries": [],
            })
            if q not in it["queries"]:
                it["queries"].append(q)

    # TaCZ 本体 project id（用于整合包依赖判断）
    tacz_id = None
    d = P.get("https://api.modrinth.com/v2/project/timeless-and-classics-zero")
    if d:
        tacz_id = d.get("id")
        items.setdefault(tacz_id, {})
        items[tacz_id].update({
            "source": "modrinth", "id": tacz_id, "slug": d.get("slug"), "title": d.get("title"),
            "summary": d.get("description"), "type": d.get("project_type"),
            "downloads": d.get("downloads"), "follows": d.get("followers"),
            "updated": d.get("updated"), "license": (d.get("license") or {}).get("id"),
            "icon_url": d.get("icon_url"), "author": "",
            "page_url": f"https://modrinth.com/mod/{d.get('slug')}",
            "download_url": f"https://modrinth.com/mod/{d.get('slug')}/versions",
            "source_url": d.get("source_url"), "issues_url": d.get("issues_url"),
            "wiki_url": d.get("wiki_url"), "body": (d.get("body") or "")[:4000],
            "queries": ["core"],
        })
        team_id = d.get("team")
        if isinstance(team_id, str):
            members = P.get(f"https://api.modrinth.com/v2/team/{team_id}/members")
            if isinstance(members, list):
                items[tacz_id]["author"] = ", ".join(
                    (x.get("user") or {}).get("username", "") for x in members[:3] if isinstance(x, dict))

    # 详情（body / source_url / gallery）只抓下载量 top 40
    ranked = sorted([i for i in items.values() if i.get("id")], key=lambda x: -(x.get("downloads") or 0))
    detail_ids = [i["id"] for i in ranked[:40] if i.get("id") != tacz_id]
    for pid in detail_ids:
        d = P.get(f"https://api.modrinth.com/v2/project/{pid}")
        if not d:
            continue
        it = items[pid]
        it["body"] = (d.get("body") or "")[:4000]
        it["license"] = (d.get("license") or {}).get("id") or it.get("license") if isinstance(d.get("license"), dict) else it.get("license")
        it["source_url"] = d.get("source_url")
        it["issues_url"] = d.get("issues_url")
        it["wiki_url"] = d.get("wiki_url")
        it["discord_url"] = d.get("discord_url")
        it["donation_urls"] = [x.get("url") for x in (d.get("donation_urls") or [])]
        it["gallery"] = [g.get("url") for g in (d.get("gallery") or [])][:6]
        it["published"] = d.get("published")

    # 整合包依赖检查 + 版本/加载器（top 20 modpack）
    packs = sorted([i for i in items.values() if i.get("type") == "modpack"],
                   key=lambda x: -(x.get("downloads") or 0))[:20]
    for it in packs:
        vers = P.get(f"https://api.modrinth.com/v2/project/{it['id']}/version")
        if not vers:
            continue
        gv, ld, dep_tacz, files = set(), set(), False, []
        for v in vers[:20]:
            gv.update(v.get("game_versions") or [])
            ld.update(v.get("loaders") or [])
            for dep in v.get("dependencies") or []:
                if dep.get("project_id") == tacz_id:
                    dep_tacz = True
            for f in (v.get("files") or [])[:1]:
                files.append({"name": f.get("filename"), "url": f.get("url"), "size": f.get("size")})
        it["game_versions"] = sorted(gv)
        it["loaders"] = sorted(ld)
        it["tacz_dep"] = dep_tacz
        it["files"] = files[:3]

    # 每个 item 提取链接
    for it in items.values():
        text = " ".join(x for x in [it.get("body"), it.get("summary"), it.get("source_url")] if x)
        it["links"] = classify_links(text)
    return list(items.values()), queries, tacz_id


# ---------------------------------------------------------------- curseforge

def harvest_curseforge():
    key = ENV.get("CURSEFORGE_API_KEY")
    if not key:
        print("curseforge: no CURSEFORGE_API_KEY, skip")
        return [], []
    H = {"x-api-key": key, "Accept": "application/json"}
    items = {}
    queries = []
    plan = [(q, cid) for q in CF_QUERIES_FULL for cid in CF_CLASS.values()]
    plan += [(q, cid) for q in CF_QUERIES_NAMED for cid in (CF_CLASS["mod"], CF_CLASS["modpack"])]
    for q, cid in plan:
        url = "https://api.curseforge.com/v1/mods/search?" + urllib.parse.urlencode({
            "gameId": CF_GAME_MINECRAFT, "searchFilter": q, "classId": cid,
            "pageSize": 20, "sortField": 6, "sortOrder": "desc",
        })
        try:
            d = P.get(url, headers=H)
        except SourceBlocked as e:
            print("curseforge stopped:", e)
            break
        if not d:
            continue
        data = d.get("data") or []
        queries.append({"q": q, "classId": cid, "hits": len(data)})
        for m in data:
            mid = m["id"]
            links = m.get("links") or {}
            it = items.setdefault(mid, {
                "source": "curseforge", "id": mid, "slug": m.get("slug"), "title": m.get("name"),
                "summary": m.get("summary"), "type": {6: "mod", 4471: "modpack", 12: "resourcepack"}.get(cid, "other"),
                "downloads": m.get("downloadCount"), "updated": m.get("dateModified"),
                "license": None, "icon_url": (m.get("logo") or {}).get("thumbnailUrl"),
                "author": ", ".join(a.get("name", "") for a in (m.get("authors") or [])[:2]),
                "page_url": links.get("websiteUrl") or f"https://www.curseforge.com/minecraft/mc-mods/{m.get('slug')}",
                "download_url": links.get("websiteUrl"),
                "source_url": links.get("sourceUrl"), "issues_url": links.get("issuesUrl"),
                "wiki_url": links.get("wikiUrl"),
                "categories": [c.get("name") for c in (m.get("categories") or [])][:8],
                "queries": [],
            })
            if q not in it["queries"]:
                it["queries"].append(q)

    # 详情：description（HTML 正文）+ links（top 30 按下载量）
    ranked = sorted(items.values(), key=lambda x: -(x.get("downloads") or 0))[:30]
    for it in ranked:
        d = P.get(f"https://api.curseforge.com/v1/mods/{it['id']}", headers=H)
        if not d or not d.get("data"):
            continue
        m = d["data"]
        it["body"] = (m.get("description") or "")[:4000]
        links = m.get("links") or {}
        it["source_url"] = links.get("sourceUrl") or it.get("source_url")
        it["issues_url"] = links.get("issuesUrl") or it.get("issues_url")
        it["wiki_url"] = links.get("wikiUrl") or it.get("wiki_url")
        it["license"] = (m.get("license") or {}).get("name") if isinstance(m.get("license"), dict) else None
        files = []
        for f in (m.get("latestFiles") or [])[:2]:
            files.append({"name": f.get("fileName"), "url": f.get("downloadUrl"),
                          "size": f.get("fileLength"), "gameVersions": f.get("gameVersions")})
        it["files"] = files
        gv = set()
        for f in (m.get("latestFilesIndexes") or []):
            if f.get("gameVersion"):
                gv.add(f["gameVersion"])
        it["game_versions"] = sorted(gv)

    for it in items.values():
        text = " ".join(x for x in [it.get("body"), it.get("summary")] if x)
        it["links"] = classify_links(text)
    return list(items.values()), queries


# ---------------------------------------------------------------- github

def harvest_github():
    H = {"Accept": "application/vnd.github+json"}
    token = ENV.get("GITHUB_TOKEN")
    if token:
        H["Authorization"] = f"Bearer {token}"
    items = {}
    queries = []
    for qi, q in enumerate(GH_QUERIES):
        if qi:
            time.sleep(6.5)  # GitHub 未认证搜索限 10 次/分钟
        url = "https://api.github.com/search/repositories?" + urllib.parse.urlencode({
            "q": q, "sort": "stars", "order": "desc", "per_page": 10})
        try:
            d = P.get(url, headers=H)
        except SourceBlocked as e:
            print("github search blocked:", e)
            time.sleep(65)
            try:
                d = P.get(url, headers=H)
            except SourceBlocked as e2:
                print("github search stopped:", e2)
                break
        if not d:
            continue
        queries.append({"q": q, "hits": d.get("total_count")})
        for r in d.get("items") or []:
            fn = r["full_name"]
            items.setdefault(fn, {
                "source": "github", "id": fn, "slug": fn.replace("/", "-"), "title": fn,
                "summary": r.get("description"), "type": "repo",
                "downloads": None, "stars": r.get("stargazers_count"),
                "updated": r.get("pushed_at"), "license": (r.get("license") or {}).get("spdx_id"),
                "icon_url": (r.get("owner") or {}).get("avatar_url"),
                "author": (r.get("owner") or {}).get("login"),
                "page_url": r.get("html_url"), "download_url": (r.get("html_url") or "") + "/releases",
                "source_url": r.get("html_url"), "homepage": r.get("homepage"),
                "topics": r.get("topics") or [], "language": r.get("language"),
                "default_branch": r.get("default_branch") or "main",
                "queries": [],
            })
            if q not in items[fn]["queries"]:
                items[fn]["queries"].append(q)

    ranked = sorted(items.values(), key=lambda x: -(x.get("stars") or 0))[:10]
    for it in ranked:
        owner, repo = it["id"].split("/", 1)
        try:
            txt = P.get(f"https://api.github.com/repos/{owner}/{repo}/readme",
                        headers={**H, "Accept": "application/vnd.github.raw+json"}, expect_json=False)
            if txt:
                it["readme"] = txt[:4000]
        except (SourceBlocked, RobotsDenied) as e:
            print("github readme blocked:", e)
            break
        except Exception as e:  # noqa: BLE001
            print("github readme error:", it["id"], e)
    for it in items.values():
        text = " ".join(x for x in [it.get("summary"), it.get("readme"), it.get("homepage")] if x)
        it["links"] = classify_links(text)
    return list(items.values()), queries


# ---------------------------------------------------------------- main

def main():
    t0 = time.time()
    out = {"generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "ua": UA,
           "min_interval_s": MIN_INTERVAL, "items": []}
    try:
        mr_items, mr_q, tacz_id = harvest_modrinth()
        print(f"modrinth: {len(mr_items)} items, {len(mr_q)} queries")
    except Exception as e:  # noqa: BLE001
        print("modrinth failed:", e)
        mr_items, mr_q, tacz_id = [], [], None
    out["items"] += mr_items
    out["modrinth_queries"] = mr_q
    out["tacz_modrinth_id"] = tacz_id

    try:
        cf_items, cf_q = harvest_curseforge()
        print(f"curseforge: {len(cf_items)} items, {len(cf_q)} queries")
    except Exception as e:  # noqa: BLE001
        print("curseforge failed:", e)
        cf_items, cf_q = [], []
    out["items"] += cf_items
    out["curseforge_queries"] = cf_q

    try:
        gh_items, gh_q = harvest_github()
        print(f"github: {len(gh_items)} items, {len(gh_q)} queries")
    except Exception as e:  # noqa: BLE001
        print("github failed:", e)
        gh_items, gh_q = [], []
    out["items"] += gh_items
    out["github_queries"] = gh_q

    out["meta"] = {"requests": P.n, "elapsed_s": round(time.time() - t0, 1),
                   "robots_notes": P.robots_notes, "host_delay": P.host_delay}
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1))
    print(f"saved {OUT} ({OUT.stat().st_size // 1024} KB), requests={P.n}, elapsed={out['meta']['elapsed_s']}s")
    print("robots:", json.dumps(P.robots_notes, ensure_ascii=False))


if __name__ == "__main__":
    main()
