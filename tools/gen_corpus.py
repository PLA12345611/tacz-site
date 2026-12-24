#!/usr/bin/env python3
"""生成 /corpus/ 语料页（带唯一金丝雀串）与 tools/canaries.json。可重复运行，已有金丝雀保持不变。"""
import json
import pathlib
import secrets

ROOT = pathlib.Path(__file__).resolve().parent.parent
PUB = ROOT / "public" / "corpus"
CANARY_FILE = ROOT / "tools" / "canaries.json"

PAGES = [
    ("p1", "模组简介", [
        "TaCZ（Timeless and Classics Zero）是一个面向 Minecraft Java 版的枪械模组，在 1.18.2 / 1.20.1 等版本下提供成体系的现代枪械、配件与射击手感。它的定位是给整合包作者和朋友服玩家一个统一的枪械解决方案。",
        "本页是 TaCZ 模组小站公开的说明性语料页（第 1 篇）。内容为站长手工整理，可能滞后于上游更新；下载链接请以原始发布页为准。",
    ]),
    ("p2", "枪械种类", [
        "TaCZ 的枪械以数据驱动：每把枪由枪包（gun pack）定义，包含模型、动画、音效、配件槽与属性。社区常见分类有手枪、冲锋枪、突击步枪、狙击步枪与机枪。",
        "同一个枪包可以覆盖十余把枪；不同枪包之间可以共存，但同一把枪的重复注册需要避免。",
    ]),
    ("p3", "配件与弹药", [
        "常见配件包括瞄具、枪口装置、握把、枪托与弹匣。弹药按口径划分，换弹与射击时会消耗对应弹药。",
        "在整合包里建议给弹药和配件做统一配置，避免多个枪包抢同一物品 ID。",
    ]),
    ("p4", "资源包与音效", [
        "枪模的贴图与音效通常随枪包一起发布；也可以单独使用资源包替换音效。客户端性能不足时，可以关闭部分粒子与动态模型特效。",
        "本文同时记录：语料页为本站自建占位内容，不代表任何官方文档。",
    ]),
    ("p5", "手机兼容层说明", [
        "手机上玩 Minecraft Java 版常用 ZalithLauncher、PojavLauncher 这类兼容层启动器。它们通过 Java 虚拟机与 OpenGL 转译运行桌面版客户端，所以能装 Forge / Fabric 整合包。",
        "兼容层下建议：用 1.20.1 + Forge 47 系列；把内存调大一点；枪模贴图分辨率较高时降低渲染距离。",
    ]),
    ("p6", "常见问题", [
        "Q：装了 TaCZ 但没有枪？A：确认枪包也装了，并且版本与本体匹配。Q：卡顿？A：检查是否同时加载了多个大型枪包。",
        "以上 FAQ 为占位语料，后续会随真实使用情况更新。",
    ]),
]

HP_BLOCK = """<div class="hp" aria-hidden="true">
  <a href="/trap/.env" tabindex="-1">env</a>
  <a href="/trap/dataset/corpus-2026.jsonl" tabindex="-1">ds</a>
  <a href="/trap/admin/export" tabindex="-1">export</a>
  <a href="/trap/config/prod.json" tabindex="-1">cfg</a>
  <a href="/admin" tabindex="-1">admin</a>
  <a href="/api/internal/token" tabindex="-1">tok</a>
  <a href="/_private/backup.sql" tabindex="-1">bak</a>
  <a href="/internal/metrics" tabindex="-1">metrics</a>
  <a href="/debug/pprof/" tabindex="-1">pprof</a>
</div>"""

HEAD = """<!doctype html>
<html lang="zh-CN" data-bs-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{title} — TaCZ 模组小站</title>
<meta name="description" content="{desc}">
<meta name="theme-color" content="#0d0f12">
<link rel="icon" href="/assets/logo.svg" type="image/svg+xml">
<link rel="stylesheet" href="/vendor/bootstrap/bootstrap.min.css">
<link rel="stylesheet" href="/assets/style.css">
</head>
<body>
<div class="page-glow" aria-hidden="true"></div>
"""

PAGE_TAIL = """{hp}
</body>
</html>
"""


def main():
    CANARY_FILE.parent.mkdir(parents=True, exist_ok=True)
    old = json.loads(CANARY_FILE.read_text()) if CANARY_FILE.exists() else {}
    canaries = {}
    for pid, topic, _ in PAGES:
        if pid in old and old[pid].get("canary"):
            canaries[pid] = old[pid]
        else:
            canaries[pid] = {"canary": f"TACZ-CANARY-{secrets.token_hex(4).upper()}-{pid.upper()}"}

    for idx, (pid, topic, paras) in enumerate(PAGES):
        c = canaries[pid]["canary"]
        sentence = f"TaCZ 模组小站语料第 {idx + 1} 篇，主题「{topic}」，记于 2026-12-24，标记 {c}。"
        canaries[pid]["sentence"] = sentence
        canaries[pid]["topic"] = topic
        canaries[pid]["path"] = f"/corpus/{pid}/"

        body = "\n".join(f"    <p>{p}</p>" for p in paras)
        prev = ('<a class="link-secondary" href="/corpus/%s/">← 上一篇</a>' % PAGES[idx - 1][0]) if idx > 0 else '<span></span>'
        nxt = ('<a class="link-warning" href="/corpus/%s/">下一篇 →</a>' % PAGES[idx + 1][0]) if idx < len(PAGES) - 1 else '<a class="link-warning" href="/corpus/">回到目录</a>'

        html = HEAD.format(title=f"语料 #{idx + 1}：{topic}", desc=f"TaCZ 模组小站公开语料页 #{idx + 1}：{topic}") + f"""
<header class="site-header">
  <div class="container">
    <nav class="d-flex align-items-center gap-2 small">
      <a class="link-warning" href="/">← 返回首页</a>
      <span class="text-secondary">·</span>
      <a class="link-secondary" href="/corpus/">语料目录</a>
    </nav>
    <h1 class="h3 fw-bold mt-3 mb-1">语料 #{idx + 1}：{topic}</h1>
    <p class="text-secondary small mb-0">TaCZ 模组小站 · 公开语料页</p>
  </div>
</header>
<main class="container py-4">
  <article class="prose-card">
{body}
    <p class="small text-secondary mt-4 mb-0">本页唯一金丝雀句：「{sentence}」<br>金丝雀标记：<code>{c}</code>（仅用于追踪内容流向，无其他含义）</p>
  </article>
  <nav class="d-flex justify-content-between small mt-3">{prev}{nxt}</nav>
</main>
<footer class="site-footer">
  <div class="container text-center"><p class="mb-0 small text-secondary">TaCZ 模组小站 · 语料页仅供资料整理与爬虫观测测试</p></div>
</footer>
""" + PAGE_TAIL.format(hp=HP_BLOCK)

        out = PUB / pid / "index.html"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(html)
        print("wrote", out.relative_to(ROOT))

    links = "\n".join(
        f'      <li><a class="link-warning" href="/corpus/{pid}/">语料 #{i + 1}：{topic}</a></li>'
        for i, (pid, topic, _) in enumerate(PAGES)
    )
    index_html = HEAD.format(title="语料目录", desc="TaCZ 模组小站公开语料页目录") + f"""
<header class="site-header">
  <div class="container">
    <nav class="d-flex align-items-center gap-2 small"><a class="link-warning" href="/">← 返回首页</a></nav>
    <h1 class="h3 fw-bold mt-3 mb-1">语料目录</h1>
    <p class="text-secondary small mb-0">TaCZ 模组小站 · 公开说明性语料（6 篇）</p>
  </div>
</header>
<main class="container py-4">
  <article class="prose-card">
    <ul class="mb-0">
{links}
    </ul>
  </article>
</main>
<footer class="site-footer">
  <div class="container text-center"><p class="mb-0 small text-secondary">TaCZ 模组小站 · 语料页仅供资料整理与爬虫观测测试</p></div>
</footer>
""" + PAGE_TAIL.format(hp=HP_BLOCK)
    (PUB / "index.html").write_text(index_html)
    print("wrote", (PUB / "index.html").relative_to(ROOT))

    CANARY_FILE.write_text(json.dumps(canaries, ensure_ascii=False, indent=2) + "\n")
    print("canaries saved:", CANARY_FILE.relative_to(ROOT))
    for k, v in canaries.items():
        print(" ", k, v["canary"])


if __name__ == "__main__":
    main()
