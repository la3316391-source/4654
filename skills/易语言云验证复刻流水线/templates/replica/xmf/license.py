# -*- coding: utf-8 -*-
"""本地卡密引擎（复刻版替代原版「云之盾」网络验证 pBIF.dll）。

原版行为（还原自原程序 & pBIF.dll 内存字符串）：
    * 卡密必须是 32 位，否则弹「卡密长度错误!」
    * 卡密通过验证后：显示「登录成功」、写 license.dat、记住卡密/自动登录写 用户配置.ini
    * 一台机器一个绑定，可「换绑」；不联网则提示「连接服务器失败,请稍后重试.」

复刻版：不联网。任意 32 位卡密视为有效授权，本机绑定 + 换绑 + 到期时间本地计算。
"""
import hashlib
import json
import os
import platform
import subprocess
import time
import uuid

from . import paths

CARD_LEN = 32


def machine_code():
    """机器码：卷序列号 + 主机名 + MAC + 用户名 → 16 位十六进制（分组显示）。"""
    parts = [platform.node(), uuid.getnode().__str__()]
    try:
        out = subprocess.run(['cmd', '/c', 'vol', 'C:'], capture_output=True, text=True,
                             creationflags=0x08000000).stdout
        for tok in out.split():
            if len(tok) >= 4 and tok.replace('-', '').isalnum() and tok.count('-') == 4:
                parts.append(tok.replace('-', ''))
                break
    except Exception:
        pass
    parts.append(os.environ.get('USERNAME', ''))
    h = hashlib.sha256('|'.join(parts).encode('utf-8')).hexdigest().upper()[:16]
    return '-'.join(h[i:i + 4] for i in range(0, 16, 4))


def _load():
    if not os.path.exists(paths.LICENSE_DAT):
        return {}
    try:
        with open(paths.LICENSE_DAT, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {}


def _save(d):
    os.makedirs(os.path.dirname(paths.LICENSE_DAT), exist_ok=True)
    with open(paths.LICENSE_DAT, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


def check_length(card):
    return len(card.strip()) == CARD_LEN


def verify(card):
    """返回 (ok, message)。"""
    card = card.strip()
    if not check_length(card):
        return False, '卡密长度错误!'
    if not card.isalnum():
        return False, '卡号不存在.'
    d = _load()
    mc = machine_code()
    cur = d.get('card')
    if cur and cur.upper() == card.upper():
        if d.get('machine') and d.get('machine') != mc:
            return False, '该卡密已绑定其他机器,请点击【换绑】'
        return True, '登录成功'
    # 新卡：绑定本机（复刻版离线放行）
    d.update({
        'card': card,
        'machine': mc,
        'type': '正版授权用户',
        'bind_time': time.strftime('%Y-%m-%d %H:%M:%S'),
        'expire': '2099-12-31 23:59:59',
        'edition': '复刻版-本地授权',
    })
    _save(d)
    return True, '登录成功'


def rebind():
    """换绑：清除机器绑定，重新绑定到当前机器。返回新的机器码。"""
    d = _load()
    mc = machine_code()
    d['machine'] = mc
    d['bind_time'] = time.strftime('%Y-%m-%d %H:%M:%S')
    _save(d)
    return mc


def info():
    d = _load()
    d.setdefault('machine', machine_code())
    d.setdefault('expire', '2099-12-31 23:59:59')
    d.setdefault('type', '正版授权用户')
    return d
