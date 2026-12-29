#!/usr/bin/env python3
"""截图比对：算整体差异、生成热区图、给出分区排名。

用法:
  python pixel_diff.py --a ref.png --b mine.png --report diff.md [--heat heat.png] [--threshold 24]

需要 Pillow：pip install pillow
"""
import argparse
import os
import sys


def load(path):
    from PIL import Image
    return Image.open(path).convert('RGB')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--a', required=True, help='参照图（目标软件截图）')
    ap.add_argument('--b', required=True, help='复刻图（自己界面截图）')
    ap.add_argument('--report', default='diff.md')
    ap.add_argument('--heat', default='', help='热区图输出路径（可选）')
    ap.add_argument('--threshold', type=int, default=24,
                    help='单像素 RGB 差超过该值算差异（默认 24，抗锯齿噪声）')
    args = ap.parse_args()

    try:
        from PIL import Image, ImageChops
    except ImportError:
        print('缺少 Pillow：pip install pillow')
        return 1

    if not (os.path.isfile(args.a) and os.path.isfile(args.b)):
        print('文件不存在: %s / %s' % (args.a, args.b))
        return 1

    a = load(args.a)
    b = load(args.b)

    if a.size != b.size:
        print('尺寸不同: 参照 %s vs 复刻 %s → 先统一窗口尺寸（这是第一优先级问题）'
              % (a.size, b.size))
        b = b.resize(a.size)

    w, h = a.size
    diff = ImageChops.difference(a, b)
    gray = diff.convert('L')
    px = list(gray.getdata())
    total = w * h
    bad = sum(1 for v in px if v > args.threshold)
    pct = bad * 100.0 / total

    # 分区：3 列 x 3 行，给出每格差异率
    regions = []
    for ry in range(3):
        for rx in range(3):
            x0, x1 = w * rx // 3, w * (rx + 1) // 3
            y0, y1 = h * ry // 3, h * (ry + 1) // 3
            cnt = 0
            n = 0
            for y in range(y0, y1, 2):
                row = y * w
                for x in range(x0, x1, 2):
                    n += 1
                    if px[row + x] > args.threshold:
                        cnt += 1
            r = cnt * 100.0 / max(1, n)
            names = [['左上', '中上', '右上'],
                     ['左中', '中心', '右中'],
                     ['左下', '中下', '右下']]
            regions.append((names[ry][rx], r))
    regions.sort(key=lambda t: -t[1])

    lines = []
    lines.append('# 截图比对报告\n')
    lines.append('- 参照: `%s`' % os.path.basename(args.a))
    lines.append('- 复刻: `%s`' % os.path.basename(args.b))
    lines.append('- 尺寸: %dx%d' % (w, h))
    lines.append('- 阈值: %d' % args.threshold)
    lines.append('')
    verdict = '✅ 达标（<3%）' if pct < 3 else ('🟡 接近（3~8%）' if pct < 8 else '❌ 差距大（>8%）')
    lines.append('## 整体差异: **%.2f%%**  %s\n' % (pct, verdict))
    lines.append('## 分区排名（差异大到小）\n')
    lines.append('| 区域 | 差异率 |')
    lines.append('|---|---|')
    for name, r in regions:
        lines.append('| %s | %.1f%% |' % (name, r))
    lines.append('')
    top = regions[0]
    lines.append('## 下一步建议\n')
    lines.append('先改差异最大的「%s」（%.1f%%），改完重跑本脚本。' % (top[0], top[1]))
    lines.append('一次只改一个维度：区块尺寸 → 配色 → 字号 → 圆角阴影 → 图标。')

    with open(args.report, 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    if args.heat:
        # 热区图：差异放大成红，其余压暗
        mask = gray.point(lambda v: 255 if v > args.threshold else 0)
        heat = Image.new('RGB', (w, h), (0, 0, 0))
        dark = a.point(lambda v: int(v * 0.25))
        heat.paste(dark, (0, 0))
        red = Image.new('RGB', (w, h), (255, 60, 60))
        heat.paste(red, (0, 0), mask)
        heat.save(args.heat)
        print('热区图: %s' % args.heat)

    print('整体差异 %.2f%%  最大差异区: %s (%.1f%%)' % (pct, top[0], top[1]))
    print('报告: %s' % args.report)
    return 0 if pct < 3 else 2


if __name__ == '__main__':
    sys.exit(main())
