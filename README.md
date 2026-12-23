# TaCZ 模组小站

在线地址：**https://tacz.pages.dev**

个人维护的 [TaCZ（Timeless and Classics Zero）](https://www.curseforge.com/minecraft/mc-mods/timeless-and-classics-zero) 模组导航站，方便在手机上用兼容层（ZalithLauncher / PojavLauncher）玩 Minecraft Java 版时快速找到模组的原始下载页。

## 站点功能

- 移动端卡片式模组列表，支持分类筛选与关键字搜索
- 下载按钮直达原始发布页（CurseForge / Modrinth / GitHub 等），**本站不托管任何文件**
- 模组数据以 JSON 提供：https://tacz.pages.dev/mods.json

## 分类

核心 / 枪包 / 配件 / 弹药 / 资源包 / 依赖库 / 其他

## 关于爬虫观测

本站同时用于**爬虫观测测试**：所有请求（时间 / IP / User-Agent / 路径 / 国家）会写入日志用于统计研究，不采集任何个人身份信息，也不出售数据。

- 站点地图：https://tacz.pages.dev/sitemap.xml
- AI 说明：https://tacz.pages.dev/llms.txt

## 源码结构

```
public/            静态站点（index.html / mods.json / robots.txt / sitemap.xml / llms.txt）
public/vendor/     开源前端库（Bootstrap 5 / Bootstrap Icons / Animate.css / AOS）
functions/         Cloudflare Pages Functions 入口（日志 + 蜜罐 + 静态兜底）
worker/core.js     核心逻辑：全请求日志（D1）/ UA 分类 / 蜜罐路径
worker/            Worker 入口（workers.dev）
migrations/        D1 表结构
tools/report.py    拉取 D1 日志并生成 UA 分类报告
```

## 部署

```bash
# 需要 Cloudflare 账号与 API Token（Pages:Edit + D1:Edit）
export CLOUDFLARE_API_TOKEN=...
export CLOUDFLARE_ACCOUNT_ID=...
npx wrangler pages deploy --project-name tacz --branch main
```
