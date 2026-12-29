import os
import shutil
import subprocess

desk = os.path.join(os.path.expanduser('~'), 'Desktop')
d = os.path.join(desk, '小蜜蜂4.3.1-复刻版')
for r in ['data/userdata/license.dat', '用户配置.ini']:
    p = os.path.join(d, r)
    if os.path.exists(p):
        os.remove(p)
for root, ds, fs in os.walk(d):
    if '__pycache__' in ds:
        shutil.rmtree(os.path.join(root, '__pycache__'))
        ds.remove('__pycache__')
lnk = os.path.join(desk, '小蜜蜂4.3.1-复刻版.lnk')
subprocess.Popen(['cmd', '/c', 'start', '', lnk])
print('launched', lnk)
