# -*- coding: utf-8 -*-
"""INI 读写：保持原版 用户配置.ini / conf\\config.ini 的键名与 GBK 编码。

原版用户配置.ini 结构（取自原程序内存字符串）：
    [程序配置]
    记住用户=假
    自动登录=假
    卡号=
"""
import os


class IniFile:
    def __init__(self, path, encoding='gbk'):
        self.path = path
        self.encoding = encoding
        self.sections = {}       # name -> list[(key, value)]
        self.load()

    def load(self):
        self.sections = {}
        if not os.path.exists(self.path):
            return
        cur = None
        with open(self.path, 'r', encoding=self.encoding, errors='replace') as f:
            for line in f:
                line = line.rstrip('\r\n')
                s = line.strip()
                if not s or s.startswith(';') or s.startswith('#'):
                    continue
                if s.startswith('[') and s.endswith(']'):
                    cur = s[1:-1]
                    self.sections.setdefault(cur, [])
                    continue
                if '=' in s and cur is not None:
                    k, v = s.split('=', 1)
                    self.sections[cur].append((k.strip(), v.strip()))

    def get(self, section, key, default=''):
        for k, v in self.sections.get(section, []):
            if k == key:
                return v
        return default

    def set(self, section, key, value):
        lst = self.sections.setdefault(section, [])
        for i, (k, v) in enumerate(lst):
            if k == key:
                lst[i] = (key, str(value))
                return
        lst.append((key, str(value)))

    def save(self):
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        with open(self.path, 'w', encoding=self.encoding, errors='replace', newline='\r\n') as f:
            for sec, items in self.sections.items():
                f.write('[%s]\r\n' % sec)
                for k, v in items:
                    f.write('%s=%s\r\n' % (k, v))
                f.write('\r\n')


# ------------------- 程序配置（conf\config.ini，原版键名原样保留） -------------------
class ProgramConfig:
    """原版 conf\\config.ini 为 [data] 段落 + 数字键名，含义未知；复刻版不破坏原键，
    只追加 rep_ 前缀的复刻版配置。"""

    def __init__(self, path):
        self.ini = IniFile(path)
        if not self.ini.sections:
            self.ini.sections['data'] = []

    def get(self, key, default=''):
        return self.ini.get('data', key, default) or default

    def set(self, key, value):
        self.ini.set('data', key, value)

    def save(self):
        self.ini.save()

    # 常用项
    def tts_engine(self):
        return self.get('rep_tts_engine', 'local')      # local=SAPI 本地语音; aliyun=阿里云语音

    def voice(self):
        return self.get('rep_voice', 'Microsoft Huihui Desktop')

    def rate(self):
        try:
            return int(self.get('rep_rate', '0'))
        except ValueError:
            return 0

    def volume(self):
        try:
            return int(self.get('rep_volume', '100'))
        except ValueError:
            return 100

    def dashscope_key(self):
        return self.get('rep_dashscope_key', '')

    def aliyun_key(self):
        return self.get('rep_aliyun_key', '')


def load_user_ini(path):
    ini = IniFile(path)
    if not ini.sections:
        ini.sections['程序配置'] = []
    return ini
