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

    # ---- 热门原包（B站 / CurseForge 热门，含网易三包的原作）----
    ("curseforge", "tacz-charge-into-battle-reboot-pack", "枪包", "CIBR 冲锋陷阵：重启（网易「冲锋陷阵」原作）", ["枪包", "网易原作", "LESHUAN_20"],
     "「冲锋陷阵」重制版（Charge into Battle: Reboot），作者 LESHAN_20乐拴（网易版「冲锋陷阵」的原作）；带武器工作台，支持 1.18.2–1.20.1。"),
    ("curseforge", "tacz-tacz-from-tarkov-gunpack", "枪包", "Tacz from Tarkov（网易「麦块夫行动」原作）", ["枪包", "EFT", "网易原作"],
     "《逃离塔科夫》武器包（网易「麦块夫行动 / EFT 战术」的原作），作者 DianDaoFish；需 TaCZ:Arcana + Kotlin for Forge，1.20.1。"),
    ("curseforge", "tacz-ms-mobius-gunpack", "枪包", "MS-莫比乌斯枪械包（MS-Mobius）", ["枪包", "科幻"],
     "sf2403 的莫比乌斯枪械包：大量未来 / 科幻风格武器与配件。"),
    ("curseforge", "tacz-perseus-gun-pack", "枪包", "英仙座枪包（Perseus Gun Pack）", ["枪包", "热门"],
     "英仙座（Perseus）：各种游戏里的名枪合集，B 站人气很高。"),
    ("curseforge", "suffuse-gunsmoke", "枪包", "Suffuse GunSmoke", ["枪包", "写实"],
     "Suffuse GunSmoke：写实风大枪包（60 万+ 下载）。"),
    ("curseforge", "tacz-gunpowder-revolution-great-war-gunpack", "枪包", "Gunpowder Revolution: Great War（一战主题）", ["枪包", "一战"],
     "一战主题枪包：1850 到一战的武器。"),
    ("curseforge", "tacz-classics-reborn", "枪包", "Classics Reborn（经典重制）", ["枪包"],
     "把 TaC 经典枪械重制的枪包（部分功能需 TaCZ:Arcana）。"),
    ("curseforge", "tacz-the-division-gunpack", "枪包", "The Division gunpack（全境封锁）", ["枪包"],
     "《全境封锁》主题枪包，作者 youde79。"),
    ("curseforge", "tacz-call-of-duty-warzone-gunpack", "枪包", "Call of Duty Warzone Gunpack（使命召唤战区）", ["枪包", "COD"],
     "使命召唤：战区主题枪包（30 万+ 下载），多人合作作品。"),
    ("curseforge", "tacz-cyber-armorer", "枪包", "Cyber Armorer（赛博军械师）", ["枪包", "赛博朋克"],
     "《赛博朋克 2077》主题枪包（作者 Koei），含不朽武器变体。"),
    ("curseforge", "tacz-create-armorer-koei", "枪包", "Create Armorer（机械动力枪包）", ["枪包", "机械动力", "CC 4.0"],
     "机械动力风格的枪包（作者 Koei，CC 4.0 协议）。"),
    ("curseforge", "tacz-tti-gunpack-by-koei", "枪包", "TTI Gun Pack（作者 Koei）", ["枪包"],
     "TTI 枪械包（作者 Koei，26 万下载）。"),
    ("curseforge", "tacz-emx-gunsmith-gunpack", "枪包", "CUST-Gunsmith gunpack（EMX 系列）", ["枪包", "EMX", "CC BY-NC 3.0"],
     "EMX / CUST 枪匠系列枪包（sf2403，CC BY-NC 3.0）。"),
    ("curseforge", "tacz-42labs-gunpack", "枪包", "42Labs gunpack", ["枪包", "LR"],
     "含枪械、近战、手雷、医疗品和护甲的枪包。"),
    ("curseforge", "alex-kims-gunpack-tacz-gun-pack", "枪包", "Alex Kim's Gunpack", ["枪包"],
     "Alex Kim 的枪包（5 万下载）。"),
    ("curseforge", "tacz-arips-pack-by-astrallin", "枪包", "ARIPS Content Expansion Pack（A.R.I.P）", ["枪包", "配件"],
     "ARIPS 内容扩展包（34.9 万下载）。"),
    ("curseforge", "tacz-weapons-and-tactics", "枪包", "Weapons and Tactics（WaT）", ["枪包"],
     "战术风格枪包，支持 1.20.1 / 1.21.1。"),
    ("curseforge", "tacz-halo-gun-pack", "枪包", "Halo Gun Pack（光环）", ["枪包", "光环"],
     "光环主题枪包。"),
    ("curseforge", "tacz-halo-weapon-pack-for-tacz", "枪包", "Halo Weapon Pack（光环）", ["枪包", "光环"],
     "另一款光环武器包。"),
    ("curseforge", "tacz-enlisted-gunpack", "枪包", "Enlisted Gunpack（二战）", ["枪包", "二战"],
     "二战主题枪包（Enlisted 风格），需 Endless Ammo。"),
    ("curseforge", "tacz-world-war-2-gunpack", "枪包", "World War 2 gunpack（二战）", ["枪包", "二战"],
     "二战枪包。"),
    ("curseforge", "tacz-lavender-wwi", "枪包", "Lavender WWI: Beneath the Wire（一战）", ["枪包", "一战"],
     "一战主题枪包。"),
    ("curseforge", "tacz-project-pneuma", "附属", "TACZ: Project Pneuma（手感重制）", ["手感", "弹道"],
     "手感重制：自由枪轴、真实弹道与无极变倍（滚轮在镜内缩放）。"),
    ("curseforge", "locknar-door-kick", "附属", "Tacz-Animation-Additions（动画扩展）", ["动画"],
     "TaCZ 动作扩展：长按 R 查弹、持枪移动、匍匐、踢门、镜枪观察等动画。"),
]

EXTRA = [
    {"name": "独特武装（Rhodes_koei · B站热门）", "category": "枪包", "author": "Rhodes_koei",
     "tags": ["B站", "付费", "爱发电"],
     "desc": "B 站 UP 主 Rhodes_koei 的枪包（B 站 19 万播放，合集 460 万播放）：链锯剑、热能武士刀、爆弹枪等；爱发电 20 元付费，需 TaCZ 1.1.7+。",
     "url": "https://afdian.com/item/d905e7f02e4611f0b7ca52540025c377",
     "source_url": "https://space.bilibili.com/407541278", "license": "", "icon": "", "downloads": None},
    {"name": "TaCZ 默认枪包（TAC Zero Default Pack）", "category": "枪包", "author": "TaCZ 团队（起重基喵）",
     "tags": ["官方", "默认", "网易「重工铸造」原作"],
     "desc": "TaCZ 本体自带的官方枪包（54 把枪）；网易版「重工铸造·TACZ 官包」的原作即 TaCZ 官方团队（B 站 @起重基喵）。安装 TaCZ 本体即可获得。",
     "url": "https://www.curseforge.com/minecraft/mc-mods/timeless-and-classics-zero",
     "source_url": "", "license": "", "icon": "", "downloads": None},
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
    for e in EXTRA:
        mods.append({"name": e["name"], "category": e["category"], "version": "", "author": e["author"],
                     "size": "", "tags": e["tags"], "desc": e["desc"], "url": e["url"],
                     "source_url": e["source_url"], "license": e["license"], "icon": e["icon"],
                     "downloads": e["downloads"]})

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
