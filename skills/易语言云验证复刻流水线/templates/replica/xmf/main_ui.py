# -*- coding: utf-8 -*-
"""主界面：小蜜蜂4.3.1 直播助手（复刻版）。

还原原版的 8 个功能块（取自原程序内存字符串）：
  AI语音场控 / AI语音客服 / 智能文字客服 / 自动文字场控 / AI实时播报 /
  文字转语音 / 直播账号(抖音·淘宝·小红书·快手·视频号·拼多多) / 系统设置
"""
import json
import os
import queue
import random
import time
import tkinter as tk
import webbrowser
from tkinter import filedialog, messagebox, ttk

from . import engine as eng
from . import paths
from . import tts
from .config import ProgramConfig

ACCOUNTS = os.path.join(paths.CONF_DIR, 'accounts.json')

SAMPLE_COMMENTS = [
    ('小美姐', '多少钱'), ('阿强', '什么时候发货'), ('丽丽', '已拍'), ('大斌', '什么快递 物流'),
    ('花儿', '链接在哪'), ('大熊', '已拍 拍了 下单 买了'), ('静静', '主播好漂亮'), ('老王', '有优惠吗'),
]


class MainWindow(object):
    def __init__(self, root):
        self.root = root
        self.cfg = ProgramConfig(paths.CONFIG_INI)
        self.engine = None
        self.logq = queue.Queue()
        self.accounts = self._load_accounts()

        root.title('%s%s - 直播助手（复刻版）' % (paths.APP_NAME, paths.APP_VER))
        root.geometry('1080x760')
        root.minsize(1000, 700)

        self._build_top()
        self.nb = ttk.Notebook(root)
        self.nb.pack(fill='both', expand=True, padx=8, pady=(0, 4))
        self._build_accounts()
        self._build_voice_field()
        self._build_voice_cs()
        self._build_text_cs()
        self._build_text_field()
        self._build_broadcast()
        self._build_tts()
        self._build_settings()
        self._build_log()
        root.protocol('WM_DELETE_WINDOW', self.quit)

        self.engine = eng.LiveEngine(self.cfg, self.log)
        self._poll_log()
        self.log('登录成功 · 本地卡密引擎已激活（复刻版 4.3.1）')
        self.log('机器码：%s' % eng_machine_code())

    # ================= 顶部信息栏 =================
    def _build_top(self):
        top = tk.Frame(self.root, bg='#2D8CF0', height=42)
        top.pack(fill='x')
        tk.Label(top, text='  🐝 小蜜蜂4.3.1 直播助手 · 复刻版', bg='#2D8CF0', fg='white',
                 font=('微软雅黑', 13, 'bold')).pack(side='left', pady=6)
        tk.Label(top, text='本地卡密引擎 · 本地语音引擎 · 离线可用 ', bg='#2D8CF0', fg='#D6E9FF',
                 font=('微软雅黑', 9)).pack(side='right', padx=10)

    # ================= 1. 直播账号 =================
    def _build_accounts(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' 直播账号 ')
        bar = ttk.Frame(f)
        bar.pack(fill='x', padx=10, pady=8)
        ttk.Label(bar, text='平台：').pack(side='left')
        self.platform = ttk.Combobox(bar, values=[p[0] for p in paths.PLATFORMS], state='readonly', width=10)
        self.platform.current(0)
        self.platform.pack(side='left')
        ttk.Label(bar, text='  账号备注：').pack(side='left')
        self.acc_name = ttk.Entry(bar, width=22)
        self.acc_name.pack(side='left')
        ttk.Button(bar, text='新增账号', command=self.add_account).pack(side='left', padx=6)
        ttk.Button(bar, text='打开账号网页', command=self.open_account).pack(side='left', padx=2)
        ttk.Button(bar, text='删除账号', command=self.del_account).pack(side='left', padx=2)
        ttk.Button(bar, text='显示账号', command=lambda: self.log('账号列表已刷新')).pack(side='left', padx=2)

        self.acc_list = tk.Listbox(f, font=('微软雅黑', 10))
        self.acc_list.pack(fill='both', expand=True, padx=10, pady=(0, 8))
        self._refresh_accounts()
        ttk.Label(f, text='说明：原版用内置 Chrome 打开各平台主播工作台并抓取弹幕/商品；复刻版用系统浏览器打开同一批官方地址，'
                          '并提供本地演示弹幕，不伪造平台登录。').pack(anchor='w', padx=12, pady=(0, 8))

    def _load_accounts(self):
        if os.path.exists(ACCOUNTS):
            try:
                return json.load(open(ACCOUNTS, 'r', encoding='utf-8'))
            except Exception:
                return []
        return []

    def _save_accounts(self):
        json.dump(self.accounts, open(ACCOUNTS, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    def _refresh_accounts(self):
        self.acc_list.delete(0, 'end')
        for i, a in enumerate(self.accounts):
            self.acc_list.insert('end', '%d. [%s] %s' % (i + 1, a['platform'], a['name']))

    def add_account(self):
        name = self.acc_name.get().strip()
        if not name:
            messagebox.showinfo('信息：', '请新增直播账号', parent=self.root)
            return
        self.accounts.append({'platform': self.platform.get(), 'name': name})
        self.acc_name.delete(0, 'end')
        self._save_accounts()
        self._refresh_accounts()
        self.log('新增账号：[%s] %s' % (self.platform.get(), name))

    def del_account(self):
        sel = self.acc_list.curselection()
        if not sel:
            return
        if not messagebox.askyesno('信息：', '是否删除账号', parent=self.root):
            return
        a = self.accounts.pop(sel[0])
        self._save_accounts()
        self._refresh_accounts()
        self.log('删除账号：[%s] %s' % (a['platform'], a['name']))

    def open_account(self):
        sel = self.acc_list.curselection()
        if not sel:
            messagebox.showinfo('信息：', '请先选择账号 或 新增账号 后操作', parent=self.root)
            return
        a = self.accounts[sel[0]]
        url = dict(paths.PLATFORMS).get(a['platform'])
        if not url:
            return
        webbrowser.open(url)
        self.log('打开账号网页：[%s] %s → %s' % (a['platform'], a['name'], url))

    # ================= 2. AI语音场控 =================
    def _build_voice_field(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' AI语音场控 ')
        left = ttk.LabelFrame(f, text='话术（一行一条，原版 aiyyck_1.txt）')
        left.pack(side='left', fill='both', expand=True, padx=8, pady=8)
        self.vf_list = tk.Listbox(left, font=('微软雅黑', 10))
        self.vf_list.pack(fill='both', expand=True, padx=6, pady=6)
        bt = ttk.Frame(left)
        bt.pack(fill='x', padx=6, pady=(0, 6))
        self.vf_entry = ttk.Entry(bt, width=28)
        self.vf_entry.pack(side='left')
        ttk.Button(bt, text='添加话术', command=self.vf_add).pack(side='left', padx=4)
        ttk.Button(bt, text='删除选中', command=self.vf_del).pack(side='left', padx=2)
        ttk.Button(bt, text='保存话术', command=self.vf_save).pack(side='left', padx=2)
        ttk.Button(bt, text='载入话术', command=self.vf_load).pack(side='left', padx=2)

        right = ttk.LabelFrame(f, text='AI语音播放设置')
        right.pack(side='left', fill='y', padx=8, pady=8)
        ttk.Label(right, text='说话间隔（秒）').grid(row=0, column=0, sticky='w', padx=8, pady=6)
        self.vf_interval = ttk.Spinbox(right, from_=1, to=600, width=8)
        self.vf_interval.set(self.cfg.get('rep_vf_interval', '8'))
        self.vf_interval.grid(row=0, column=1, padx=8)
        self.vf_loop = tk.BooleanVar(value=True)
        ttk.Checkbutton(right, text='循环播报', variable=self.vf_loop).grid(row=1, column=0, columnspan=2, sticky='w', padx=8)
        ttk.Label(right, text='语速 -10~10').grid(row=2, column=0, sticky='w', padx=8, pady=6)
        self.vf_rate = ttk.Scale(right, from_=-10, to=10, length=140)
        self.vf_rate.set(self.cfg.rate())
        self.vf_rate.grid(row=2, column=1)
        ttk.Label(right, text='音量 0~100').grid(row=3, column=0, sticky='w', padx=8, pady=6)
        self.vf_vol = ttk.Scale(right, from_=0, to=100, length=140)
        self.vf_vol.set(self.cfg.volume())
        self.vf_vol.grid(row=3, column=1)
        ttk.Button(right, text='开启AI语音场控', command=self.start_vf).grid(row=4, column=0, columnspan=2,
                                                                       sticky='ew', padx=8, pady=8)
        ttk.Button(right, text='停止语音场控', command=lambda: self.engine.stop('AI语音场控')).grid(
            row=5, column=0, columnspan=2, sticky='ew', padx=8, pady=4)
        self.vf_load()

    def vf_add(self):
        t = self.vf_entry.get().strip()
        if not t:
            return
        self.vf_list.insert('end', t)
        self.vf_entry.delete(0, 'end')

    def vf_del(self):
        for i in reversed(self.vf_list.curselection()):
            self.vf_list.delete(i)

    def vf_lines(self):
        return list(self.vf_list.get(0, 'end'))

    def vf_save(self):
        eng.write_lines(paths.F_YYCK, self.vf_lines())
        self.log('保存话术 → %s（%d 条）' % (paths.F_YYCK, len(self.vf_lines())))

    def vf_load(self):
        self.vf_list.delete(0, 'end')
        for l in eng.read_lines(paths.F_YYCK):
            self.vf_list.insert('end', l)

    def start_vf(self):
        self._apply_voice_settings()
        self.vf_save()
        self.engine.start_voice_field(self.vf_lines(), interval=self._num(self.vf_interval.get(), 8),
                                      loop=self.vf_loop.get())

    # ================= 3/4. 客服（语音/文字） =================
    def _kv_tab(self, title, path, mode, start_text, stop_text, dedupe=True, voice=True):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=title)
        cols = ('kw', 'reply')
        tv = ttk.Treeview(f, columns=cols, show='headings', height=11)
        tv.heading('kw', text='关键词（空格分隔多个）')
        tv.heading('reply', text='回复内容')
        tv.column('kw', width=260)
        tv.column('reply', width=640)
        tv.pack(fill='both', expand=True, padx=8, pady=(8, 4))
        for k, v in eng.read_kv(path):
            tv.insert('', 'end', values=(k, v))

        edit = ttk.Frame(f)
        edit.pack(fill='x', padx=8)
        ttk.Label(edit, text='关键词：').pack(side='left')
        e_kw = ttk.Entry(edit, width=26); e_kw.pack(side='left')
        ttk.Label(edit, text=' 回复：').pack(side='left')
        e_rp = ttk.Entry(edit, width=48); e_rp.pack(side='left')

        def add():
            k, v = e_kw.get().strip(), e_rp.get().strip()
            if not k or not v:
                return
            tv.insert('', 'end', values=(k, v))
            e_kw.delete(0, 'end'); e_rp.delete(0, 'end')

        def delete():
            for i in tv.selection():
                tv.delete(i)

        def save():
            rows = [(tv.item(i, 'values')[0], tv.item(i, 'values')[1]) for i in tv.get_children()]
            eng.write_kv(path, rows)
            self.log('%s 话术已备份 导出至 %s（%d 条）' % (title.strip(), path, len(rows)))

        def load():
            tv.delete(*tv.get_children())
            for k, v in eng.read_kv(path):
                tv.insert('', 'end', values=(k, v))
            self.log('载入%s 话术 %d 条' % (title.strip(), len(tv.get_children())))

        ttk.Button(edit, text='添加', command=add).pack(side='left', padx=4)
        ttk.Button(edit, text='删除选中', command=delete).pack(side='left', padx=2)
        ttk.Button(edit, text='保存', command=save).pack(side='left', padx=2)
        ttk.Button(edit, text='载入', command=load).pack(side='left', padx=2)

        ctrl = ttk.LabelFrame(f, text='%s 控制台（模拟直播间弹幕）' % title.strip())
        ctrl.pack(fill='x', padx=8, pady=8)
        row1 = ttk.Frame(ctrl); row1.pack(fill='x', padx=6, pady=4)
        ttk.Label(row1, text='观众昵称：').pack(side='left')
        e_user = ttk.Entry(row1, width=12); e_user.insert(0, '测试观众'); e_user.pack(side='left')
        ttk.Label(row1, text=' 弹幕：').pack(side='left')
        e_msg = ttk.Entry(row1, width=40); e_msg.pack(side='left')
        state = {'on': False}
        dedupe_var = tk.BooleanVar(value=dedupe)

        if voice:
            ttk.Checkbutton(row1, text='屏蔽重复提问', variable=dedupe_var).pack(side='left', padx=6)

        def on_start():
            state['on'] = True
            self._apply_voice_settings()
            self.log('开启%s' % start_text)

        def on_stop():
            state['on'] = False
            if voice:
                self.engine.speaker.stop()
            self.log('停止%s' % stop_text)

        def send(text=None, user=None):
            if not state['on']:
                messagebox.showinfo('信息：', '请先开启%s' % start_text, parent=self.root)
                return
            u = user or e_user.get().strip() or '观众'
            t = (text if text is not None else e_msg.get()).strip()
            if not t:
                return
            e_msg.delete(0, 'end')
            rows = [(tv.item(i, 'values')[0], tv.item(i, 'values')[1]) for i in tv.get_children()]
            self.engine.handle_comment(u, t, rows, mode=mode, dedupe=dedupe_var.get())

        ttk.Button(row1, text='发送弹幕', command=send).pack(side='left', padx=6)

        row2 = ttk.Frame(ctrl); row2.pack(fill='x', padx=6, pady=4)
        ttk.Button(row2, text=start_text, command=on_start).pack(side='left')
        ttk.Button(row2, text=stop_text, command=on_stop).pack(side='left', padx=6)
        if voice:
            ttk.Button(row2, text='随机弹幕', command=lambda: self._random_comment(send)).pack(side='left', padx=6)
        ttk.Label(row2, text='（复刻说明：原版从平台后台/浏览器抓真实弹幕，复刻版用本地弹幕注入演示同一套回复逻辑）',
                  foreground='#666').pack(side='left', padx=8)
        return f

    def _random_comment(self, send):
        u, t = random.choice(SAMPLE_COMMENTS)
        send(t, u)

    def _build_voice_cs(self):
        self._kv_tab(' AI语音客服 ', paths.F_YYKF, 'voice', '开启AI语音客服', '停止语音客服', True, True)

    def _build_text_cs(self):
        self._kv_tab(' 智能文字客服 ', paths.F_ZNCS, 'text', '开启智能客服', '停止智能客服', True, False)

    # ================= 5. 自动文字场控 =================
    def _build_text_field(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' 自动文字场控 ')
        box = ttk.LabelFrame(f, text='文字话术（一行一条，原版 wzck_1.txt：内容要一行一个，文字不要超过30个）')
        box.pack(fill='both', expand=True, padx=8, pady=8)
        self.tf_list = tk.Listbox(box, font=('微软雅黑', 10))
        self.tf_list.pack(fill='both', expand=True, padx=6, pady=6)
        for l in eng.read_lines(paths.F_WZCK):
            self.tf_list.insert('end', l)
        bt = ttk.Frame(box); bt.pack(fill='x', padx=6, pady=6)
        self.tf_entry = ttk.Entry(bt, width=36); self.tf_entry.pack(side='left')
        ttk.Button(bt, text='添加', command=self.tf_add).pack(side='left', padx=4)
        ttk.Button(bt, text='删除选中', command=self.tf_del).pack(side='left', padx=2)
        ttk.Button(bt, text='保存', command=self.tf_save).pack(side='left', padx=2)
        ttk.Label(bt, text=' 发送间隔(秒)：').pack(side='left')
        self.tf_interval = ttk.Spinbox(bt, from_=1, to=3600, width=8)
        self.tf_interval.set('30')
        self.tf_interval.pack(side='left')
        ttk.Button(bt, text='开启自动文字场控', command=self.start_tf).pack(side='left', padx=8)
        ttk.Button(bt, text='停止自动场控', command=lambda: self.engine.stop('自动文字场控')).pack(side='left')

    def tf_add(self):
        t = self.tf_entry.get().strip()
        if t:
            self.tf_list.insert('end', t); self.tf_entry.delete(0, 'end')

    def tf_del(self):
        for i in reversed(self.tf_list.curselection()):
            self.tf_list.delete(i)

    def tf_save(self):
        eng.write_lines(paths.F_WZCK, list(self.tf_list.get(0, 'end')))
        self.log('自动文字场控 话术已备份（%d 条）' % self.tf_list.size())

    def start_tf(self):
        self.tf_save()
        self.engine.start_text_field(list(self.tf_list.get(0, 'end')), self._num(self.tf_interval.get(), 30))

    # ================= 6. AI实时播报 =================
    def _build_broadcast(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' AI实时播报 ')
        box = ttk.LabelFrame(f, text='播报模板（原版 aissbb.txt，用 %s 代表人数）')
        box.pack(fill='both', expand=True, padx=8, pady=8)
        self.bb_list = tk.Listbox(box, font=('微软雅黑', 10))
        self.bb_list.pack(fill='both', expand=True, padx=6, pady=6)
        for l in eng.read_lines(paths.F_SSBB):
            self.bb_list.insert('end', l)
        bt = ttk.Frame(box); bt.pack(fill='x', padx=6, pady=6)
        self.bb_entry = ttk.Entry(bt, width=44); self.bb_entry.pack(side='left')
        ttk.Button(bt, text='添加模板', command=self.bb_add).pack(side='left', padx=4)
        ttk.Button(bt, text='删除选中', command=self.bb_del).pack(side='left', padx=2)
        ttk.Button(bt, text='保存', command=self.bb_save).pack(side='left', padx=2)
        ctl = ttk.Frame(f); ctl.pack(fill='x', padx=8, pady=(0, 8))
        ttk.Label(ctl, text='当前人数：').pack(side='left')
        self.bb_people = ttk.Spinbox(ctl, from_=0, to=1000000, width=10); self.bb_people.set('200')
        self.bb_people.pack(side='left')
        ttk.Label(ctl, text=' 播报间隔(秒)：').pack(side='left')
        self.bb_interval = ttk.Spinbox(ctl, from_=10, to=3600, width=8); self.bb_interval.set('60')
        self.bb_interval.pack(side='left')
        self.bb_time = tk.BooleanVar(value=True)
        ttk.Checkbutton(ctl, text='播报时间', variable=self.bb_time).pack(side='left', padx=6)
        ttk.Button(ctl, text='开启AI实时播报', command=self.start_bb).pack(side='left', padx=6)
        ttk.Button(ctl, text='停止实时播报', command=lambda: self.engine.stop('AI实时播报')).pack(side='left')

    def bb_add(self):
        t = self.bb_entry.get().strip()
        if t:
            self.bb_list.insert('end', t); self.bb_entry.delete(0, 'end')

    def bb_del(self):
        for i in reversed(self.bb_list.curselection()):
            self.bb_list.delete(i)

    def bb_save(self):
        eng.write_lines(paths.F_SSBB, list(self.bb_list.get(0, 'end')))

    def start_bb(self):
        self._apply_voice_settings()
        self.bb_save()
        self.engine.start_broadcast(list(self.bb_list.get(0, 'end')), self._num(self.bb_interval.get(), 60),
                                    self._num(self.bb_people.get(), 200), self.bb_time.get())

    # ================= 7. 文字转语音 =================
    def _build_tts(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' 文字转语音 ')
        ttk.Label(f, text='输入文字（支持多行，一行一段）：').pack(anchor='w', padx=10, pady=(10, 2))
        self.tts_text = tk.Text(f, height=10, font=('微软雅黑', 11))
        self.tts_text.pack(fill='both', expand=True, padx=10)
        row = ttk.Frame(f); row.pack(fill='x', padx=10, pady=8)
        ttk.Label(row, text='音色：').pack(side='left')
        voices = tts.available_voices() or ['Microsoft Huihui Desktop']
        self.tts_voice = ttk.Combobox(row, values=voices, width=26, state='readonly')
        v = self.cfg.voice()
        self.tts_voice.set(v if v in voices else voices[0])
        self.tts_voice.pack(side='left')
        ttk.Label(row, text=' 语速：').pack(side='left')
        self.tts_rate = ttk.Spinbox(row, from_=-10, to=10, width=5); self.tts_rate.set(self.cfg.rate())
        self.tts_rate.pack(side='left')
        ttk.Label(row, text=' 音量：').pack(side='left')
        self.tts_vol = ttk.Spinbox(row, from_=0, to=100, width=5); self.tts_vol.set(self.cfg.volume())
        self.tts_vol.pack(side='left')
        ttk.Button(row, text='生成语音', command=self.do_tts).pack(side='left', padx=8)
        ttk.Button(row, text='播放上次语音', command=self.play_last).pack(side='left', padx=2)
        self.last_wav = None
        ttk.Label(f, text='生成结果保存到 temp\\音频\\，可直接试听。').pack(anchor='w', padx=12, pady=(0, 8))

    def do_tts(self):
        text = self.tts_text.get('1.0', 'end').strip()
        if not text:
            return
        out = os.path.join(paths.AUDIO_DIR, 'tts_%s.wav' % time.strftime('%Y%m%d_%H%M%S'))
        try:
            wav = tts.synthesize(text, out, voice=self.tts_voice.get(),
                                 rate=int(float(self.tts_rate.get() or 0)),
                                 volume=int(float(self.tts_vol.get() or 100)))
            self.last_wav = wav
            self.log('文字转语音成功：%s（%.1f KB）' % (wav, os.path.getsize(wav) / 1024.0))
        except Exception as e:
            self.log('生成语音错误：%s' % e)

    def play_last(self):
        if self.last_wav and os.path.exists(self.last_wav):
            self.root.after(0, lambda: tts.play(self.last_wav))
        else:
            self.log('请先生成语音')

    # ================= 8. 系统设置 =================
    def _build_settings(self):
        f = ttk.Frame(self.nb)
        self.nb.add(f, text=' 系统设置 ')
        box = ttk.LabelFrame(f, text='语音引擎（原版：阿里云智能语音 / 复刻版默认走本地 SAPI）')
        box.pack(fill='x', padx=10, pady=10)
        self.set_engine = ttk.Combobox(box, values=['local', 'aliyun'], state='readonly', width=12)
        self.set_engine.set(self.cfg.tts_engine())
        rowf = ttk.Frame(box); rowf.pack(fill='x', padx=8, pady=8)
        ttk.Label(rowf, text='引擎：').pack(side='left')
        self.set_engine.pack(side='left', in_=rowf)
        ttk.Label(rowf, text='  阿里云语音 AppKey / Token（留空则用本地语音）').pack(side='left', padx=10)
        self.set_aliyun = ttk.Entry(rowf, width=34)
        self.set_aliyun.insert(0, self.cfg.aliyun_key())
        self.set_aliyun.pack(side='left')

        box2 = ttk.LabelFrame(f, text='通义千问（AI 回复）')
        box2.pack(fill='x', padx=10, pady=6)
        r2 = ttk.Frame(box2); r2.pack(fill='x', padx=8, pady=8)
        ttk.Label(r2, text='DashScope API Key：').pack(side='left')
        self.set_dash = ttk.Entry(r2, width=60)
        self.set_dash.insert(0, self.cfg.dashscope_key())
        self.set_dash.pack(side='left')
        ttk.Label(box2, text='原版接口：https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation（qwen-turbo）。'
                             '复刻版未内置会员 Key：关键词话术为本地匹配引擎，填入自己的 Key 后同样可用。',
                  foreground='#666').pack(anchor='w', padx=10, pady=(0, 8))

        box3 = ttk.LabelFrame(f, text='浏览器（原版用内置 Chrome 打开各平台工作台）')
        box3.pack(fill='x', padx=10, pady=6)
        r3 = ttk.Frame(box3); r3.pack(fill='x', padx=8, pady=8)
        ttk.Label(r3, text='浏览器路径：').pack(side='left')
        self.set_browser = ttk.Entry(r3, width=70)
        self.set_browser.insert(0, self.cfg.get('rep_browser', ''))
        self.set_browser.pack(side='left')

        ttk.Button(f, text='保存设置', command=self.save_settings).pack(pady=10)
        ttk.Label(f, text='原版配置键（conf\\config.ini 的 [data] 数字键）已原样保留，复刻版新增项以 rep_ 开头。',
                  foreground='#666').pack(anchor='w', padx=12)

    def save_settings(self):
        self.cfg.set('rep_tts_engine', self.set_engine.get())
        self.cfg.set('rep_aliyun_key', self.set_aliyun.get().strip())
        self.cfg.set('rep_dashscope_key', self.set_dash.get().strip())
        self.cfg.set('rep_browser', self.set_browser.get().strip())
        self.cfg.set('rep_voice', self.tts_voice.get())
        self.cfg.set('rep_rate', int(float(self.vf_rate.get())))
        self.cfg.set('rep_volume', int(float(self.vf_vol.get())))
        self.cfg.set('rep_vf_interval', self.vf_interval.get())
        self.cfg.save()
        self._apply_voice_settings()
        self.log('设置已保存')

    def _apply_voice_settings(self):
        self.cfg.set('rep_voice', self.tts_voice.get())
        self.cfg.set('rep_rate', int(float(self.vf_rate.get())))
        self.cfg.set('rep_volume', int(float(self.vf_vol.get())))
        self.cfg.save()
        if self.engine:
            self.engine.speaker.voice = self.tts_voice.get()
            self.engine.speaker.rate = int(float(self.vf_rate.get()))
            self.engine.speaker.volume = int(float(self.vf_vol.get()))

    # ================= 日志 =================
    def _build_log(self):
        box = ttk.LabelFrame(self.root, text='运行日志')
        box.pack(fill='both', padx=8, pady=(0, 8))
        self.logbox = tk.Text(box, height=9, font=('Consolas', 9), state='disabled', bg='#101418', fg='#9EE493')
        self.logbox.pack(fill='both', expand=True)

    def log(self, msg):
        """线程安全日志：任意线程都往队列里塞，主线程定时 drain。"""
        self.logq.put('[%s] %s' % (time.strftime('%H:%M:%S'), msg))

    def _poll_log(self):
        try:
            while True:
                line = self.logq.get_nowait()
                self.logbox.configure(state='normal')
                self.logbox.insert('end', line + '\n')
                self.logbox.see('end')
                self.logbox.configure(state='disabled')
        except queue.Empty:
            pass
        except Exception:
            return
        try:
            self.root.after(120, self._poll_log)
        except Exception:
            pass

    @staticmethod
    def _num(v, default):
        try:
            return float(v)
        except (TypeError, ValueError):
            return default

    def quit(self):
        try:
            self.engine.stop_all()
        except Exception:
            pass
        self.root.destroy()


def eng_machine_code():
    from .license import machine_code
    return machine_code()
