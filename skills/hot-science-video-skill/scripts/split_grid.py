#!/usr/bin/env python3
"""九宫格（任意 grid）AI 生成图的自适应分割。

AI 生成的九宫格图格子通常不对齐：有描边/间隙/格子大小不一，
直接均分会把格线切进内容。本脚本在均分边界附近窗口内找
「低能量线」（该行/列像素方差最小的位置）作为实际边界，
比固定均分精确；每格可收缩 margin 去掉格线残边。

用法:
  python split_grid.py --input 01_素材库/generated/spongebob_grid.png \
      --out-dir 01_素材库/generated/split --rows 3 --cols 3 --margin 2

输出: <out-dir>/r1_c1.png ... r{rows}_c{cols}.png（行_列命名，0 基可选）
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np


def load_gray(path: Path) -> np.ndarray:
    try:
        import cv2
        # imread 不支持中文路径 → 用 np.fromfile + imdecode
        data = np.fromfile(str(path), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_GRAYSCALE)
        if img is None:
            sys.exit(f"无法读取图片: {path}")
        return img
    except ImportError:
        from PIL import Image
        return np.asarray(Image.open(path).convert("L"))


def energy_profile(gray: np.ndarray, axis: int) -> np.ndarray:
    """axis=0: 每列的像素方差（找列边界用）；axis=1: 每行的（找行边界用）。
    边界处（格线/间隙/内容突变）能量高，格子内部边缘附近能量低。"""
    return gray.astype(np.float32).var(axis=axis)


def refine_boundaries(profile: np.ndarray, splits: list[int], window: int) -> list[int]:
    """在均分边界附近的窗口内，找能量最低位置作为精修边界。"""
    out = []
    for b in splits:
        lo = max(1, b - window)
        hi = min(len(profile) - 1, b + window)
        seg = profile[lo:hi]
        argmin = int(np.argmin(seg))
        out.append(lo + argmin)
    return out


def split_grid(img_path: Path, out_dir: Path, rows: int, cols: int, margin: int) -> list[Path]:
    gray = load_gray(img_path)
    h, w = gray.shape

    row_splits = [h * i // rows for i in range(1, rows)]
    col_splits = [w * i // cols for i in range(1, cols)]
    win = max(4, min(h, w) // 30)
    row_splits = refine_boundaries(energy_profile(gray, axis=1), row_splits, win)
    col_splits = refine_boundaries(energy_profile(gray, axis=0), col_splits, win)

    try:
        import cv2
        data = np.fromfile(str(img_path), dtype=np.uint8)
        img = cv2.imdecode(data, cv2.IMREAD_COLOR)
        write = lambda p, arr: cv2.imencode(".png", arr)[1].tofile(str(p))  # noqa: E731
    except ImportError:
        from PIL import Image
        img = np.asarray(Image.open(img_path).convert("RGB"))
        write = lambda p, arr: Image.fromarray(arr).save(p)  # noqa: E731

    out_dir.mkdir(parents=True, exist_ok=True)
    ys = [0] + row_splits + [h]
    xs = [0] + col_splits + [w]
    written: list[Path] = []
    for r in range(rows):
        for c in range(cols):
            y0, y1 = ys[r] + margin, ys[r + 1] - margin
            x0, x1 = xs[c] + margin, xs[c + 1] - margin
            if y1 <= y0 or x1 <= x0:
                sys.exit(f"格子 ({r},{c}) 尺寸异常，margin 过大或边界检测失败")
            tile = img[y0:y1, x0:x1]
            p = out_dir / f"r{r + 1}_c{c + 1}.png"
            write(p, tile)
            written.append(p)
    return written


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--out-dir", required=True, type=Path)
    ap.add_argument("--rows", type=int, default=3)
    ap.add_argument("--cols", type=int, default=3)
    ap.add_argument("--margin", type=int, default=2, help="每格边缘收缩像素，去掉格线残边")
    args = ap.parse_args()
    if not args.input.is_file():
        sys.exit(f"输入不存在: {args.input}")
    written = split_grid(args.input, args.out_dir, args.rows, args.cols, args.margin)
    for p in written:
        print(f"OK {p} ({p.stat().st_size // 1024} KB)")
    print(f"共 {len(written)} 格 -> {args.out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
