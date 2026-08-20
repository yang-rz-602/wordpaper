# -*- coding: utf-8 -*-
"""
IELTS 背单词 桌面控制悬浮条
- 常驻桌面右下方，半透明深色面板（贴近壁纸风格）
- 大字显示当前单词 + 中文意思 + 例句
- 「上一个 / 下一个」按钮手动切换词汇并更换壁纸
- 右上角「×」关闭悬浮条；可拖动窗口移动位置

用法：
    python controller.py        # 启动控制悬浮条
"""
import os
import queue
import sys
import threading

import tkinter as tk
from tkinter import font as tkfont

# 确保能导入同目录的 wallpaper.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import wallpaper as wp


class Controller(tk.Tk):
    W = 390      # 悬浮条宽度
    H = 510      # 高度(容纳单词+多词性多释义+按钮+朗读)

    def __init__(self):
        super().__init__()
        self.title("IELTS 背单词")
        self.overrideredirect(True)       # 无边框
        self.attributes("-topmost", True)  # 置顶
        self.configure(bg="#101218")

        # 半透明(整体透明度)
        self.attributes("-alpha", 0.92)

        self._info = None
        self._building = False  # 防止按钮连点
        self._current_word = ""  # 当前显示的单词(供朗读)
        self._tts = None
        self._result_q = queue.Queue()  # 后台生成线程 -> 主线程 的结果队列

        # 字体
        self.f_word = tkfont.Font(family="Microsoft YaHei", size=26, weight="bold")
        self.f_zh = tkfont.Font(family="Microsoft YaHei", size=15, weight="bold")
        self.f_ph = tkfont.Font(family="Arial", size=12)
        self.f_def = tkfont.Font(family="Arial", size=11)
        self.f_ex = tkfont.Font(family="SimSun", size=11)
        self.f_btn = tkfont.Font(family="Microsoft YaHei", size=12, weight="bold")

        self._build_ui()
        self._place_corner()

        # 启动时加载当前单词并设为壁纸(后台线程，不卡界面)
        self.load_current()
        self.after(100, self._poll_results)  # 主线程轮询后台结果

    # ---------- UI ----------
    def _build_ui(self):
        self.canvas = tk.Canvas(self, width=self.W, height=self.H,
                                bg="#101218", highlightthickness=0)
        self.canvas.pack()

        # 标题栏(可拖动)
        self.title_btn = tk.Button(self, text="IELTS 背单词  ✕", command=self.close,
                                   bg="#1a2330", fg="#ffd700", bd=0, relief="flat",
                                   font=self.f_btn, activebackground="#2a3a50",
                                   activeforeground="#ffd700")
        self.title_btn.place(x=0, y=0, width=self.W, height=34)
        self.title_btn.bind("<Button-1>", self._start_move)
        self.title_btn.bind("<B1-Motion>", self._on_move)

        # 全大写单词标签
        self.lb_word = tk.Label(self, text="", bg="#101218", fg="#ffffff",
                                font=self.f_word)
        self.lb_word.place(x=0, y=58, width=self.W, height=44)

        # 全小写单词标签(略小)
        self.lb_word_lo = tk.Label(self, text="", bg="#101218", fg="#d0d8e8",
                                   font=("Microsoft YaHei", 13))
        self.lb_word_lo.place(x=0, y=100, width=self.W, height=24)

        # 音标(单独一行)
        self.lb_ph = tk.Label(self, text="", bg="#101218", fg="#a8c8ff",
                              font=self.f_ph)
        self.lb_ph.place(x=0, y=126, width=self.W, height=22)

        # 中文(黄字)
        self.lb_zh = tk.Label(self, text="", bg="#101218", fg="#ffd700",
                              font=self.f_zh)
        self.lb_zh.place(x=0, y=152, width=self.W, height=26)

        # ---- 多词性+多释义(只读滚动文本) ----
        self.txt_senses = tk.Text(self, bg="#101218", fg="#e8e8e8",
                                  font=self.f_def, wrap="word",
                                  highlightthickness=0, bd=0, relief="flat",
                                  padx=12, pady=6, spacing1=1, spacing3=3)
        self.txt_senses.place(x=0, y=182, width=self.W, height=206)
        self.txt_senses.tag_config("pos", foreground="#ffc878", font=self.f_def)
        self.txt_senses.tag_config("def", foreground="#e8e8e8")
        self.txt_senses.tag_config("ex", foreground="#8fd1b0")
        self.txt_senses.configure(state="disabled")
        # 竖向滚动条
        sb = tk.Scrollbar(self, command=self.txt_senses.yview, bd=0, width=8,
                          troughcolor="#101218", bg="#2a3544", activebackground="#3a4a5e")
        self.txt_senses.configure(yscrollcommand=sb.set)
        sb.place(x=self.W - 8, y=182, width=8, height=206)

        # 计数
        self.lb_count = tk.Label(self, text="", bg="#101218", fg="#8899aa",
                                 font=self.f_ph)
        self.lb_count.place(x=0, y=392, width=self.W, height=18)

        # 分隔线
        self.canvas.create_line(20, 412, self.W - 20, 412, fill="#2a3544")

        # 按钮区(上一个/下一个)
        btn_y = 418
        btn_h = 50
        gap = 20
        bw = (self.W - 20 * 2 - gap) // 2
        self.btn_prev = tk.Button(self, text="◀ 上一个", command=lambda: self.nav(-1),
                                  bg="#223042", fg="#ffffff", bd=0, relief="flat",
                                  font=self.f_btn, activebackground="#33475e",
                                  activeforeground="#ffffff")
        self.btn_prev.place(x=20, y=btn_y, width=bw, height=btn_h)

        self.btn_next = tk.Button(self, text="下一个 ▶", command=lambda: self.nav(1),
                                  bg="#2e4a3a", fg="#ffffff", bd=0, relief="flat",
                                  font=self.f_btn, activebackground="#3d6a4f",
                                  activeforeground="#ffffff")
        self.btn_next.place(x=20 + bw + gap, y=btn_y, width=bw, height=btn_h)

        # 朗读按钮(读音当前单词)
        self.btn_speak = tk.Button(self, text="🔊 朗读当前单词", command=self.speak,
                                   bg="#3a2e4a", fg="#ffffff", bd=0, relief="flat",
                                   font=self.f_btn, activebackground="#4a3a5e",
                                   activeforeground="#ffffff")
        self.btn_speak.place(x=20, y=btn_y + btn_h + 6, width=self.W - 40, height=36)

        # ---- 整窗可拖动：把拖动绑定到画布与所有文字/空白区域 ----
        # 按钮本身仍保留点击功能(不动它们的绑定)；标题栏已有拖动。
        for w in ([self.canvas] +
                  [self.lb_word, self.lb_word_lo, self.lb_ph,
                   self.lb_zh, self.txt_senses, self.lb_count]):
            try:
                w.bind("<Button-1>", self._start_move)
                w.bind("<B1-Motion>", self._on_move)
            except Exception:
                pass

    # ---------- 窗口位置(右下角) ----------
    def _place_corner(self):
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{self.W}x{self.H}+{sw - self.W - 20}+{sh - self.H - 60}")

    # ---------- 拖动 ----------
    def _start_move(self, e):
        self._sx, self._sy = e.x, e.y

    def _on_move(self, e):
        x = self.winfo_x() + e.x - self._sx
        y = self.winfo_y() + e.y - self._sy
        self.geometry(f"+{x}+{y}")

    def close(self):
        self.destroy()

    # ---------- 数据加载 ----------
    def load_current(self):
        """启动时加载当前单词并设为壁纸(后台生成)。"""
        words = wp.get_words()
        prog = wp.load_progress()
        pair, idx = wp.current_word(words, prog)
        word, zh = pair
        self._start_generate(word, zh, idx, len(words))

    def nav(self, direction):
        """点击上一个(-1)/下一个(+1)：切换单词并更换壁纸。"""
        if self._building:
            return
        words = wp.get_words()
        prog = wp.load_progress()
        pair, idx = wp.navigate(words, prog, direction)
        word, zh = pair
        self._start_generate(word, zh, idx, len(words))

    # ---------- 壁纸生成(后台线程，网络请求不再卡死界面) ----------
    def _start_generate(self, word, zh, idx, total):
        """先立即刷新单词主信息，再在后台线程查词并生成壁纸。"""
        self._building = True
        self._current_word = word
        self.btn_prev.config(state="disabled")
        self.btn_next.config(state="disabled")
        # 单词/中文/进度本地即知，先显示；音标释义等网络结果回来再补
        self.lb_word.config(text=word.upper())
        self.lb_word_lo.config(text=word.lower())
        self.lb_zh.config(text=zh)
        self.lb_ph.config(text="查词中…")
        self.txt_senses.config(state="normal")
        self.txt_senses.delete("1.0", "end")
        self.txt_senses.configure(state="disabled")
        self.lb_count.config(text=f"{idx + 1} / {total}  ⏳")

        def worker():
            info = None
            try:
                _, info = wp.generate_for_word(word, zh)
            except Exception as e:
                print(f"[error] 生成壁纸失败 {word}: {e}")
            self._result_q.put((idx, total, info))

        threading.Thread(target=worker, daemon=True).start()

    def _poll_results(self):
        """主线程定时轮询后台结果并刷新 UI(tkinter 只能在主线程改控件)。"""
        try:
            while True:
                idx, total, info = self._result_q.get_nowait()
                self._finish_generate(idx, total, info)
        except queue.Empty:
            pass
        self.after(100, self._poll_results)

    def _finish_generate(self, idx, total, info):
        """后台生成完成后刷新窗口(在主线程执行)。"""
        self._building = False
        self.btn_prev.config(state="normal")
        self.btn_next.config(state="normal")
        self.lb_count.config(text=f"{idx + 1} / {total}")
        if info is None:
            self.lb_ph.config(text="生成失败，可再点一次切换")
            return
        self.lb_ph.config(text=info.get("phonetic", "").strip())

        # 填充「多词性+多释义」
        self.txt_senses.config(state="normal")
        self.txt_senses.delete("1.0", "end")
        meanings = info.get("meanings") or []
        if not meanings:
            self.txt_senses.insert("end",
                                   "（暂无英英释义）\n可查看壁纸的中文意思。",
                                   "ex")
        else:
            for mean in meanings:
                pos = mean.get("pos", "")
                if pos:
                    self.txt_senses.insert("end", f"[{pos}]\n ", "pos")
                # 每个词性只显示第一句释义
                for d in (mean.get("defs") or [])[:1]:
                    self.txt_senses.insert("end", f"  • {d}\n", "def")
                ex = mean.get("example", "")
                if ex:
                    self.txt_senses.insert("end", f"  例: {ex}\n ", "ex")
                self.txt_senses.insert("end", "\n")
        self.txt_senses.configure(state="disabled")
        self.txt_senses.see("1.0")  # 回到顶部

    # ---------- 朗读(Windows 离线语音) ----------
    def _get_tts(self):
        if self._tts is None:
            import pyttsx3
            engine = pyttsx3.init()
            # 优先选英文语音, 否则用默认
            try:
                voices = engine.getProperty("voices")
                en_voice = None
                for v in voices:
                    langs = v.languages if isinstance(v.languages, (list, tuple)) else [v.languages]
                    ids = v.id.lower()
                    if ids.find("en-us") >= 0 or ids.find("zira") >= 0:
                        en_voice = v.id
                        break
                    if all(str(l).lower().startswith("en")
                           for l in langs if l):
                        en_voice = v.id
                        break
                if en_voice:
                    engine.setProperty("voice", en_voice)
                engine.setProperty("rate", 135)
            except Exception:
                pass
            self._tts = engine
        return self._tts

    def speak(self):
        """朗读当前英文单词(在后台线程执行, 避免卡界面)。"""
        word = (self._current_word or "").strip()
        if not word:
            return
        threading.Thread(target=self._do_speak, args=(word,), daemon=True).start()

    def _do_speak(self, word):
        try:
            engine = self._get_tts()
            engine.say(word)
            engine.runAndWait()
        except Exception as e:
            print(f"[warn] 朗读失败: {e}")


def main():
    app = Controller()
    app.mainloop()


if __name__ == "__main__":
    main()