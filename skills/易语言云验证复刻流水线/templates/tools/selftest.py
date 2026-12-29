# -*- coding: utf-8 -*-
"""复刻版自检：卡密引擎 / 话术读写 / 关键词匹配 / 本地 TTS / 引擎线程。退出码 0 = 全部通过。"""
import json
import os
import sys
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, 'replica'))

from xmf import engine as eng            # noqa: E402
from xmf import license as lic           # noqa: E402
from xmf import paths                    # noqa: E402
from xmf import tts                      # noqa: E402
from xmf.config import ProgramConfig     # noqa: E402

res = []


def check(name, cond, detail=''):
    res.append({'name': name, 'ok': bool(cond), 'detail': str(detail)[:300]})
    print(('PASS ' if cond else 'FAIL ') + name + '  ' + str(detail)[:200])


# 1. 卡密长度
check('卡密长度错误-31位', lic.verify('A' * 31)[1] == '卡密长度错误!', lic.verify('A' * 31))
check('卡密长度错误-空', lic.verify('')[1] == '卡密长度错误!')
# 2. 32 位卡密 → 本地放行
ok, msg = lic.verify('TESTCARD' + '0' * 24)
check('32位卡密登录成功', ok and msg == '登录成功', msg)
check('license.dat 生成', os.path.exists(paths.LICENSE_DAT), paths.LICENSE_DAT)
check('机器码', lic.machine_code().count('-') == 3, lic.machine_code())
check('换绑', bool(lic.rebind()))
# 3. 话术读写
rows = eng.read_kv(paths.F_YYKF)
check('读 AI语音客服话术', len(rows) >= 3, '%d 条' % len(rows))
check('关键词匹配 多少钱', eng.match_keyword(rows, '主播这个多少钱') == '九块九', eng.match_keyword(rows, '主播这个多少钱'))
check('关键词匹配 多词', eng.match_keyword(rows, '我买了已拍') == '好的，姐姐已经给你安排加急')
check('未命中返回None', eng.match_keyword(rows, '主播好漂亮') is None)
tmp = os.path.join(paths.TEMP_DIR, '_selftest_lines.txt')
eng.write_lines(tmp, ['第一句', '第二句'])
check('话术文件读写', eng.read_lines(tmp) == ['第一句', '第二句'])
os.remove(tmp)
# 4. 本地 TTS
wav = tts.synthesize('欢迎来到直播间，测试语音合成', os.path.join(paths.TEMP_DIR, '_selftest.wav'),
                     voice='Microsoft Huihui Desktop', rate=0, volume=100)
check('本地TTS生成wav', os.path.exists(wav) and os.path.getsize(wav) > 5000, '%s %d bytes' % (wav, os.path.getsize(wav)))
os.remove(wav)
check('可用中文语音', any('Huihui' in v for v in tts.available_voices()), tts.available_voices())
# 5. 引擎
logs = []
cfg = ProgramConfig(paths.CONFIG_INI)
e = eng.LiveEngine(cfg, logs.append)
r = e.handle_comment('小美姐', '什么时候发货', rows, mode='text', dedupe=True)
check('客服处理弹幕', r == '今天拍明天发货哦', r)
r2 = e.handle_comment('小美姐', '什么时候发货', rows, mode='text', dedupe=True)
check('屏蔽重复提问', r2 is None, r2)
e.start_text_field(['测试文字场控1'], 0.4)
time.sleep(1.0)
e.stop('自动文字场控')
check('自动文字场控线程', any('自动文字场控' in x for x in logs), logs[:3])
e.speaker.stop()
# 6. 配置文件保留原键
raw = open(paths.CONFIG_INI, encoding='gbk', errors='replace').read()
check('原版config键保留', 'd241=1' in raw and 'tyqw2=' in raw)

ok_all = all(r['ok'] for r in res)
out = os.path.join(BASE, 'tools', 'selftest_result.json')
json.dump({'ok': ok_all, 'passed': sum(1 for r in res if r['ok']), 'total': len(res), 'items': res},
          open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('\nRESULT: %d/%d passed -> %s' % (sum(1 for r in res if r['ok']), len(res), out))
sys.exit(0 if ok_all else 1)
