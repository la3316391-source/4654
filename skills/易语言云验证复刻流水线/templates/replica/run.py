# -*- coding: utf-8 -*-
"""小蜜蜂4.3.1 直播助手 · 复刻版 启动入口。

流程：登录窗（本地卡密引擎）→ 主界面（8 个功能块）。
用法：  python run.py
"""
import os
import sys
import tkinter as tk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from xmf import paths                      # noqa: E402
from xmf.login_ui import LoginWindow       # noqa: E402
from xmf.main_ui import MainWindow         # noqa: E402


def main():
    root = tk.Tk()
    root.option_add('*Font', '微软雅黑 9')

    def on_success():
        root.unbind('<Return>')
        for w in root.winfo_children():
            w.destroy()
        root.resizable(True, True)
        root.geometry('1080x760')
        MainWindow(root)

    lw = LoginWindow(root, on_success)

    # 自动登录：用户配置.ini 里 自动登录=真 且 有卡号 → 直接尝试
    card = lw.entry.get().strip()
    if lw.auto and card:
        root.after(400, lw.do_login)

    root.mainloop()


if __name__ == '__main__':
    main()
