#!/usr/bin/env python3
"""图片超分（1k → 2k/4k）：封装 ncnn-vulkan 工具。

选型（GitHub 调研 2026-08）：
- realcugan-ncnn-vulkan：卡通向锐化，适合海绵宝宝等角色/道具素材（默认）
- waifu2x-ncnn-vulkan：通用动漫放大 + 降噪（兜底，--engine waifu2x）
- realesrgan-ncnn-vulkan：真实感向，背景图可选（--engine realesrgan，需自行下载）

用法:
  # 单图 2x（1024→2048，视频 1920 素材够用）
  ./py skills/hot-science-video-skill/scripts/upscale.py --input a.png --output a_2x.png
  # 批量目录 4x（角色库整批放大）
  ./py skills/hot-science-video-skill/scripts/upscale.py --dir 01_素材库/generated/split --scale 4
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TOOLS = ROOT / "tools"

BINS = {
    "realcugan": TOOLS / "realcugan-ncnn-vulkan-20220728-windows" / "realcugan-ncnn-vulkan.exe",
    "waifu2x": TOOLS / "waifu2x-ncnn-vulkan-20250915-windows" / "waifu2x-ncnn-vulkan.exe",
}


def run_one(engine: str, src: Path, dst: Path, scale: int, denoise: int, model: str) -> None:
    bin_path = BINS[engine]
    if not bin_path.is_file():
        sys.exit(f"缺少引擎: {bin_path}\n请先下载 {engine} 到 tools/（见 SKILL.md）")
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [str(bin_path), "-i", str(src), "-o", str(dst), "-s", str(scale)]
    if engine == "realcugan":
        cmd += ["-m", str(bin_path.parent / f"models-{model}")]
    else:  # waifu2x
        cmd += ["-n", str(denoise)]
    print(f"[upscale] {' '.join(cmd)}")
    # ncnn 工具 stderr 是 GBK（中文 Windows 控制台）→ errors=replace 防解码崩溃
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    if r.returncode != 0 or not dst.is_file():
        sys.exit(f"超分失败（{engine}）: {r.stderr[-400:] if r.stderr else r.stdout[-400:]}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="单张图片")
    src.add_argument("--dir", type=Path, help="批量目录（处理其中所有 .png/.jpg/.jpeg）")
    ap.add_argument("--output", type=Path, help="单图输出路径（默认 <name>_<scale>x.png）")
    ap.add_argument("--scale", type=int, default=2, choices=[2, 3, 4])
    ap.add_argument("--engine", default="realcugan", choices=["realcugan", "waifu2x"])
    ap.add_argument("--model", default="se", choices=["se", "pro"], help="realcugan 模型：se 轻量快 / pro 高质量")
    ap.add_argument("--denoise", type=int, default=3, help="waifu2x 降噪等级 0-3")
    ap.add_argument("--suffix", default="_up", help="批量输出后缀")
    args = ap.parse_args()

    if args.input:
        if not args.input.is_file():
            sys.exit(f"输入不存在: {args.input}")
        out = args.output or args.input.with_name(args.input.stem + f"_{args.scale}x.png")
        run_one(args.engine, args.input, out, args.scale, args.denoise, args.model)
        print(f"OK {out} ({out.stat().st_size // 1024} KB)")
        return 0

    if not args.dir.is_dir():
        sys.exit(f"目录不存在: {args.dir}")
    exts = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
    files = sorted(p for p in args.dir.iterdir() if p.suffix.lower() in exts)
    if not files:
        sys.exit(f"目录里没有图片: {args.dir}")
    ok = 0
    for f in files:
        out = f.with_name(f.stem + args.suffix + f.suffix)
        run_one(args.engine, f, out, args.scale, args.denoise, args.model)
        ok += 1
        print(f"OK {out}")
    print(f"批量完成 {ok}/{len(files)} -> {args.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
