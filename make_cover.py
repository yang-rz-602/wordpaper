# -*- coding: utf-8 -*-
"""
生成仓库封面图 assets/cover.png (1280x640, GitHub 社交预览尺寸)。
风格与壁纸渲染保持一致：深色渐变底 + 大字单词(全大写+全小写) + 金色中文释义。
改 COVER_WORD / COVER_ZH 可换封面单词，重复运行即可重新生成。
"""
import os

from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "assets")
OUT = os.path.join(OUT_DIR, "cover.png")

W, H = 1280, 640
FONT_CJK = "C:/Windows/Fonts/msyhbd.ttc"   # 微软雅黑粗体
FONT_EN = "C:/Windows/Fonts/ARIALBD.TTF"   # Arial 粗体
FONT_EN_R = "C:/Windows/Fonts/arial.ttf"   # Arial 常规(音标/水印)

# ---- 封面内容(想换单词改这里) ----
COVER_WORD = "abandon"
COVER_PHONETIC = "/əˈbændən/"
COVER_POS = "verb"
COVER_ZH = "放弃；抛弃"

STROKE = (8, 10, 22)  # 文字描边色(深藏青)


def lerp3(c1, c2, c3, t):
    """三段颜色插值: t∈[0,1] 经过 c1->c2->c3。"""
    if t < 0.5:
        return tuple(int(c1[i] + (c2[i] - c1[i]) * (t * 2)) for i in range(3))
    return tuple(int(c2[i] + (c3[i] - c2[i]) * ((t - 0.5) * 2)) for i in range(3))


def build_bg():
    """对角线渐变底图(小图放大，平滑且快)。"""
    sw, sh = 64, 32
    small = Image.new("RGB", (sw, sh))
    sd = ImageDraw.Draw(small)
    c1, c2, c3 = (34, 30, 74), (18, 54, 108), (10, 96, 132)  # 深靛->深海蓝->青蓝
    for y in range(sh):
        for x in range(sw):
            t = (x / sw) * 0.35 + (y / sh) * 0.65
            sd.point((x, y), fill=lerp3(c1, c2, c3, t))
    return small.resize((W, H), Image.BICUBIC).convert("RGBA")


def add_phonetic_watermark(img):
    """背景洒一些超低透明度的音标符号，呼应"背单词"主题。"""
    ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    glyphs = [("ʃ", 230, 70, 40), ("ə", 200, 1080, 60), ("θ", 220, 60, 400),
              ("ŋ", 180, 1110, 420), ("æ", 150, 590, 10), ("ʌ", 170, 350, 530)]
    for ch, size, x, y in glyphs:
        f = ImageFont.truetype(FONT_EN_R, size)
        od.text((x, y), ch, font=f, fill=(255, 255, 255, 16))
    return Image.alpha_composite(img, ov)


def center_text(d, y, text, font, fill, stroke_width=0, stroke_fill=None):
    """水平居中画一行，返回这行文字的底部 y。"""
    w = d.textlength(text, font=font)
    asc, desc = font.getmetrics()
    d.text(((W - w) / 2, y), text, font=font, fill=fill,
           stroke_width=stroke_width, stroke_fill=stroke_fill)
    return y + asc + desc


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    img = add_phonetic_watermark(build_bg())
    d = ImageDraw.Draw(img)

    f_label = ImageFont.truetype(FONT_CJK, 28)
    f_word = ImageFont.truetype(FONT_EN, 170)
    f_lower = ImageFont.truetype(FONT_EN, 82)
    f_ph = ImageFont.truetype(FONT_EN_R, 38)
    f_zh = ImageFont.truetype(FONT_CJK, 58)
    f_tag = ImageFont.truetype(FONT_CJK, 30)
    f_small = ImageFont.truetype(FONT_CJK, 22)

    word = COVER_WORD
    y = 46
    y = center_text(d, y, "IELTS VOCABULARY · 每日一词", f_label, (255, 215, 0))
    y += 14
    y = center_text(d, y, word.upper(), f_word, (255, 255, 255),
                    stroke_width=4, stroke_fill=STROKE)
    y += 2
    y = center_text(d, y, word.lower(), f_lower, (208, 220, 240),
                    stroke_width=2, stroke_fill=STROKE)
    y += 8
    ph_line = f"{COVER_PHONETIC}   [{COVER_POS}]"
    y = center_text(d, y, ph_line, f_ph, (168, 200, 255))
    y += 10
    y = center_text(d, y, COVER_ZH, f_zh, (255, 215, 0),
                    stroke_width=2, stroke_fill=STROKE)
    y += 24
    # 细分隔线
    d.line([(W - 620) / 2, y, (W + 620) / 2, y], fill=(255, 255, 255, 70), width=1)
    y += 20
    y = center_text(d, y, "把 Windows 桌面变成背单词神器 · Turn your desktop into a vocab trainer",
                    f_tag, (198, 208, 226))
    y += 14
    center_text(d, y, "每小时自动换壁纸 · 在线查词 · 离线朗读 · 桌面悬浮控制器",
                f_small, (142, 156, 182))

    img.convert("RGB").save(OUT, "PNG")
    print(f"[ok] 封面已生成: {OUT}")


if __name__ == "__main__":
    main()
