#!/usr/bin/env python3
"""把 harvest-raw.json 里的精选条目整理成 public/mods.json（中文简介 + 图标下载）。"""
import io
import json
import pathlib
import re
import time
import urllib.request

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = json.loads((ROOT / "tools" / "harvest-raw.json").read_text())
ICON_DIR = ROOT / "public" / "assets" / "icons"
ICON_DIR.mkdir(parents=True, exist_ok=True)
UA = "tacz-site-harvester/1.0 (+https://tacz.pages.dev/about)"

# (source, slug, category, name_override, tags, desc)
CUR = [
    # ---- 核心 ----
    ("modrinth", "timeless-and-classics-zero", "核心", "[TaCZ] Timeless and Classics Zero（本体）", ["枪械", "核心", "GPL-3.0"],
     "TaCZ 枪械模组本体：数据驱动的现代枪械系统，枪包 / 配件 / 动画均可扩展，1.20.1 Forge 主力版本，GPL-3.0 开源。"),
    ("modrinth", "tacz-refabricated", "核心", "TaCZ: Refabricated（Fabric 移植）", ["枪械", "Fabric", "GPL-3.0"],
     "社区 Fabric 移植版，让 Fabric 端也能用 TaCZ（1.20.1）。"),
    ("modrinth", "tacz-1.21.1", "核心", "TaCZ 1.21.1 NeoForge 移植（非官方）", ["枪械", "NeoForge", "GPL-3.0"],
     "社区 1.21.1 NeoForge 移植版（非官方），尝鲜 1.21 可用。"),

    # ---- 整合包 ----
    ("modrinth", "timeless-and-classics-zero-unofficial-modpack", "整合包", "", ["1.20.1", "优化"],
     "下载量最高的 TaCZ 非官方整合包：TaCZ + 优化模组，开箱即玩。"),
    ("modrinth", "mine-strike", "整合包", "", ["1.20.1", "CS2", "AGPL-3.0"],
     "CS2 风格枪战整合包（Mine Strike | CS 2），含 TaCZ，1.20.1。"),
    ("modrinth", "optimizedtacz", "整合包", "", ["1.20.1", "优化", "Apache-2.0"],
     "TaCZ 优化整合包：精简、流畅，Apache-2.0。"),
    ("modrinth", "create-tacz-space", "整合包", "", ["1.20.1", "机械动力"],
     "Create Tacz：机械动力 + TaCZ 的联动整合包。"),
    ("modrinth", "industrial-odyssey", "整合包", "", ["1.20.1", "1.21.1", "工业"],
     "Industrial Odyssey：工业 + 枪械向整合包，支持 1.20.1 / 1.21.1。"),
    ("modrinth", "tacz-pvp-arsenal", "整合包", "", ["PVP", "MIT"],
     "TaCZ PvP Arsenal：面向 PVP 的枪械整合包（MIT，1.19.2 / 1.20.1）。"),
    ("modrinth", "tacz-warfare-pack", "整合包", "", ["战争", "CC0"],
     "TaCZ Warfare pack：轻量战争主题整合包（CC0）。"),
    ("modrinth", "tacz-unofficial-enhancement-modpack", "整合包", "", ["1.20.1", "MIT"],
     "TaCZ 非官方增强整合包（MIT），给原版 TaCZ 补足体验。"),
    ("curseforge", "tacz-timeless-and-classics-zero-guns-addons-and", "整合包", "", ["1.20.1", "热门"],
     "CurseForge 下载量最高的 TaCZ 整合包（66 万+）：TaCZ + 附属 + 其他常用模组。"),
    ("curseforge", "tacz-expanded", "整合包", "TACZ Expanded V14", ["1.20.1"],
     "TACZ Expanded V14：集成多种 TaCZ 枪包与优化模组。"),
    ("curseforge", "guns-and-adventure", "整合包", "The Last War - TaCZ Guns And Adventure", ["1.20.1", "生存"],
     "生存 + 枪械 + 现代内容的战争向整合包。"),
    ("curseforge", "tacz-library", "整合包", "TACZ LIBRARY", ["枪包合集"],
     "TACZ LIBRARY：把大量枪包整理好、方便直接使用的整合包。"),
    ("curseforge", "guns-and-poses", "整合包", "Guns and Poses (GAP)", ["RPG", "任务"],
     "TaCZ 枪械 + RPG 元素（任务、科技）的整合包。"),

    # ---- 枪包 / 附属 ----
    ("modrinth", "enchanted-arsenal", "枪包", "[TACZ] Enchanted Arsenal", ["枪包"],
     "热门枪包「附魔军械库」，大量奇幻风格枪械。"),
    ("modrinth", "taczaddon", "附属", "TaCZ addon", ["配件", "GPL-3.0"],
     "增强配件与改枪体验的扩展模组（GPL-3.0）。"),
    ("modrinth", "tacz-tes-compat", "附属", "TaCZ: TES Compat", ["兼容", "GPL-3.0"],
     "TaCZ 与 Timeless and Classics 系列的兼容补丁。"),
    ("modrinth", "lesraisins-weapon", "枪包", "[TACZ] LesRaisins Append Pack", ["枪包"],
     "乐葡萄（LesRaisins）附加枪包。"),
    ("modrinth", "lr-tactical", "附属", "LesRaisins Tactical Equipements", ["战术装备", "GPL-3.0"],
     "战术装备 / 投掷物 / 消耗品扩展（GPL-3.0）。"),
    ("modrinth", "tacz-gucci-vuitton-attachments", "枪包", "[TACZ] Gucci & Vuitton Attachments", ["配件"],
     "Gucci & Vuitton 配件包：潮流外观的枪械配件。"),
    ("modrinth", "tacz-tweaks", "附属", "TaCZ Tweaks", ["优化", "GPL-3.0"],
     "一堆体验优化与可配置 tweak（GPL-3.0）。"),
    ("modrinth", "tacz-x-guns-lights-addon", "附属", "TaCZ x Guns Lights Addon", ["战术灯", "LGPL-3.0"],
     "给枪加战术灯 / 光源的扩展。"),
    ("modrinth", "daffasarsenal", "枪包", "[TACZ Addons] Daffa's Arsenal", ["枪包", "CC-BY-NC-4.0"],
     "Daffa's Arsenal：高质量枪包（CC-BY-NC-4.0）。"),
    ("modrinth", "timeless-and-classics-guns", "核心", "Timeless and Classics Guns（经典版）", ["枪械", "GPL-3.0"],
     "Timeless and Classics Guns：TaCZ 的前身 / 经典版枪械模组（GPL-3.0-or-later）。"),
    ("modrinth", "elite-x-quality-guns", "枪包", "Elite X Quality Guns", ["枪包"],
     "高画质枪械包。"),
    ("modrinth", "combat-sense", "附属", "Combat Sense", ["战斗反馈", "MIT"],
     "客户端战斗反馈：命中 / 击杀标记、镜头震动（MIT）。"),
    ("modrinth", "tacz-bullet-proof-enchant-add-on", "附属", "TACZ Bullet Proof Enchant", ["附魔", "MIT"],
     "给装备加防弹附魔（MIT）。"),
    ("modrinth", "tacz-labs", "附属", "TaCZ-Labs", ["实验室", "GPL-3.0"],
     "实验室主题扩展（GPL-3.0）。"),
    ("modrinth", "precise-manufacturing", "附属", "[TACZ] Create: Precise Manufacturing", ["机械动力", "CC-BY-NC-SA-4.0"],
     "机械动力 × TaCZ 的精密制造扩展（CC-BY-NC-SA-4.0）。"),
    ("modrinth", "deltaforce-melee-pack", "枪包", "[TACZ] DeltaForce Melee Pack", ["近战"],
     "三角洲行动近战武器包。"),
    ("modrinth", "tacz-additions", "附属", "TaCZ Additions", ["扩展"],
     "给 TaCZ 增加实用新功能。"),
    ("modrinth", "tacz-plus", "附属", "TACZ: Plus", ["合集", "MIT"],
     "TaCZ 增强合集（MIT）。"),
    ("curseforge", "tacz-durability", "附属", "TACZ: Durability", ["耐久"],
     "给 TaCZ 枪械加上耐久度。"),
    ("curseforge", "tacz-ammo-query", "附属", "TaCZ Ammo Query", ["弹药"],
     "查这颗子弹是哪把枪用的。"),
    ("curseforge", "fibers-guns-pack-for-tacz", "枪包", "Fibers' Guns Pack", ["枪包"],
     "Fibers' Guns Pack：又一款枪包。"),
    ("curseforge", "create-tacz-automation", "附属", "Create: TaCZ Automation", ["机械动力"],
     "用机械动力自动生产 TaCZ 的物品。"),
    ("curseforge", "tacz-endless-ammo", "附属", "[TaCZ] Endless Ammo", ["弹药"],
     "TaCZ 弹药库 / 无限弹药扩展。"),

    # ---- 资源包 ----
    ("modrinth", "presence-footsteps-eft", "资源包", "Presence Footsteps: EFT", ["音效", "EFT"],
     "把脚步声换成《逃离塔科夫》风格。"),
    ("modrinth", "tarkovchanin-gui", "资源包", "Tarkovchanin GUI", ["界面", "EFT"],
     "EFT 风格的界面和音效。"),
    ("curseforge", "green-tacz-crosshair", "资源包", "Green TaCZ Crosshair", ["准星"],
     "把 TaCZ 准星改成绿色。"),
]

NETEASE = [
    ("重工铸造 · TACZ 官包（网易）", "枪包", ["网易", "模组码 5855664"],
     "网易我的世界·红石公司「重工铸造」TACZ 官包：获 TaCZ 主创团队授权，2667 人评分 4.6，获取 10W+。游戏内搜模组码 5855664。"),
    ("冲锋陷阵 · Charge Into Battle（网易）", "枪包", ["网易", "模组码 5066162"],
     "红石公司「冲锋陷阵」（原作 LESHuan_20乐栓），4505 人评分 4.6，获取 10W+。游戏内搜模组码 5066162。"),
    ("麦块夫行动 · EFT 战术（网易）", "枪包", ["网易", "模组码 5592323", "EFT"],
     "红石军械·麦块夫行动：战术道具、空中炮艇，获取 5W+。游戏内搜模组码 5592323。"),
]


def find_item(source, slug):
    for it in RAW["items"]:
        if it.get("source") == source and it.get("slug") == slug:
            return it
    for it in RAW["items"]:
        if it.get("source") == source and (it.get("slug") or "").startswith(slug):
            return it
    return None


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", (s or "").lower()).strip("-")[:60]


def fetch_icon(url, name):
    if not url:
        return ""
    out = ICON_DIR / f"{name}.png"
    if out.exists() and out.stat().st_size > 0:
        return f"/assets/icons/{name}.png"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        data = urllib.request.urlopen(req, timeout=20).read()
        im = Image.open(io.BytesIO(data)).convert("RGBA")
        im.thumbnail((128, 128))
        im.save(out, "PNG", optimize=True)
        time.sleep(0.4)
        return f"/assets/icons/{name}.png"
    except Exception as e:  # noqa: BLE001
        print("icon fail:", name, e)
        return ""


def main():
    mods = []
    missing = []
    for source, slug, cat, name_override, tags, desc in CUR:
        it = find_item(source, slug)
        if not it:
            missing.append((source, slug))
            continue
        name = name_override or it.get("title") or slug
        icon = fetch_icon(it.get("icon_url"), slugify(it.get("slug") or slug))
        gv = it.get("game_versions") or []
        version = "/".join([g for g in gv[:2] if g]) if isinstance(gv, list) else ""
        src_url = it.get("source_url") or ""
        if not src_url:
            src_url = ((it.get("links") or {}).get("source") or [""])[0]
        mods.append({
            "name": name, "category": cat, "version": version,
            "author": it.get("author") or "", "size": "",
            "tags": tags, "desc": desc, "url": it.get("page_url") or "",
            "source_url": src_url, "license": it.get("license") or "",
            "icon": icon, "downloads": it.get("downloads"),
        })
    for name, cat, tags, desc in NETEASE:
        mods.append({"name": name, "category": cat, "version": "", "author": "红石公司",
                     "size": "", "tags": tags, "desc": desc, "url": "",
                     "source_url": "", "license": "", "icon": "", "downloads": None})

    out = {
        "site": {"name": "TaCZ 模组小站", "tagline": "手机兼容层可用的 TaCZ 模组导航",
                 "notice": "个人模组导航 · 不托管文件 · 访问日志用于爬虫观测测试"},
        "categories": ["整合包", "核心", "枪包", "附属", "资源包"],
        "mods": mods,
    }
    (ROOT / "public" / "mods.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print("wrote public/mods.json:", len(mods), "mods; missing:", missing)
    from collections import Counter
    print("by category:", Counter(m["category"] for m in mods))
    print("icons:", sum(1 for m in mods if m["icon"]), "| with source_url:", sum(1 for m in mods if m["source_url"]))


if __name__ == "__main__":
    main()
