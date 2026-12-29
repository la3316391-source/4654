# -*- coding: utf-8 -*-
"""语音合成/播放。

原版：调用阿里云智能语音（nls-gateway.cn-shanghai.aliyuncs.com/stream/v1/tts）+ bass.dll 播放。
复刻版：默认走 Windows 本地语音（System.Speech / SAPI，中文语音 Microsoft Huihui），
        生成 wav 到 temp\\音频 后用 winsound 播放（真出声）。配置里填了阿里云参数才走云端。
"""
import base64
import os
import queue
import subprocess
import threading
import time
import uuid

try:
    import winsound
except ImportError:      # 非 Windows
    winsound = None

from . import paths

PS_SYNTH = r'''
param([string]$TextFile, [string]$OutFile, [string]$Voice, [int]$Rate = 0, [int]$Volume = 100)
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
if ($Voice) { try { $s.SelectVoice($Voice) } catch {} }
$s.Rate = $Rate
$s.Volume = $Volume
$s.SetOutputToWaveFile($OutFile)
$t = Get-Content -LiteralPath $TextFile -Raw -Encoding UTF8
$s.Speak($t)
$s.Dispose()
'''

_ps_script = None


def _script_path():
    global _ps_script
    if _ps_script and os.path.exists(_ps_script):
        return _ps_script
    p = os.path.join(paths.TEMP_DIR, 'sapi_synth.ps1')
    with open(p, 'w', encoding='utf-8-sig') as f:
        f.write(PS_SYNTH)
    _ps_script = p
    return p


def available_voices():
    """列出本机 SAPI 语音。"""
    try:
        out = subprocess.run(
            ['powershell', '-NoProfile', '-Command',
             'Add-Type -AssemblyName System.Speech; '
             '$s=New-Object System.Speech.Synthesis.SpeechSynthesizer; '
             '$s.GetInstalledVoices() | ForEach-Object { $_.VoiceInfo.Name }'],
            capture_output=True, text=True, errors='replace', creationflags=0x08000000, timeout=30)
        return [l.strip() for l in out.stdout.splitlines() if l.strip()]
    except Exception:
        return []


def synthesize(text, out_wav=None, voice='Microsoft Huihui Desktop', rate=0, volume=100):
    """离线合成 wav，返回文件路径。"""
    os.makedirs(paths.AUDIO_DIR, exist_ok=True)
    if out_wav is None:
        out_wav = os.path.join(paths.AUDIO_DIR, '%s.wav' % uuid.uuid4().hex[:12])
    tf = os.path.join(paths.TEMP_DIR, '_tts_text_%s.txt' % uuid.uuid4().hex[:8])
    with open(tf, 'w', encoding='utf-8') as f:
        f.write(text)
    try:
        r = subprocess.run(
            ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', _script_path(),
             '-TextFile', tf, '-OutFile', out_wav, '-Voice', voice or '', '-Rate', str(int(rate)),
             '-Volume', str(int(volume))],
            capture_output=True, text=True, errors='replace', creationflags=0x08000000, timeout=120)
        if not os.path.exists(out_wav) or os.path.getsize(out_wav) < 100:
            raise RuntimeError('语音合成失败: %s' % (r.stderr or r.stdout)[:300])
    finally:
        try:
            os.remove(tf)
        except OSError:
            pass
    return out_wav


def play(path, stop_event=None):
    if winsound is None:
        return False
    if stop_event is not None and stop_event.is_set():
        return False
    winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_NODEFAULT)
    return True


class Speaker(object):
    """后台播报线程：队列 + 可中断。"""

    def __init__(self, voice='Microsoft Huihui Desktop', rate=0, volume=100, log=None):
        self.voice = voice
        self.rate = rate
        self.volume = volume
        self.log = log or (lambda *a: None)
        self.q = queue.Queue()
        self._stop = threading.Event()
        self._t = None
        self.spoken = 0
        self.last_wav = None
        self.lock = threading.Lock()

    def say(self, text):
        if text and text.strip():
            self.q.put(text.strip())

    def start(self):
        if self._t and self._t.is_alive():
            return
        self._stop.clear()
        self._t = threading.Thread(target=self._run, daemon=True)
        self._t.start()

    def stop(self):
        self._stop.set()
        with self.q.mutex:
            self.q.queue.clear()
        if winsound:
            try:
                winsound.PlaySound(None, winsound.SND_PURGE)
            except Exception:
                pass

    def _run(self):
        while not self._stop.is_set():
            try:
                text = self.q.get(timeout=0.3)
            except queue.Empty:
                continue
            if self._stop.is_set():
                break
            try:
                wav = synthesize(text, voice=self.voice, rate=self.rate, volume=self.volume)
                self.last_wav = wav
                self.spoken += 1
                self.log('【AI语音播放】%s' % text)
                play(wav, self._stop)
                if os.path.exists(wav):
                    try:
                        os.remove(wav)
                    except OSError:
                        pass
            except Exception as e:
                self.log('生成语音错误：%s' % e)
