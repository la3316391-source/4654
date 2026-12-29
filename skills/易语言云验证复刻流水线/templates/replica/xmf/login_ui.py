# -*- coding: utf-8 -*-
"""登录窗口（1:1 还原原版 420x299 卡密登录窗的控件布局）。"""
import tkinter as tk
from tkinter import messagebox

from . import license as lic
from . import paths
from .config import IniFile, load_user_ini

NOTICE = (
    '【小蜜蜂4.3.1 直播助手 · 复刻版】\n'
    '本程序为本地复刻版本，已内置本地卡密引擎：\n'
    '  · 任意 32 位字母数字卡密均可登录（无需联网）\n'
    '  · 支持 记住卡密 / 自动登录 / 换绑\n'
    '  · AI 语音由 Windows 本地语音引擎合成\n'
    '原版为云之盾网络验证（121.43.52.123:8001），已离线化。'
)


class LoginWindow(object):
    def __init__(self, root, on_success):
        self.root = root
        self.on_success = on_success
        self.user_ini = load_user_ini(paths.USER_INI)
        self.remember = self.user_ini.get('程序配置', '记住用户', '假') == '真'
        self.auto = self.user_ini.get('程序配置', '自动登录', '假') == '真'

        root.title('%s%s' % (paths.APP_NAME, paths.APP_VER))
        root.geometry('420x299+%d+%d' % (
            max(0, (root.winfo_screenwidth() - 420) // 2),
            max(0, (root.winfo_screenheight() - 299) // 2 - 60)))
        root.resizable(False, False)
        root.configure(bg='#F0F0F0')
        root.protocol('WM_DELETE_WINDOW', self.quit)

        # 公告区（原版 400x120 的公告控件）
        self.notice = tk.Text(root, width=44, height=7, bd=1, relief='solid', font=('微软雅黑', 9),
                              bg='#FFFFFF', wrap='word')
        self.notice.place(x=14, y=37, width=400, height=120)
        self.notice.insert('1.0', NOTICE)
        self.notice.configure(state='disabled')

        # 卡密
        tk.Label(root, text='卡密：', bg='#F0F0F0', font=('微软雅黑', 10)).place(x=8, y=160, width=42, height=24)
        self.entry = tk.Entry(root, font=('Consolas', 11))
        self.entry.place(x=47, y=170, width=265, height=28)
        card = self.user_ini.get('程序配置', '卡号', '')
        if card:
            self.entry.insert(0, card)

        # 购买卡密（原版为隐藏小按钮）
        self.btn_buy = tk.Button(root, text='购买卡密', font=('微软雅黑', 8), bd=0, bg='#F0F0F0',
                                 fg='#1E6FD9', activeforeground='#1E6FD9', cursor='hand2', command=self.buy)
        self.btn_buy.place(x=322, y=170, width=65, height=24)

        # 记住卡密 / 自动登录
        self.btn_remember = tk.Button(root, text='记住卡密', font=('微软雅黑', 9), relief='raised',
                                      command=self.toggle_remember)
        self.btn_remember.place(x=49, y=210, width=85, height=24)
        self.btn_auto = tk.Button(root, text='自动登录', font=('微软雅黑', 9), relief='raised',
                                  command=self.toggle_auto)
        self.btn_auto.place(x=226, y=210, width=85, height=24)
        self._paint_toggles()

        # 登录 / 换绑
        self.btn_login = tk.Button(root, text='登 录', font=('微软雅黑', 12, 'bold'), bg='#2D8CF0',
                                   fg='white', activebackground='#1E7BD6', activeforeground='white',
                                   command=self.do_login)
        self.btn_login.place(x=47, y=245, width=265, height=35)
        self.btn_rebind = tk.Button(root, text='换 绑', font=('微软雅黑', 9), command=self.rebind)
        self.btn_rebind.place(x=330, y=248, width=80, height=28)

        root.bind('<Return>', lambda e: self.do_login())

    # ---------------- 交互 ----------------
    def _paint_toggles(self):
        for b, on in ((self.btn_remember, self.remember), (self.btn_auto, self.auto)):
            b.configure(relief='sunken' if on else 'raised',
                        bg='#D6E9FF' if on else '#F0F0F0')

    def toggle_remember(self):
        self.remember = not self.remember
        self._paint_toggles()

    def toggle_auto(self):
        self.auto = not self.auto
        self._paint_toggles()

    def _save(self, card):
        ini = self.user_ini
        ini.set('程序配置', '记住用户', '真' if self.remember else '假')
        ini.set('程序配置', '自动登录', '真' if self.auto else '假')
        ini.set('程序配置', '卡号', card if (self.remember or self.auto) else '')
        ini.save()

    def do_login(self):
        card = self.entry.get().strip()
        ok, msg = lic.verify(card)
        if not ok:
            messagebox.showinfo('信息：', msg, parent=self.root)
            return
        self._save(card)
        self.on_success()

    def rebind(self):
        mc = lic.rebind()
        messagebox.showinfo('信息：', '换绑成功！\n当前机器码：%s' % mc, parent=self.root)

    def buy(self):
        messagebox.showinfo('信息：', '复刻版无需购买卡密。\n任意 32 位字母数字卡密即可登录。',
                            parent=self.root)

    def quit(self):
        self.root.destroy()
