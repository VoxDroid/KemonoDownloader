# KemonoDownloader 自定义版（中文说明）

本项目基于 [VoxDroid/KemonoDownloader](https://github.com/VoxDroid/KemonoDownloader) **v5.16.0**（上游最终版本，commit `44e9765`）构建，在保留原功能的基础上增加了两项便于按时间整理作品的自定义功能。

> 上游项目已进入归档状态，后续新功能由 Pawchive Downloader 承接。本 fork 仅维护下面列出的自定义改动。

---

## 一键下载

前往 [Releases](https://github.com/wssbshzzw114514/KemonoDownloader/releases) 下载 Windows x64 单文件 exe：

- `KemonoDownloader-v5.16.0-custom-2-DateFilter.exe`：仅含“按发布时间筛选”
- `KemonoDownloader-v5.16.0-custom-2-DateFilter-PublishDateFilename.exe`：**推荐**，含全部自定义功能

首次运行时 Windows 可能提示“未知发布者”，请选择“更多信息 → 仍要运行”。程序不需要安装，解压/下载后直接双击即可。

---

## 本 fork 新增功能

### 1. 按发布时间区间下载

位置：**Creator Downloader** 标签页右侧，作品列表上方的搜索框下面。

1. 勾选「按发布时间筛选」
2. 选择起始日期和结束日期（**含首尾**）
3. 点击漏斗按钮应用，程序会重新获取该创作者的作品
4. 之后使用「全选」或下载按钮，就只会下载该时间段内发布的作品

说明：

- 依据站点 API 的 `published` 字段判断；缺失时回退到 `added` / `edited`
- 普通下载和「快速模式」都会遵守该筛选
- 取不到日期的作品在筛选开启时会被跳过

### 2. 用发布日期命名文件

位置：**设置 → Creator downloader customization → 在文件名中使用发布日期**（默认关闭）。

开启后，下载文件会自动加上 `YYYY-MM-DD_` 前缀，例如：

```text
2026-01-07_image.png
2026-01-07_1_image.png      # 同时开启自动重命名时
```

同时，文件名模板新增 `{published}` 占位符，并提供预设「发布日期 + 原文件名」：

```text
{published}_{orig_name}
```

该命名规则覆盖：

- Creator Downloader（创作者下载）
- Post Downloader（单帖下载）
- Thumbnail Downloader（缩略图下载）

日期缺失时不会报错，也不会中断下载，只是不加前缀。

---

## 原有主要功能

- 从 Kemono.cr、Coomer.st、Pawchive.pw 下载创作者或单个作品
- 并发下载、文件去重、扩展名过滤
- 标题关键词搜索、分页浏览、预览
- 历史记录与收藏
- 代理 / Tor 支持
- 多语言界面（英语、日语、韩语、简体中文）

---

## 从源码运行

```bash
git clone https://github.com/wssbshzzw114514/KemonoDownloader.git
cd KemonoDownloader
git checkout feature/publish-date-range-filter
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

运行：

```bash
python -m kemonodownloader
```

打包成单文件 exe（PyInstaller）：

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed --name KemonoDownloader ^
  --icon assets/icons/KemonoDownloader.ico ^
  --paths src ^
  --add-data "src/kemonodownloader/resources;resources" ^
  --add-data "src/kemonodownloader/resources;kemonodownloader/resources" ^
  --hidden-import socks --hidden-import bs4 ^
  src/kemonodownloader/__main__.py
```

运行测试：

```bash
pytest -q
```

---

## 已知限制

- 上游 v5.16.0 已停止维护，站点结构变化可能导致下载失败。
- Kemono.cr / Coomer.st 的全分辨率媒体服务器曾出现不稳定；缩略图服务器通常仍可用。
- 本程序不会绕过登录墙；私密内容需要站点自身的访问权限。
- 发布版未代码签名，Windows 可能给出安全提示。

---

## 相关链接

- 自定义版 Release：<https://github.com/wssbshzzw114514/KemonoDownloader/releases>
- 上游仓库：<https://github.com/VoxDroid/KemonoDownloader>
- 功能合并 PR：<https://github.com/VoxDroid/KemonoDownloader/pull/110>
- 许可证：MIT（沿用上游）

请仅将本工具用于个人备份和合法用途，尊重创作者版权与站点规则。
