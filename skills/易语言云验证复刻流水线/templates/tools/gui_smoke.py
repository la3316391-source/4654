# -*- coding: utf-8 -*-
"""GUI 冒烟测试：真实构建主界面 → 启动语音场控 → 校验播报日志 → 逐页切换截图。"""
import os
import subprocess
import sys
import time
import tkinter as tk

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'replica'))

from xmf.main_ui import MainWindow   # noqa: E402

root = tk.Tk()
mw = MainWindow(root)
root.update()
tabs = [mw.nb.tab(i, 'text').strip() for i in range(mw.nb.index('end'))]
print('TABS:', tabs)

logs = []
tb = mw.logbox

# 启动 AI 语音场控（只放 2 条话术，间隔 1s），验证真实走本地 TTS 并播放
mw.vf_list.delete(0, 'end')
mw.vf_list.insert('end', '欢迎来到直播间')
mw.vf_list.insert('end', '喜欢主播的点点关注')
mw.vf_interval.set(1)
mw.vf_loop.set(False)
mw.start_vf()
t0 = time.time()
while time.time() - t0 < 20:
    root.update()
    txt = mw.logbox.get('1.0', 'end')
    if '任务结束' in txt:
        break
    time.sleep(0.2)
txt = mw.logbox.get('1.0', 'end')
print('LOG_HAS_SPEAK:', '【AI语音播放】' in txt)
print('LOG_TAIL:')
print('\n'.join(txt.strip().splitlines()[-6:]))
print('SPEAKER_STATS:', mw.engine.speaker.spoken)

# 逐页切换 + 截图（用 PIL 抓屏，若不可用则跳过）
shots = os.path.join(BASE, 'docs', 'verify')
os.makedirs(shots, exist_ok=True)
try:
    from PIL import ImageGrab
    for i in range(mw.nb.index('end')):
        mw.nb.select(i)
        root.update()
        time.sleep(0.3)
        root.update()
        img = ImageGrab.grab()
        img.save(os.path.join(shots, '主界面-%02d-%s.png' % (i + 1, tabs[i])))
    print('SHOTS_OK')
except Exception as e:
    print('SHOTS_SKIP', e)

mw.quit()
