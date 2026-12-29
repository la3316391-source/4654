# -*- coding: utf-8 -*-
"""话术文件读写 + 直播场控/客服/播报引擎（全部本地运行，不依赖原厂服务器）。"""
import os
import random
import re
import threading
import time

from . import paths
from .tts import Speaker


# ------------------------------- 话术文件 -------------------------------
def _read_text(path):
    """原版话术文件是 GBK；也兼容用户用记事本另存为 UTF-8。"""
    raw = open(path, 'rb').read()
    for enc in ('utf-8-sig', 'gbk', 'gb18030'):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode('gbk', errors='replace')


def read_lines(path):
    if not os.path.exists(path):
        return []
    return [l.strip() for l in _read_text(path).splitlines() if l.strip()]


def write_lines(path, lines):
    # 与原件一致：GBK + CRLF
    with open(path, 'w', encoding='gbk', errors='replace', newline='\r\n') as f:
        for l in lines:
            f.write(l.strip() + '\r\n')


def read_kv(path):
    """关键词=回复  （原版 aiyuyingkf_1.txt / znkf_1.txt 格式，回复末尾的 | 是分隔符）"""
    out = []
    for line in read_lines(path):
        if '=' not in line:
            continue
        k, v = line.split('=', 1)
        v = v.rstrip('|').strip()
        out.append([k.strip(), v])
    return out


def write_kv(path, rows):
    with open(path, 'w', encoding='gbk', errors='replace', newline='\r\n') as f:
        for k, v in rows:
            k = k.strip()
            v = v.strip()
            if not k:
                continue
            f.write('%s=%s|\r\n' % (k, v))


def match_keyword(rows, text):
    """关键词可以是空格分隔的多个词，命中任意一个即回复。"""
    text = text or ''
    for kws, reply in rows:
        for kw in re.split(r'[\s,，/]+', kws):
            kw = kw.strip()
            if kw and kw in text:
                return reply
    return None


# ------------------------------- 引擎 -------------------------------
class LiveEngine(object):
    def __init__(self, config, log):
        self.cfg = config
        self.log = log                      # log(str) -> UI 日志
        self.speaker = Speaker(voice=config.voice(), rate=config.rate(),
                               volume=config.volume(), log=log)
        self.speaker.start()
        self._stop = {}                     # 任务名 -> Event
        self._threads = {}
        self.stats = {'spoken': 0, 'replies': 0, 'comments': 0}
        self._seen = {}                     # 屏蔽重复提问: (user,text) -> ts

    # --------- 通用线程管理 ---------
    def running(self, name):
        t = self._threads.get(name)
        return bool(t and t.is_alive() and not self._stop[name].is_set())

    def stop(self, name):
        ev = self._stop.get(name)
        if ev:
            ev.set()
        self.log('【%s】已停止' % name)

    def stop_all(self):
        for name in list(self._stop.keys()):
            if self.running(name):
                self.stop(name)
        self.speaker.stop()

    def _spawn(self, name, fn):
        if self.running(name):
            return False
        ev = threading.Event()
        self._stop[name] = ev
        t = threading.Thread(target=fn, args=(ev,), daemon=True, name=name)
        self._threads[name] = t
        t.start()
        return True

    # --------- AI 语音场控（循环朗读话术） ---------
    def start_voice_field(self, lines, interval=8.0, loop=True):
        lines = [l for l in lines if l.strip()]
        if not lines:
            self.log('话术为空，请先添加话术')
            return False

        def work(ev):
            self.log('【AI语音场控】开始，共 %d 条话术，间隔 %ss' % (len(lines), interval))
            while not ev.is_set():
                for l in lines:
                    if ev.is_set():
                        break
                    self.speaker.say(l)
                    self.stats['spoken'] += 1
                    self._wait(ev, interval)
                if not loop:
                    break
            self.log('【AI语音场控】任务结束')

        ok = self._spawn('AI语音场控', work)
        if ok:
            self.log('开启AI语音场控')
        return ok

    # --------- 自动文字场控（循环发文字） ---------
    def start_text_field(self, lines, interval=30.0):
        lines = [l for l in lines if l.strip()]
        if not lines:
            self.log('文字场控话术为空')
            return False

        def work(ev):
            self.log('【自动文字场控】开始，共 %d 条，间隔 %ss' % (len(lines), interval))
            i = 0
            while not ev.is_set():
                l = lines[i % len(lines)]
                i += 1
                self.log('【自动文字场控】发送：%s' % l)
                self._wait(ev, interval)
            self.log('【自动文字场控】任务结束')

        ok = self._spawn('自动文字场控', work)
        if ok:
            self.log('开启自动文字场控')
        return ok

    # --------- AI 实时播报（人数 / 时间） ---------
    def start_broadcast(self, templates, interval=60.0, people=200, speak_time=True):
        templates = templates or ['感谢大家的支持，现在直播间已经来到 %s 人了。']

        def work(ev):
            self.log('【AI实时播报】开始，间隔 %ss' % interval)
            while not ev.is_set():
                tpl = random.choice(templates)
                tpl = tpl.replace('播报人数人', '%s人' % people).replace('人数人', '%s人' % people)
                if '%s' in tpl:
                    tpl = tpl % people
                self.speaker.say(tpl)
                self.log('【AI实时播报】播报人数：%s' % tpl)
                if speak_time:
                    now = time.strftime('%H:%M')
                    self.speaker.say('现在时间是 %s 点' % now)
                self._wait(ev, interval)
            self.log('【AI实时播报】任务结束')

        ok = self._spawn('AI实时播报', work)
        if ok:
            self.log('开启AI实时播报')
        return ok

    # --------- 客服（AI语音客服/智能文字客服共用） ---------
    def handle_comment(self, user, text, rows, mode='voice', dedupe=True, window=300):
        """模拟/接入的弹幕 → 关键词匹配 → 语音或文字回复。返回回复文本或 None。"""
        self.stats['comments'] += 1
        if dedupe:
            key = (user, text)
            now = time.time()
            if now - self._seen.get(key, 0) < window:
                self.log('【%s】屏蔽重复提问：%s' % (mode, text))
                return None
            self._seen[key] = now
        reply = match_keyword(rows, text)
        if not reply:
            self.log('【%s】%s 说：%s（未命中话术）' % (mode, user, text))
            return None
        self.stats['replies'] += 1
        if mode == 'voice':
            self.speaker.say(reply)
            self.log('【Ai语音客服】回复用户【%s】：%s' % (user, reply))
        else:
            self.log('【智能客服】回复用户【%s】：%s' % (user, reply))
        return reply

    def _wait(self, ev, sec):
        end = time.time() + float(sec)
        while time.time() < end and not ev.is_set():
            time.sleep(0.2)
