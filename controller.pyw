# -*- coding: utf-8 -*-
"""
IELTS 背单词 桌面控制悬浮条 —— 双击即启动(无控制台窗口)。
双击本文件 .pyw 即可在桌面打开控制窗口。
"""
import os
import sys

# 确保能导入同目录的 controller.py / wallpaper.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

import controller

if __name__ == "__main__":
    app = controller.Controller()
    app.mainloop()