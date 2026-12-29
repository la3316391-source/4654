import os, shutil, subprocess, sys

src = r'F:\work\小蜜蜂\deliver'
dst = os.path.join(os.path.expanduser('~'), 'Desktop', '小蜜蜂4.3.1-复刻版')

# 清理开发期产物
for rel in ['data/userdata/license.dat', '用户配置.ini', 'conf/accounts.json']:
    p = os.path.join(src, rel)
    if os.path.exists(p):
        os.remove(p)
for root, ds, fs in os.walk(src):
    if '__pycache__' in ds:
        shutil.rmtree(os.path.join(root, '__pycache__'))
        ds.remove('__pycache__')
for f in os.listdir(os.path.join(src, 'temp')):
    p = os.path.join(src, 'temp', f)
    if os.path.isfile(p):
        os.remove(p)
for d in ('音频', '录音'):
    dd = os.path.join(src, 'temp', d)
    for f in os.listdir(dd):
        os.remove(os.path.join(dd, f))

if os.path.exists(dst):
    shutil.rmtree(dst)
shutil.copytree(src, dst)
print('copied ->', dst)

# 桌面快捷方式
ps = (
    "$ws = New-Object -ComObject WScript.Shell; "
    "$l = $ws.CreateShortcut('%s'); "
    "$l.TargetPath = '%s'; "
    "$l.WorkingDirectory = '%s'; "
    "$l.IconLocation = 'C:\\\\Windows\\\\System32\\\\shell32.dll,21'; "
    "$l.Description = '小蜜蜂4.3.1 直播助手 复刻版'; "
    "$l.Save()"
)
lnk = os.path.join(os.path.expanduser('~'), 'Desktop', '小蜜蜂4.3.1-复刻版.lnk')
bat = os.path.join(dst, '启动.bat')
cmd = ps % (lnk, bat, dst)
subprocess.run(['powershell', '-NoProfile', '-Command', cmd], capture_output=True, text=True)
print('lnk exists:', os.path.exists(lnk), lnk)
lnk2 = os.path.join(dst, '小蜜蜂4.3.1-复刻版.lnk')
subprocess.run(['powershell', '-NoProfile', '-Command', ps % (lnk2, bat, dst)], capture_output=True, text=True)
print('inner lnk:', os.path.exists(lnk2))
print('files:', sum(len(fs) for _, _, fs in os.walk(dst)))
