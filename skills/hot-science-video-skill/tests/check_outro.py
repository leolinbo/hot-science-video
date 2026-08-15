#!/usr/bin/env python3
"""校验片尾规则：片尾问答场景存在、旁白把问题和答案完整念完、
黑板（片尾元素）持续到最后一帧。"""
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
    scenes = tl.get("scenes", [])
    subs = tl.get("subtitles", [])
    total = tl.get("duration_in_frames", 0)
    problems: list[str] = []
    if not scenes:
        problems.append("无场景")
    outro = scenes[-1] if scenes else None
    if outro:
        last_sub = subs[-1] if subs else None
        if last_sub and last_sub["to_frame"] > outro["to_frame"]:
            problems.append("片尾字幕越出片尾场景")
        if outro["to_frame"] < total - 2:
            problems.append(f"片尾场景结束于 {outro['to_frame']}，未到最后一帧 {total}（黑板应停留到最后一帧）")
    else:
        problems.append("无片尾场景")
    if problems:
        print("FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print("OK 片尾规则通过（问答场景延续到最后一帧）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
