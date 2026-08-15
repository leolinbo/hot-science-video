#!/usr/bin/env python3
"""同步素材库到 Remotion public/assets（渲染用，ASCII 路径）。

背景：Remotion 渲染时会把 public/ 复制进临时目录，junction/符号链接内容
不被复制（实测素材库 junction 在服务器上为空 → 全部 404）。因此把正式素材
物理复制到 remotion/public/assets/，Scene.tsx 的 toUrl 将 "01_素材库/..." 
映射为 "/assets/..."（浏览器/服务器对 ASCII 路径零问题）。

用法（素材库更新后跑一次）:
  ./py skills/hot-science-video-skill/scripts/sync_assets.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
LIB = ROOT / "01_素材库"
PUBLIC_ASSETS = ROOT / "skills" / "hot-science-video-skill" / "remotion" / "public" / "assets"


def main() -> int:
    lib_file = LIB / "material-library.json"
    if not lib_file.is_file():
        sys.exit(f"缺少素材登记表: {lib_file}")
    import json
    lib = json.loads(lib_file.read_text(encoding="utf-8"))
    entries = [m for m in lib.get("materials", []) if m.get("status") == "可使用"]
    if not entries:
        sys.exit("素材库没有「可使用」素材")

    # 清旧镜像（保留 .gitkeep）
    if PUBLIC_ASSETS.is_dir():
        for p in PUBLIC_ASSETS.iterdir():
            if p.name != ".gitkeep":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    PUBLIC_ASSETS.mkdir(parents=True, exist_ok=True)

    copied = 0
    missing = []
    for m in entries:
        rel = m["file"]  # 如 spongebob/characters/spongebob_look_up.png（ASCII）
        src = LIB / rel
        if not src.is_file():
            missing.append(rel)
            continue
        dst = PUBLIC_ASSETS / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        copied += 1
    print(f"同步完成: {copied}/{len(entries)} 张 -> {PUBLIC_ASSETS}")
    if missing:
        print("缺失:", missing)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
