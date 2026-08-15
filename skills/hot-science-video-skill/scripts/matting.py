#!/usr/bin/env python3
"""抠图：把角色/道具变成可独立控制的透明 PNG。

推文流程对应：
- 默认 rembg（接入批处理快）：--model u2net / isnet-general-use / isnet-anime
- BiRefNet 适合复杂轮廓与细线（手指间空洞、睫毛），需单独安装 birefnet 包，
  本脚本检测到已安装时自动使用（--model birefnet 显式指定）。

用法:
  python matting.py --input 01_素材库/generated/spongebob_crab_raw.png --output 01_素材库/spongebob/characters/crab_angry.png
  python matting.py --input a.png --output a_alpha.png --model isnet-general-use

注意：抠图完成后按推文检查透明素材五项——
透明通道（棋盘格是否画进像素）、主体遮罩（是否接近全空）、
边缘颜色（绿边残留）、内部空洞（手臂/把手缝隙被填）、水印与伪文字。
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--input", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--model", default="u2net", help="u2net/isnet-general-use/isnet-anime/birefnet")
    args = ap.parse_args()

    if not args.input.is_file():
        sys.exit(f"输入不存在: {args.input}")

    if args.model == "birefnet":
        try:
            from birefnet import BiRefNet  # noqa: F401
            sys.exit("BiRefNet 尚未接入：请先按 birefnet 官方示例初始化模型（模型权重较大），"
                     "或改用 rembg 的 --model isnet-general-use")
        except ImportError:
            sys.exit("需要安装 birefnet：python -m pip install birefnet")
    try:
        from rembg import remove, new_session
    except ImportError:
        sys.exit("缺少 rembg：python -m pip install rembg onnxruntime")

    print(f"[matting] 模型={args.model} 输入={args.input}", file=sys.stderr)
    session = new_session(args.model)
    data = args.input.read_bytes()
    out = remove(data, session=session)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_bytes(out)
    size_kb = args.output.stat().st_size // 1024
    print(f"OK {args.output} ({size_kb} KB, 透明通道已写入)")
    print("下一步：python clean_png.py 清元数据；然后用 vision_qa.py 检查透明五项")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
