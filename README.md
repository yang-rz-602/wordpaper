# 🖼️ IELTS 背单词壁纸神器 (IELTS Wallpaper Vocabulary)

<p align="center">
  <img src="assets/cover.png" alt="IELTS 背单词壁纸神器" width="820">
</p>

> 让 Windows 桌面每小时自动换一张「单词壁纸」——边用电脑边背雅思单词。
> Turn your Windows desktop into an IELTS vocabulary trainer — a new word wallpaper every hour.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Platform: Windows](https://img.shields.io/badge/Platform-Windows-0078D6.svg)](https://www.microsoft.com/windows)

---

## ✨ 特性 / Features

| 中文 | English |
|------|---------|
| 🕐 每小时自动更换单词壁纸 | Auto-rotate a word wallpaper every hour |
| 🎨 高清竖屏壁纸 1440×2560 | High-res portrait wallpaper 1440×2560 |
| 🔤 单词大写 + 小写同时显示 | Word shown in ALL-CAPS **and** lowercase |
| 📖 实时在线查词：音标 / 词性 / 多释义 / 例句 | Live dictionary: phonetics / POS / multiple senses / example |
| 🗣️ 离线朗读（Windows 自带英语语音） | Offline read-aloud (Windows built-in English voice) |
| 🖱️ 桌面悬浮控制窗口：上一个 / 下一个 | Desktop floating controller: prev / next |
| 🧲 窗口任意位置可拖动 | Window draggable anywhere |
| 📅 学习进度自动保存 | Progress auto-saved (`progress.json`) |
| 🧹 旧壁纸自动清理，磁盘不膨胀 | Old wallpapers auto-cleaned |
| 🔁 任务计划程序定时运行 | Windows Task Scheduler integration |

---

## 📦 依赖 / Dependencies

- **Python 3.10+** (开发环境 3.14)
- 第三方包（其余均为 Python 标准库）：
  - `Pillow` — 壁纸图像渲染
  - `pyttsx3` — 离线朗读（Windows SAPI）
- Windows 专用：`tkinter`、`ctypes`、`winreg`、`System.Speech`

```bash
pip install -r requirements.txt
```

> 💡 提示：`pyttsx3` 会自动安装 `pywin32`/`comtypes` 依赖；朗读使用 Windows 自带的
> **Microsoft Zira (en-US)** 语音，完全离线，无需联网。

---

## 🚀 快速开始 / Quick Start

### 1. 安装依赖 / Install dependencies

```bash
pip install -r requirements.txt
```

### 2. 立即生成一张壁纸 / Generate one wallpaper now

```bash
python wallpaper.py
```

### 3. 启动桌面控制窗口 / Launch the desktop controller

**双击 `controller.pyw`**（推荐，无控制台窗口），或：

```bash
python controller.py
```

控制窗口功能：

```
┌─ IELTS 背单词 ✕ ──────────────┐
│       ABANDON                 │
│       abandon                 │
│      /əˈbændən/               │
│       放弃；抛弃               │
│  [verb]                       │
│   • To give up or leave...    │
│   例: He abandoned the idea.  │
│  [noun]                       │
│   • ...
│           12 / 124            │
│  ┌─────────┐ ┌─────────┐     │
│  │◀ 上一个 │ │下一个 ▶ │      │
│  └─────────┘ └─────────┘     │
│  ┌─────────────────────────┐  │
│  │ 🔊 朗读当前单词          │  │
│  └─────────────────────────┘  │
└───────────────────────────────┘
```

---

## ⏰ 每小时自动轮换 / Hourly Auto-rotation

### 方式一：Windows 任务计划程序（推荐）

用 PowerShell（管理员或当前用户）注册每小时任务：

```powershell
# 每小时运行一次 wallpaper.py（默认子命令即取下一个单词）
$action  = New-ScheduledTaskAction -Execute "python" `
           -Argument "`"D:\背单词神器\wallpaper.py`"" `
           -WorkingDirectory "D:\背单词神器"
$trigger = New-ScheduledTaskTrigger -Once -At (Get-Date) -RepetitionInterval (New-TimeSpan -Hours 1)
Register-ScheduledTask -TaskName "IELTSWallpaper" -Action $action -Trigger $trigger -Force
```

> ⚠️ 若文件夹路径含中文，请确保 PowerShell 以 UTF-8 编码运行。
> 项目内也提供了 `install_task.bat`（双击即可，自动定位脚本所在目录）。

### 方式二：手动切换

点击控制窗口的「◀ 上一个 / 下一个 ▶」，或命令行：

```bash
python wallpaper.py --next    # 下一个单词
python wallpaper.py --prev    # 上一个单词
python wallpaper.py --word sustainable   # 指定单词
python wallpaper.py --reset   # 从头开始（清空进度）
```

---

## 🛠️ 自定义 / Customization

所有配置都在 `wallpaper.py` 顶部的常量里：

| 常量 | 说明 | 默认值 |
|------|------|--------|
| `WALLPAPER_W / H` | 壁纸分辨率（竖屏） | 1440 × 2560 |
| `FONT_CJK` | 中文字体 | 微软雅黑 |
| `FONT_EN` | 英文字体 | Arial Bold |

- **词汇表**：编辑 `words.py` 的 `IELTS_WORDS` 列表，格式为 `(英文, 中文)` 元组。
- **图片来源**：壁纸配图来自 loremflickr（按单词关键词搜索），缓存于 `cache/`。
- **词典**：英英释义/音标/例句来自免费 API [dictionaryapi.dev](https://dictionaryapi.dev)。

---

## 🗂️ 项目结构 / Project Structure

```
背单词神器/
├── wallpaper.py        # 主脚本：查词→配图→渲染→设壁纸
├── controller.py       # 桌面悬浮控制窗口（tkinter）
├── controller.pyw      # 无控制台启动入口（推荐双击这个）
├── words.py            # 内置 124 个雅思核心词汇表
├── start_controller.bat  # 控制器启动器（双击运行，无控制台窗口）
├── run_controller.cmd    # 备用启动器（与上面等价，pythonw）
├── install_task.bat      # 注册每小时定时任务（双击运行）
├── requirements.txt      # Python 依赖
├── progress.json         # 学习进度（自动生成）
├── output/               # 生成的壁纸（自动清理，仅保留当前一张，已 gitignore）
└── cache/                # 图片缓存（自动生成，已 gitignore）
```

---

## ❓ 常见问题 / Troubleshooting

**Q: 双击 `controller.pyw` 没反应？**
A: 先确认 Python 已安装并加入 PATH；在命令行运行 `python controller.py` 查看报错。
若提示 `Can't find a usable init.tcl`，设置环境变量：
```
TCL_LIBRARY=C:\Python314\tcl\tcl8.6
TK_LIBRARY=C:\Python314\tcl\tk8.6
```
（按你的 Python 安装路径调整）

**Q: 朗读没有声音？**
A: 朗读使用 Windows 自带的 `Microsoft Zira Desktop` 英语语音（离线）。
在「设置 → 时间和语言 → 语音」中确认已安装英语语音；否则朗读会静默失败。

**Q: 查词/图片偶尔失败？**
A: 词典和图片依赖网络（dictionaryapi.dev / loremflickr）。网络波动时会自动
回退为「纯色渐变背景 + 中文释义」，不影响使用。

**Q: 支持 Mac/Linux 吗？**
A: 目前仅支持 Windows（使用了 `ctypes`/`winreg`/System.Speech 等 Windows 特性）。
欢迎提交 PR 适配其他平台。

---

## 🤝 贡献 / Contributing

欢迎提 Issue、Star ⭐、Fork 和 PR！
- 新增词汇：在 `words.py` 的 `IELTS_WORDS` 中添加 `(word, 中文释义)`。
- 新功能：壁纸风格、更多发音、进度统计、学习提醒等。

---

## 📄 许可 / License

[MIT License](LICENSE) © 2026 Runze Yang (杨润泽)

---

## 🙏 致谢 / Credits

- 免费词典 API：[dictionaryapi.dev](https://dictionaryapi.dev)
- 免费配图：[loremflickr.com](https://loremflickr.com)
- 离线朗读：Windows System.Speech / Microsoft Zira
