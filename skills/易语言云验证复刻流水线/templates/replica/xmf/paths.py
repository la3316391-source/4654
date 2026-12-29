# -*- coding: utf-8 -*-
"""路径与常量：保持与原版一致的目录结构（conf / data / temp / log）。"""
import os

REPLICA_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(REPLICA_DIR)          # 小蜜蜂4.3.1-复刻版 根目录

CONF_DIR = os.path.join(BASE, 'conf')
DATA_DIR = os.path.join(BASE, 'data')
TEMP_DIR = os.path.join(BASE, 'temp')
AUDIO_DIR = os.path.join(TEMP_DIR, '音频')
REC_DIR = os.path.join(TEMP_DIR, '录音')
LOG_DIR = os.path.join(BASE, 'log')
USERDATA_DIR = os.path.join(BASE, 'data', 'userdata')

CONFIG_INI = os.path.join(CONF_DIR, 'config.ini')
USER_INI = os.path.join(BASE, '用户配置.ini')
LICENSE_DAT = os.path.join(DATA_DIR, 'userdata', 'license.dat')

APP_NAME = '小蜜蜂'
APP_VER = '4.3.1'

for _d in (CONF_DIR, DATA_DIR, TEMP_DIR, AUDIO_DIR, REC_DIR, LOG_DIR, USERDATA_DIR):
    os.makedirs(_d, exist_ok=True)

# 原版支持的使用平台（来自原程序内存字符串）
PLATFORMS = [
    ('抖音', 'https://buyin.jinritemai.com/dashboard/live/control'),
    ('淘宝', 'https://liveplatform.taobao.com/restful/index/live/list'),
    ('小红书', 'https://ark.xiaohongshu.com/live_center_control'),
    ('快手', 'https://zs.kwaixiaodian.com/page/helper?source=SOURCE_LIVE_PC'),
    ('视频号', 'https://channels.weixin.qq.com/platform/live/liveBuild'),
    ('拼多多', 'https://live.pinduoduo.com/'),
]

# 原版话术文件（保持原文件名与原格式）
F_YYCK = os.path.join(DATA_DIR, 'aiyyck_1.txt')       # AI 语音场控话术（一行一条）
F_YYKF = os.path.join(DATA_DIR, 'aiyuyingkf_1.txt')   # AI 语音客服（关键词=回复|）
F_ZNCS = os.path.join(DATA_DIR, 'znkf_1.txt')         # 智能文字客服（关键词=回复）
F_WZCK = os.path.join(DATA_DIR, 'wzck_1.txt')         # 自动文字场控（一行一条）
F_SSBB = os.path.join(DATA_DIR, 'aissbb.txt')         # AI 实时播报模板
F_FAYREN = os.path.join(DATA_DIR, 'fayren.json')      # 阿里云发音人列表（原版自带）
