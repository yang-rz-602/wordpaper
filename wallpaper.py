# -*- coding: utf-8 -*-
"""
IELTS 壁纸学习工具 —— 主脚本
每次运行：挑一个单词 -> 查词典(音标/词性/定义/例句) -> 下载配图 ->
用大字渲染成语境壁纸 -> 设为 Windows 壁纸。

用法:
    python wallpaper.py run           # 挑下一个单词并生成壁纸(默认)
    python wallpaper.py run --word X  # 强制指定单词
    python wallpaper.py reset         # 从头开始(清空进度)
"""
import argparse
import ctypes
import hashlib
import json
import os
import sys
import time
import urllib.parse
import urllib.request

from PIL import Image, ImageDraw, ImageFont

# ---------------- 路径常量 ----------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CACHE_DIR = os.path.join(BASE_DIR, "cache")
PROGRESS_FILE = os.path.join(BASE_DIR, "progress.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)
os.makedirs(CACHE_DIR, exist_ok=True)

# ---------------- 渲染参数 ----------------
# 显示器2为竖屏 1440×2560；这里是竖版壁纸分辨率
WALLPAPER_W, WALLPAPER_H = 1440, 2560   # 竖屏壁纸
FONT_CJK = "C:/Windows/Fonts/msyh.ttc"  # 微软雅黑(中文)
FONT_EN = "C:/Windows/Fonts/ARIALBD.TTF"  # 英文加粗(Arial)
FALLBACK_FONT = "C:/Windows/Fonts/arial.ttf"

from words import get_words  # 导入内置词汇表


def find_font(*paths):
    for p in paths:
        if p and os.path.exists(p):
            return p
    return None


def load_font(size, for_chinese=False):
    """加载字体；中文字体用微软雅黑，英文字体用 Arial。"""
    if for_chinese:
        path = find_font(FONT_CJK, "C:/Windows/Fonts/msyhbd.ttc",
                         "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/msyh.ttf")
    else:
        path = find_font(FONT_EN, FALLBACK_FONT, "C:/Windows/Fonts/ARIAL.TTF")
    if not path:
        path = FALLBACK_FONT
    return ImageFont.truetype(path, size)


# ---------------- 单词进度管理 ----------------
# progress.json 结构:
#   { "current_index": int, "words": [word, word, ...] }  当前指针指向的单词
#   支持上一个/下一个双向导航

def load_progress():
    default = {"current_index": 0}
    if os.path.exists(PROGRESS_FILE):
        try:
            with open(PROGRESS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return default


def save_progress(prog):
    with open(PROGRESS_FILE, "w", encoding="utf-8") as f:
        json.dump(prog, f, ensure_ascii=False, indent=2)


def current_word(words, prog):
    """返回当前指针指向的 (word, zh)。"""
    idx = int(prog.get("current_index", 0)) % len(words)
    return words[idx], idx


def navigate(words, prog, direction=1):
    """direction=1 下一个, -1 上一个。返回 (word_pair, new_index)。"""
    n = len(words)
    old = int(prog.get("current_index", 0))
    new_idx = (old + direction) % n
    prog["current_index"] = new_idx
    save_progress(prog)
    return words[new_idx], new_idx


def find_word_index(words, word):
    """按单词名找索引，找不到返回 None。"""
    for i, w in enumerate(words):
        if w[0] == word:
            return i
    return None


# ---------------- 单词信息查询(词典 API) ----------------
def fetch_word_info(word):
    """从 dictionaryapi.dev 查询音标/词性/定义/例句。返回 dict 或 None。"""
    # 单词先做 URL 编码，防止特殊字符改变请求路径(目标域名固定)
    word_q = urllib.parse.quote(word, safe="")
    url = f"https://api.dictionaryapi.dev/api/v2/entries/en/{word_q}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        entry = data[0]
        phonetic = entry.get("phonetic") or ""
        meanings = entry.get("meanings", [])
        if not phonetic:
            # 尝试从 phonetics 里找 text
            for ph in entry.get("phonetics", []):
                if ph.get("text"):
                    phonetic = ph["text"]
                    break
        # 收集所有词性及各自的多个释义
        meanings_out = []
        for m in meanings:
            pos = m.get("partOfSpeech", "") or ""
            defs = [d.get("definition", "").strip()
                    for d in m.get("definitions", []) if d.get("definition")]
            if not defs:
                continue
            example = ""
            for d in m.get("definitions", []):
                if d.get("example"):
                    example = d["example"].strip()
                    break
            meanings_out.append({"pos": pos, "defs": defs, "example": example})

        # 兼容旧字段: 取第一个有意义(供壁纸/旧逻辑使用)
        first = meanings_out[0] if meanings_out else {}
        return {
            "word": word,
            "phonetic": phonetic,
            "meanings": meanings_out,               # 全部词性+多个释义
            "pos": first.get("pos", ""),
            "definition": (first.get("defs") or [""])[0] if first else "",
            "example": first.get("example", "") if first else "",
        }
    except Exception as e:
        print(f"[warn] 查词失败 {word}: {e}")
        return None


# ---------------- 配图下载与缓存 ----------------
def cache_path(word):
    digest = hashlib.md5(word.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, f"{digest}.jpg")


def download_image(word):
    """从 loremflickr 按单词关键词下载一张配图，返回本地路径。"""
    cache = cache_path(word)
    if os.path.exists(cache):
        return cache
    # 优先按单词过滤；失败则不带过滤随机图。
    # 用竖版 720x1280 取图，更接近壁纸比例，放大倍数小、更清晰。
    # 单词先做 URL 编码，防止特殊字符改变请求路径(目标域名固定)
    word_q = urllib.parse.quote(word, safe="")
    urls = [
        f"https://loremflickr.com/720/1280/{word_q}",
        f"https://loremflickr.com/720/1280/",
    ]
    for url in urls:
        try:
            req = urllib.request.Request(
                url, headers={"User-Agent": "Mozilla/5.0",
                              "Accept": "image/*"})
            # 跟随真实图片文件(浏览器也会这样)
            # loremflickr.com/{size}/{word} 直接返回图片字节
            data = urllib.request.urlopen(req, timeout=25).read()
            if len(data) > 2000:  # 基本有效图片
                with open(cache, "wb") as f:
                    f.write(data)
                return cache
        except Exception as e:
            print(f"[warn] 下载图片失败({url}): {e}")
            continue
    return None


def open_image_fit(path, w, h):
    """打开图片并居中裁剪填充到 w x h。"""
    img = Image.open(path).convert("RGB")
    iw, ih = img.size
    scale = max(w / iw, h / ih)
    nw, nh = int(iw * scale + 0.5), int(ih * scale + 0.5)
    img = img.resize((nw, nh), Image.LANCZOS)
    left = (nw - w) // 2
    top = (nh - h) // 2
    img = img.crop((left, top, left + w, top + h))
    return img


# ---------------- 大字渲染 ----------------
def wrap_text(draw, text, font, max_width):
    """按像素宽度换行。"""
    lines = []
    for paragraph in text.split("\n"):
        words = paragraph.split(" ")
        line = ""
        for w_ in words:
            test = (line + " " + w_).strip()
            if draw.textlength(test, font=font) <= max_width:
                line = test
            else:
                if line:
                    lines.append(line)
                line = w_
        if line:
            lines.append(line)
    return lines


def render_wallpaper(info, image_path, out_path):
    """合成竖屏壁纸图：所有内容水平+垂直居中。"""
    bg = open_image_fit(image_path, WALLPAPER_W, WALLPAPER_H)

    # 半透明深色遮罩，保证文字可读
    overlay = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.rectangle([0, 0, bg.size[0], bg.size[1]], fill=(0, 0, 0, 160))
    bg = Image.alpha_composite(bg.convert("RGBA"), overlay).convert("RGB")

    draw = ImageDraw.Draw(bg)
    word = info["word"]
    word_zh = info.get("zh", "")

    # 顶部标签(居中)
    label_font = load_font(34, for_chinese=True)
    label = "IELTS VOCABULARY · 每日一词"
    label_w = draw.textlength(label, font=label_font)
    draw.text(((WALLPAPER_W - label_w) / 2, 70), label, font=label_font, fill=(255, 215, 0))

    # ---- 单词(超大、居中，同时显示全大写 + 全小写) ----
    word_size = 260 if len(word) <= 7 else (210 if len(word) <= 10 else 170)
    word_font = load_font(word_size, for_chinese=False)
    word_up = word.upper()
    word_lo = word.lower()
    word_up_w = draw.textlength(word_up, font=word_font)

    # 全小写行(略小一号，放在全大写下方)
    lower_size = max(int(word_size * 0.55), 70)
    lower_font = load_font(lower_size, for_chinese=False)
    word_lo_w = draw.textlength(word_lo, font=lower_font)

    # 音标/词性行（较窄，居中）
    ph = info.get("phonetic", "")
    pos = info.get("pos", "")
    ph_line = f"{ph}   [{pos}]".strip() if ph or pos else ""
    ph_font = load_font(42, for_chinese=False)
    def_font = load_font(40, for_chinese=False)
    ex_font = load_font(34, for_chinese=False)
    zh_font = load_font(72, for_chinese=True)

    # 计算各块文本宽度，用于横向居中
    ph_w = draw.textlength(ph_line, font=ph_font) if ph_line else 0
    zh_w = draw.textlength(word_zh, font=zh_font)

    # ---- 收集所有释义(多词性+多意思) ----
    pos_font = load_font(46, for_chinese=False)
    line_h_pos = 70      # 词性标题行高
    line_h_def = 62      # 释义行高
    line_h_ex = 52       # 例句行高
    gap_pos = 22         # 每个词性标题前的间距
    MAX_SENSE_TOTAL = 10

    meanings = info.get("meanings") or []
    # 计划: (kind, text) kind ∈ {pos, def, ex}
    sense_plan = []
    # 每个词性只显示第一句释义
    for mean in meanings:
        pos = mean.get("pos") or ""
        if pos:
            sense_plan.append(("pos", f"[{pos}]"))
        for d in (mean.get("defs") or [])[:1]:
            sense_plan.append(("def", "• " + d))
        ex = mean.get("example") or ""
        if ex:
            sense_plan.append(("ex", "例: " + ex))
        if len(sense_plan) >= MAX_SENSE_TOTAL:
            break

    # 包装成物理行
    phys = []
    for kind, text in sense_plan:
        f = pos_font if kind == "pos" else (def_font if kind == "def" else ex_font)
        for line in wrap_text(draw, text, f, WALLPAPER_W - 240):
            phys.append((kind, line))

    def _line_h(kind):
        if kind == "pos":
            return line_h_pos + gap_pos
        if kind == "def":
            return line_h_def
        return line_h_ex

    # ---- 垂直居中：计算整块总高度并居中 ----
    gap_word_lower = 14      # 全大写与全小写之间的间距
    gap_word_ph = 30         # 全小写与音标之间的间距
    gap_ph_zh = 36
    gap_zh_def = 44
    lower_block_h = int(lower_size * 1.25)  # 全小写行占位高度

    total_h = (word_size + gap_word_lower + lower_block_h +
               gap_word_ph +
               (76 if ph_line else 0) + gap_ph_zh +
               92 + gap_zh_def +
               sum(_line_h(kind) for kind, _ in phys))

    # 内容块顶部起始Y(垂直居中)
    y = (WALLPAPER_H - total_h) / 2
    y += 20  # 视觉上略偏上，避开顶部标签

    # 全大写单词(超大、水平居中)
    draw.text(((WALLPAPER_W - word_up_w) / 2, y), word_up, font=word_font,
              fill=(255, 255, 255), stroke_width=4, stroke_fill=(0, 0, 0))
    y += word_size + gap_word_lower

    # 全小写单词(略小、水平居中)
    draw.text(((WALLPAPER_W - word_lo_w) / 2, y), word_lo, font=lower_font,
              fill=(210, 220, 235), stroke_width=3, stroke_fill=(0, 0, 0))
    y += lower_block_h + gap_word_ph

    # 音标(水平居中)
    if ph_line:
        draw.text(((WALLPAPER_W - ph_w) / 2, y), ph_line, font=ph_font, fill=(200, 220, 255))
        y += 76 + gap_ph_zh
    else:
        y += gap_ph_zh

    # 中文释义(水平居中、大号黄字)
    draw.text(((WALLPAPER_W - zh_w) / 2, y), word_zh, font=zh_font,
              fill=(255, 215, 0), stroke_width=3, stroke_fill=(0, 0, 0))
    y += 92 + gap_zh_def

    # 全部释义(词性标题+定义+例句)
    colors = {"pos": (255, 200, 120), "def": (235, 235, 235), "ex": (165, 215, 190)}
    for kind, line in phys:
        f = pos_font if kind == "pos" else (def_font if kind == "def" else ex_font)
        lw = draw.textlength(line, font=f)
        draw.text(((WALLPAPER_W - lw) / 2, y), line, font=f, fill=colors[kind])
        y += _line_h(kind)

    bg.save(out_path, "JPEG", quality=92)
    return out_path


# ---------------- Windows 设壁纸 ----------------
SPI_SETDESKWALLPAPER = 0x0014
SPIF_UPDATEINIFILE = 0x01
SPIF_SENDCHANGE = 0x02
# 壁纸样式(注册表 WallpaperStyle / TileWallpaper)
STYLE_CONTAIN = 6      # 适应(Fit)：完整显示、不变形、留黑边，两屏都居中
STYLE_STRETCH = 2      # 拉伸：铺满但可能变形


def set_wallpaper(path, style=STYLE_CONTAIN):
    """设为壁纸。style 用注册表的值；默认"适应(Fit)"兼顾横竖两屏。"""
    abs_path = os.path.abspath(path)
    if not os.path.exists(abs_path):
        raise FileNotFoundError(abs_path)
    # 写注册表设置壁纸样式
    import winreg
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                             r"Control Panel\Desktop", 0, winreg.KEY_SET_VALUE)
        wall = str(style)
        if wall in ("2", "6", "10"):
            winreg.SetValueEx(key, "WallpaperStyle", 0, winreg.REG_SZ, wall)
            winreg.SetValueEx(key, "TileWallpaper", 0, winreg.REG_SZ, "0")
        winreg.CloseKey(key)
    except Exception as e:
        print(f"[warn] 设置壁纸样式失败: {e}")
    result = ctypes.windll.user32.SystemParametersInfoW(
        SPI_SETDESKWALLPAPER, 0, abs_path, SPIF_UPDATEINIFILE | SPIF_SENDCHANGE)
    return result


def cleanup_output(keep_path=None):
    """删除 output/ 中的旧壁纸，只保留 keep_path(当前壁纸)。
    Windows 会把壁纸转码缓存到系统目录，删除历史文件是安全的。"""
    removed = 0
    for name in os.listdir(OUTPUT_DIR):
        if not name.lower().endswith((".jpg", ".jpeg", ".png")):
            continue
        p = os.path.join(OUTPUT_DIR, name)
        if keep_path and os.path.abspath(p) == os.path.abspath(keep_path):
            continue
        try:
            os.remove(p)
            removed += 1
        except OSError as e:
            print(f"[warn] 删除旧壁纸失败 {name}: {e}")
    if removed:
        print(f"[ok] 已清理 {removed} 张旧壁纸")


# ---------------- 主流程 ----------------
def generate_for_word(word, zh):
    """根据单词生成壁纸并设置为系统壁纸。返回 (out_path, info)。"""
    print(f"[info] 单词: {word}  ({zh})")

    # 1. 查词
    info = fetch_word_info(word)
    if not info:
        info = {"word": word, "phonetic": "", "pos": "",
                "definition": "", "example": "", "meanings": []}
    info["zh"] = zh

    # 2. 取图
    img_path = download_image(word)
    if not img_path:
        print("[warn] 未能获取配图，改用纯色渐变背景。")
        img_path = make_fallback_bg(word)

    # 3. 渲染
    ts = time.strftime("%Y%m%d_%H%M%S")
    out_path = os.path.join(OUTPUT_DIR, f"wallpaper_{word}_{ts}.jpg")
    render_wallpaper(info, img_path, out_path)

    # 4. 设壁纸
    ok = set_wallpaper(out_path)
    print(f"[ok] 已生成并设置壁纸: {out_path}  设置结果: {bool(ok)}")

    # 5. 清理旧壁纸，output/ 只保留当前这一张，避免越积越多占磁盘
    if ok:
        cleanup_output(keep_path=out_path)
    return out_path, info


def run(word_override=None, direction=1):
    """主流程。direction: 1=下一个, -1=上一个；word_override 指定单词时优先。"""
    words = get_words()
    prog = load_progress()

    if word_override:
        idx = find_word_index(words, word_override)
        if idx is None:
            print(f"[error] 词汇表里没有 {word_override}")
            sys.exit(1)
        prog["current_index"] = idx
        save_progress(prog)
        word, zh = words[idx]
    else:
        word_pair, idx = navigate(words, prog, direction)
        word, zh = word_pair

    out_path, info = generate_for_word(word, zh)
    total = len(words)
    print(f"[info] 单词 {idx + 1}/{total}：{word} ({zh})")
    return out_path, info


def make_fallback_bg(word):
    """无网络时生成一张纯渐变底图兜底。
    颜色由单词 SHA-256 推导：同一单词颜色固定，不依赖随机数。"""
    digest = hashlib.sha256(word.encode("utf-8")).hexdigest()

    def _c(offset, lo, hi):
        return lo + int(digest[offset:offset + 2], 16) % (hi - lo)

    c1 = (_c(0, 20, 90), _c(2, 30, 100), _c(4, 60, 130))
    c2 = (_c(6, 90, 180), _c(8, 100, 200), _c(10, 120, 220))
    img = Image.new("RGB", (WALLPAPER_W, WALLPAPER_H), c1)
    draw = ImageDraw.Draw(img)
    for i in range(0, WALLPAPER_H, 2):
        ratio = i / WALLPAPER_H
        color = tuple(int(c1[k] + (c2[k] - c1[k]) * ratio) for k in range(3))
        draw.line([(0, i), (WALLPAPER_W, i)], fill=color)
    path = os.path.join(CACHE_DIR, f"fallback_{digest}.jpg")
    img.save(path, "JPEG", quality=90)
    return path


def reset():
    if os.path.exists(PROGRESS_FILE):
        os.remove(PROGRESS_FILE)
        print("[ok] 进度已重置。")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="IELTS 壁纸背单词工具")
    parser.add_argument("--word", default=None, help="强制指定单词")
    parser.add_argument("--next", action="store_true", help="下一个单词(默认)")
    parser.add_argument("--prev", action="store_true", help="上一个单词")
    parser.add_argument("--reset", action="store_true", help="重置学习进度")
    args = parser.parse_args()

    if args.reset:
        reset()
    else:
        direction = -1 if args.prev else 1
        run(word_override=args.word, direction=direction)