#!/usr/bin/env python3
"""去水印 / 去文字（OpenCV inpaint），支持单张与批量。

三种模式:
  rect  指定矩形区域，框住水印就删
  auto  用亮度/饱和度找"浅色半透明水印"候选区域（阈值可调）
  text  找深色小字块（OCR 前预处理用），按连通域过滤

用法:
  python wm_remove.py in.png --mode rect --rect 10,20,300,80 -o out.png
  python wm_remove.py in.png --mode auto --strength 3 -o out.png
  python wm_remove.py D:\\pics --mode auto --outdir D:\\pics_out

批量时保持子目录结构；默认不改原图。
"""
import argparse
import os
import sys

IMAGE_EXT = {'.png', '.jpg', '.jpeg', '.webp', '.bmp', '.tif', '.tiff'}


def parse_rect(s):
    parts = [p.strip() for p in s.replace('，', ',').split(',')]
    if len(parts) != 4:
        raise ValueError('rect 需要 4 个数：x,y,w,h')
    return tuple(int(float(p)) for p in parts)


def build_mask_rect(shape, rect):
    import numpy as np
    h, w = shape[:2]
    x, y, rw, rh = rect
    mask = np.zeros((h, w), np.uint8)
    x0, y0 = max(0, x), max(0, y)
    x1, y1 = min(w, x + rw), min(h, y + rh)
    if x1 > x0 and y1 > y0:
        mask[y0:y1, x0:x1] = 255
    return mask


def build_mask_auto(img, strength=2):
    """浅色半透明水印：高亮度 + 低饱和，再按连通域挑横条/块状。"""
    import cv2
    import numpy as np
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    h, s, v = cv2.split(hsv)
    # 强度越大，判定越激进（阈值越低）
    v_thr = max(150, 235 - strength * 15)
    s_thr = min(90, 35 + strength * 12)
    m = ((v > v_thr) & (s < s_thr)).astype(np.uint8) * 255
    # 去掉大片白底：只保留"细长/小面积"区域
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k, iterations=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    out = np.zeros_like(m)
    area_total = img.shape[0] * img.shape[1]
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < 12:
            continue
        if area > area_total * 0.25:      # 太大，八成是背景
            continue
        ratio = w / max(1, h)
        if ratio > 2.2 or ratio < 0.45 or w < 18 or h < 8:
            out[lab == i] = 255
    # 膨胀一圈，盖住描边
    out = cv2.dilate(out, k, iterations=max(1, strength))
    return out


def build_mask_text(img, min_area=20, max_area_ratio=0.02):
    """深色小字块：用于把画面里的说明文字抹掉。"""
    import cv2
    import numpy as np
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    m = (gray < 110).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3))  # 横向连字
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, k, iterations=2)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(m, 8)
    out = np.zeros_like(m)
    total = img.shape[0] * img.shape[1]
    for i in range(1, n):
        x, y, w, h, area = stats[i]
        if area < min_area or area > total * max_area_ratio:
            continue
        out[lab == i] = 255
    out = cv2.dilate(out, k, iterations=1)
    return out


def process_one(src, dst, args):
    import cv2
    img = cv2.imread(src, cv2.IMREAD_UNCHANGED)
    if img is None:
        return False, '读不出图片（格式或权限问题）'

    has_alpha = img.ndim == 3 and img.shape[2] == 4
    if has_alpha:
        rgb = cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
    else:
        rgb = img

    if args.mode == 'rect':
        if not args.rect:
            return False, 'rect 模式需要 --rect x,y,w,h'
        mask = build_mask_rect(rgb.shape, parse_rect(args.rect))
    elif args.mode == 'auto':
        mask = build_mask_auto(rgb, args.strength)
    elif args.mode == 'text':
        mask = build_mask_text(rgb)
    else:
        return False, '未知模式: %s' % args.mode

    if int(mask.max()) == 0:
        return False, '没有找到可处理区域（换个模式或调 --strength）'

    fixed = cv2.inpaint(rgb, mask, max(1, args.radius), cv2.INPAINT_TELEA)

    if has_alpha:
        fixed = cv2.cvtColor(fixed, cv2.COLOR_BGR2BGRA)
        fixed[:, :, 3] = img[:, :, 3]

    os.makedirs(os.path.dirname(os.path.abspath(dst)) or '.', exist_ok=True)
    if not cv2.imwrite(dst, fixed):
        return False, '写文件失败: %s' % dst

    ratio = float((mask > 0).sum()) / (mask.shape[0] * mask.shape[1]) * 100
    return True, '处理 %.1f%% 像素' % ratio


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('target', help='图片文件或目录')
    ap.add_argument('--mode', choices=['rect', 'auto', 'text'], default='auto')
    ap.add_argument('--rect', default='', help='rect 模式：x,y,w,h')
    ap.add_argument('--strength', type=int, default=2, help='auto 模式强度 1~4')
    ap.add_argument('--radius', type=int, default=3, help='inpaint 半径')
    ap.add_argument('-o', '--out', default='', help='输出文件（单张）')
    ap.add_argument('--outdir', default='', help='输出目录（批量）')
    ap.add_argument('--suffix', default='_nowm', help='批量时文件名后缀')
    args = ap.parse_args()

    try:
        import cv2  # noqa: F401
        import numpy  # noqa: F401
    except ImportError as e:
        print('缺少依赖（%s）。安装：pip install opencv-python numpy' % e)
        return 1

    t = args.target
    if os.path.isfile(t):
        if not args.out:
            base, ext = os.path.splitext(t)
            args.out = base + args.suffix + ext
        ok, msg = process_one(t, args.out, args)
        print(('[OK] ' if ok else '[X] ') + os.path.basename(t) + ' → ' + msg)
        return 0 if ok else 2

    if not os.path.isdir(t):
        print('路径不存在: %s' % t)
        return 1

    outdir = args.outdir or (t.rstrip('\\/') + '_out')
    files = []
    for root, _, names in os.walk(t):
        for n in names:
            if os.path.splitext(n)[1].lower() in IMAGE_EXT:
                files.append(os.path.join(root, n))

    if not files:
        print('目录里没有图片')
        return 1

    done = fail = 0
    for f in sorted(files):
        rel = os.path.relpath(f, t)
        base, ext = os.path.splitext(rel)
        dst = os.path.join(outdir, base + args.suffix + ext)
        ok, msg = process_one(f, dst, args)
        if ok:
            done += 1
            print('[OK] %s -> %s' % (rel, msg))
        else:
            fail += 1
            print('[X] %s -> %s' % (rel, msg))

    print('')
    print('完成 %d 张，失败 %d 张，输出目录: %s' % (done, fail, outdir))
    return 0 if fail == 0 else 2


if __name__ == '__main__':
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    sys.exit(main())
