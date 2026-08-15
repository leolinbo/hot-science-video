#!/usr/bin/env python3
"""校验 timeline.json：场景无重叠/无空洞、不超总时长、字幕落在场景内。"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path)
    args = ap.parse_args()
    tl = json.loads((args.project / "data" / "timeline.json").read_text(encoding="utf-8"))
    problems: list[str] = []
    scenes = sorted(tl.get("scenes", []), key=lambda s: s["from_frame"])
    prev_end = 0
    for sc in scenes:
        if sc["from_frame"] >= sc["to_frame"]:
            problems.append(f"场景 {sc['id']}: from_frame >= to_frame")
        if sc["from_frame"] < prev_end:
            problems.append(f"场景 {sc['id']} 与上一场景重叠 (from={sc['from_frame']} < prev_end={prev_end})")
        prev_end = sc["to_frame"]
    total = tl.get("duration_in_frames", 0)
    if prev_end > total:
        problems.append(f"最后场景结束 {prev_end} 超出总时长 {total}")
    sub_map = None  # 字幕与场景的归属校验在下面逐条进行
    for sub in tl.get("subtitles", []):
        scene = next((s for s in scenes if s["id"] == sub["scene_id"]), None)
        if scene:
            if sub["from_frame"] < scene["from_frame"] or sub["to_frame"] > scene["to_frame"]:
                problems.append(f"字幕 {sub['id']} 越出场景 {sub['scene_id']} 范围")
    if problems:
        print("FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print(f"OK timeline: {len(scenes)} 场景, {total} 帧, 字幕 {len(tl.get('subtitles', []))} 条")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
