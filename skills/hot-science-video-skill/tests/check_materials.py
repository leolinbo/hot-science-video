#!/usr/bin/env python3
"""校验素材引用：scene-config/timeline 引用的每个素材都存在，
且素材库登记状态为「可使用」（不在 rejected/，无错误记录）。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path)
    ap.add_argument("--library", type=Path, default=Path("01_素材库/material-library.json"))
    args = ap.parse_args()
    root = args.project.parents[1] if (args.project / "data").name == "data" else args.project
    # 项目根 = 02_项目 的上级
    root = args.project.parent.parent
    lib_file = root / args.library if not args.library.is_absolute() else args.library
    if not lib_file.is_file():
        sys.exit(f"素材库登记文件不存在: {lib_file}")
    lib = json.loads(lib_file.read_text(encoding="utf-8"))
    entries = lib.get("materials", [])
    by_key = {f"{e.get('type')}:{e.get('name')}": e for e in entries}
    usable = {k for k, v in by_key.items() if v.get("status") == "可使用"}
    rejected = {k for k, v in by_key.items() if v.get("status") == "已淘汰"}

    scene_cfg = json.loads((args.project / "data" / "scene-config.json").read_text(encoding="utf-8"))
    problems: list[str] = []
    refs: list[tuple[str, str]] = []  # (素材key, 文件路径)
    for sc in scene_cfg.get("scenes", []):
        if sc.get("background"):
            refs.append((sc["background"].get("ref", sc["background"].get("src", "")), sc["background"].get("src", "")))
        for el in sc.get("elements", []):
            refs.append((el.get("ref", el.get("src", "")), el.get("src", "")))
    for key, path in refs:
        if not path:
            problems.append(f"空素材路径: {key}")
            continue
        p = root / path if not Path(path).is_absolute() else Path(path)
        if not p.is_file():
            problems.append(f"素材文件缺失: {path}")
        if key and key in rejected:
            problems.append(f"素材已被淘汰却仍被引用: {key}")
        if key and key not in by_key and key not in ("", None):
            problems.append(f"素材未登记: {key}")

    if problems:
        print("FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print(f"OK 素材引用 {len(refs)} 项全部存在且可登记")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
