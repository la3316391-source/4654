#!/usr/bin/env python3
"""从截图生成界面骨架 index.html（结构正确、配色取自截图）。

用法:
  python build_ui.py --shots D:\\work\\shots --out D:\\work\\replica --title 洗图大师

只依赖标准库；装了 Pillow 会自动取主色，否则用默认深色科技风。
"""
import argparse
import json
import os
import sys


def sample_palette(shot_path):
    """从截图采样配色。失败返回 None。"""
    try:
        from PIL import Image
    except ImportError:
        return None
    try:
        im = Image.open(shot_path).convert('RGB')
        w, h = im.size
        # 取三处：左上（菜单/侧栏）、中心（画布）、顶部（工具栏）
        pts = [(max(2, w // 40), max(2, h // 20)),
               (w // 2, h // 2),
               (w // 2, max(2, h // 40))]
        cols = []
        for p in pts:
            # 3x3 均值，避开单像素噪点
            rs = gs = bs = n = 0
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    x = min(w - 1, max(0, p[0] + dx))
                    y = min(h - 1, max(0, p[1] + dy))
                    r, g, b = im.getpixel((x, y))
                    rs += r; gs += g; bs += b; n += 1
            cols.append((rs // n, gs // n, bs // n))
        return {'side': cols[0], 'canvas': cols[1], 'bar': cols[2], 'size': (w, h)}
    except Exception:
        return None


def hexc(t):
    return '#%02X%02X%02X' % t


def luminance(t):
    return 0.299 * t[0] + 0.587 * t[1] + 0.114 * t[2]


def pick_accent(pal):
    """挑一个"像品牌色"的值：饱和度最高的那个；测不出就用默认蓝。"""
    if not pal:
        return '#2F6BFF'
    cands = [pal['side'], pal['canvas'], pal['bar']]
    best, best_score = None, -1
    for c in cands:
        mx, mn = max(c), min(c)
        score = mx - mn  # 粗略饱和度
        if score > best_score:
            best, best_score = c, score
    if best_score < 24:
        return '#2F6BFF'
    # 提亮一点，避免取到暗色品牌色
    return hexc(tuple(min(255, int(v * 1.25) + 12) for v in best))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--shots', required=True, help='截图目录（含 index.json 或直接 png）')
    ap.add_argument('--out', required=True, help='输出目录')
    ap.add_argument('--title', default='复刻界面')
    args = ap.parse_args()

    shots_dir = args.shots
    if not os.path.isdir(shots_dir):
        print('截图目录不存在: %s' % shots_dir)
        return 1

    # 读 index.json（capture_ui.ps1 产出）
    meta = []
    idx = os.path.join(shots_dir, 'index.json')
    if os.path.isfile(idx):
        try:
            with open(idx, 'r', encoding='utf-8-sig') as f:
                meta = json.load(f)
            if isinstance(meta, dict):
                meta = [meta]
        except Exception as e:
            print('index.json 读取失败（忽略）: %s' % e)

    pngs = sorted([f for f in os.listdir(shots_dir) if f.lower().endswith('.png')])
    if not pngs:
        print('目录里没有 png 截图')
        return 1

    main_shot = None
    if meta:
        # 取面积最大的窗口当主界面
        meta_sorted = sorted(meta, key=lambda m: (m.get('w', 0) * m.get('h', 0)), reverse=True)
        main_shot = os.path.join(shots_dir, meta_sorted[0]['file'])
    if not main_shot or not os.path.isfile(main_shot):
        main_shot = os.path.join(shots_dir, pngs[0])

    pal = sample_palette(main_shot)
    accent = pick_accent(pal)

    if pal:
        dark = luminance(pal['canvas']) < 110
        bg = hexc(pal['canvas'])
        panel = hexc(tuple(min(255, int(v * 1.18) + 8) for v in pal['canvas'])) if dark else hexc(pal['side'])
        bar = hexc(pal['bar'])
        text = '#E8EDF5' if dark else '#1C2430'
        sub = '#8A93A3' if dark else '#6A7382'
        line = 'rgba(255,255,255,.10)' if dark else 'rgba(0,0,0,.08)'
        size = pal.get('size', (1280, 800))
    else:
        dark = True
        bg, panel, bar = '#0E1218', '#151B24', '#11161E'
        text, sub, line = '#E8EDF5', '#8A93A3', 'rgba(255,255,255,.10)'
        size = (1280, 800)

    w, h = size
    os.makedirs(args.out, exist_ok=True)
    out_html = os.path.join(args.out, 'index.html')

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{args.title}</title>
<style>
:root {{
  --bg: {bg};
  --panel: {panel};
  --bar: {bar};
  --accent: {accent};
  --text: {text};
  --sub: {sub};
  --line: {line};
  --r: 8px;
}}
* {{ box-sizing: border-box; }}
html, body {{ height: 100%; margin: 0; }}
body {{
  background: var(--bg); color: var(--text);
  font: 13px/1.5 "Microsoft YaHei", "Segoe UI", system-ui, sans-serif;
  overflow: hidden;
}}
.win {{ display: flex; flex-direction: column; height: 100vh; }}
.titlebar {{
  height: 32px; flex: 0 0 32px; display: flex; align-items: center;
  padding: 0 12px; gap: 8px; background: var(--bar);
  border-bottom: 1px solid var(--line); font-size: 12.5px; color: var(--sub);
  -webkit-app-region: drag; user-select: none;
}}
.titlebar .grow {{ flex: 1 1 auto; }}
.titlebar .btn {{ -webkit-app-region: no-drag; }}

.body {{ flex: 1 1 auto; display: flex; min-height: 0; }}

/* 左栏：功能分组 */
.side {{ flex: 0 0 200px; background: var(--panel); border-right: 1px solid var(--line); padding: 10px 8px; overflow: auto; }}
.grp {{ margin-bottom: 14px; }}
.grp h6 {{ margin: 0 0 6px 8px; font: 11.5px/1 inherit; color: var(--sub); letter-spacing: .4px; }}
.item {{ height: 34px; display: flex; align-items: center; gap: 8px; padding: 0 10px; border-radius: 6px; color: var(--text); cursor: pointer; }}
.item:hover {{ background: rgba(127,127,127,.12); }}
.item.on {{ background: color-mix(in srgb, var(--accent) 22%, transparent); color: var(--accent); }}
.item .ico {{ width: 16px; text-align: center; opacity: .85; }}

/* 中栏 */
.main {{ flex: 1 1 auto; display: flex; flex-direction: column; min-width: 0; }}
.toolbar {{ height: 48px; flex: 0 0 48px; display: flex; align-items: center; gap: 8px; padding: 0 12px; background: var(--bar); border-bottom: 1px solid var(--line); }}
.btn {{ height: 30px; padding: 0 14px; border-radius: 6px; border: 1px solid var(--line); background: transparent; color: var(--text); cursor: pointer; font: inherit; }}
.btn:hover {{ background: rgba(127,127,127,.13); }}
.btn.pri {{ background: var(--accent); border-color: transparent; color: #fff; }}
.btn.pri:hover {{ filter: brightness(1.08); }}
.btn:disabled {{ opacity: .45; cursor: default; }}

.canvas {{ flex: 1 1 auto; display: flex; align-items: center; justify-content: center; overflow: auto; padding: 16px; }}
.canvas .ph {{ width: min(720px, 92%); aspect-ratio: 16 / 10; border: 2px dashed var(--line); border-radius: 10px; display: flex; align-items: center; justify-content: center; color: var(--sub); flex-direction: column; gap: 8px; }}

/* 右栏：属性 */
.props {{ flex: 0 0 260px; background: var(--panel); border-left: 1px solid var(--line); padding: 12px 10px; overflow: auto; }}
.sec {{ margin-bottom: 16px; }}
.sec h5 {{ margin: 0 0 8px; font: 12px/1 inherit; color: var(--sub); letter-spacing: .3px; text-transform: uppercase; }}
.row {{ display: flex; align-items: center; justify-content: space-between; height: 30px; font-size: 12.5px; }}
.row .k {{ color: var(--sub); }}
.row .v {{ color: var(--text); }}

/* 底部状态条 */
.status {{ height: 28px; flex: 0 0 28px; display: flex; align-items: center; gap: 12px; padding: 0 12px; background: var(--bar); border-top: 1px solid var(--line); font-size: 11.5px; color: var(--sub); }}
.status .grow {{ flex: 1 1 auto; }}
</style>
</head>
<body>
<div class="win">
  <div class="titlebar">
    <b style="color:var(--text)">{args.title}</b>
    <span class="grow"></span>
    <button class="btn" style="height:22px;padding:0 10px">—</button>
    <button class="btn" style="height:22px;padding:0 10px">▢</button>
    <button class="btn" style="height:22px;padding:0 10px">✕</button>
  </div>

  <div class="body">
    <aside class="side">
      <div class="grp">
        <h6>图片处理</h6>
        <div class="item on"><span class="ico">◍</span>去水印</div>
        <div class="item"><span class="ico">▤</span>批量处理</div>
        <div class="item"><span class="ico">◫</span>图片裁剪</div>
        <div class="item"><span class="ico">◎</span>格式转换</div>
      </div>
      <div class="grp">
        <h6>文字识别</h6>
        <div class="item"><span class="ico">T</span>图片转文字</div>
        <div class="item"><span class="ico">≡</span>批量识别</div>
      </div>
      <div class="grp">
        <h6>设置</h6>
        <div class="item"><span class="ico">⚙</span>参数配置</div>
        <div class="item"><span class="ico">⌸</span>输出目录</div>
      </div>
    </aside>

    <main class="main">
      <div class="toolbar">
        <button class="btn pri" id="btnRun">开始处理</button>
        <button class="btn" id="btnAdd">添加图片</button>
        <button class="btn" id="btnOut">输出目录</button>
        <span style="flex:1"></span>
        <button class="btn" id="btnClear">清空</button>
      </div>
      <div class="canvas">
        <div class="ph" id="drop">
          <div style="font-size:28px">⇪</div>
          <div>把图片拖进来，或点「添加图片」</div>
          <div style="font-size:11.5px;opacity:.7">支持 png / jpg / webp / bmp</div>
        </div>
      </div>
    </main>

    <aside class="props">
      <div class="sec">
        <h5>处理参数</h5>
        <div class="row"><span class="k">模式</span><span class="v" id="vMode">自动</span></div>
        <div class="row"><span class="k">强度</span><span class="v" id="vStrength">中</span></div>
        <div class="row"><span class="k">保留原图</span><span class="v">是</span></div>
      </div>
      <div class="sec">
        <h5>输出</h5>
        <div class="row"><span class="k">目录</span><span class="v" id="vOut">./out</span></div>
        <div class="row"><span class="k">格式</span><span class="v">png</span></div>
      </div>
      <div class="sec">
        <h5>队列</h5>
        <div class="row"><span class="k">待处理</span><span class="v" id="vWait">0</span></div>
        <div class="row"><span class="k">已完成</span><span class="v" id="vDone">0</span></div>
      </div>
    </aside>
  </div>

  <div class="status">
    <span id="stText">就绪</span>
    <span class="grow"></span>
    <span id="stCount">0 张</span>
  </div>
</div>

<script>
/* 骨架自带最小交互：点按钮有反馈，避免"按钮是摆设" */
(function(){{
  var files = [];
  var $ = function(id){{ return document.getElementById(id); }};
  function st(t){{ $('stText').textContent = t; }}
  function draw(){{
    $('vWait').textContent = files.length;
    $('stCount').textContent = files.length + ' 张';
    var d = $('drop');
    if(files.length){{
      d.innerHTML = '<div style="font-size:28px">✓</div><div>已选择 ' + files.length + ' 张图片</div>';
    }}
  }}
  $('btnAdd').onclick = function(){{
    var inp = document.createElement('input');
    inp.type = 'file'; inp.multiple = true; inp.accept = 'image/*';
    inp.onchange = function(){{
      for(var i=0;i<inp.files.length;i++) files.push(inp.files[i].name);
      draw(); st('已添加 ' + inp.files.length + ' 张');
    }};
    inp.click();
  }};
  $('btnRun').onclick = function(){{
    if(!files.length){{ st('请先添加图片'); return; }}
    st('处理中…（此处接 wm_remove.py 或后端接口）');
    setTimeout(function(){{ $('vDone').textContent = files.length; st('完成 ' + files.length + ' 张'); }}, 600);
  }};
  $('btnClear').onclick = function(){{ files = []; $('drop').innerHTML = '<div style="font-size:28px">⇪</div><div>把图片拖进来，或点「添加图片」</div>'; $('vDone').textContent = 0; draw(); st('就绪'); }};
  $('btnOut').onclick = function(){{ st('输出目录：' + $('vOut').textContent); }};
  var dr = $('drop');
  dr.addEventListener('dragover', function(e){{ e.preventDefault(); dr.style.borderColor = 'var(--accent)'; }});
  dr.addEventListener('dragleave', function(){{ dr.style.borderColor = 'var(--line)'; }});
  dr.addEventListener('drop', function(e){{
    e.preventDefault(); dr.style.borderColor = 'var(--line)';
    for(var i=0;i<e.dataTransfer.files.length;i++) files.push(e.dataTransfer.files[i].name);
    draw(); st('已拖入 ' + e.dataTransfer.files.length + ' 张');
  }});
}})();
</script>
</body>
</html>
"""
    with open(out_html, 'w', encoding='utf-8') as f:
        f.write(html)

    # 写一份 spec 草稿，供人工补细节
    spec = os.path.join(args.out, 'ui-spec.md')
    if not os.path.isfile(spec):
        with open(spec, 'w', encoding='utf-8') as f:
            f.write('# UI 规格草稿（自动生成，需按截图校正）\n\n')
            f.write('主参照: %s\n\n' % os.path.basename(main_shot))
            f.write('| 项 | 值 |\n|---|---|\n')
            f.write('| 窗口 | %dx%d |\n' % (w, h))
            f.write('| 背景 | %s |\n' % bg)
            f.write('| 面板 | %s |\n' % panel)
            f.write('| 工具栏 | %s |\n' % bar)
            f.write('| 主色 | %s |\n' % accent)
            f.write('| 文字 | %s |\n' % text)
            f.write('| 次要文字 | %s |\n' % sub)
            f.write('\n> 逐项对照截图修正后，再用 pixel_diff.py 收敛。\n')

    print('已生成: %s' % out_html)
    print('已生成: %s' % spec)
    print('主色 %s / 背景 %s / 面板 %s' % (accent, bg, panel))
    print('下一步: 打开 index.html 对照截图，改 ui-spec.md，再跑 pixel_diff.py')
    return 0


if __name__ == '__main__':
    sys.exit(main())
