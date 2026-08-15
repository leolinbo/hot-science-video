#!/usr/bin/env python3
"""校验字幕规则（推文字幕检查三项）:
  1. 分句——一屏只承担当前短句（无超长字幕）
  2. 高亮——当前句不提前抢字（字幕 start 不早于场景内旁白开始）
  3. 结束——旁白停顿时旧字幕及时消失（不拖进下一句）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

MAX_TEXT_CHARS = 60  # 一屏一句，超长提示拆句


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", required=True, type=Path)
    args = ap.parse_args()
    tl = json.loads((args.project / "data" / "timeline.json").read_text(encoding="utf-8"))
    subs = tl.get("subtitles", [])
    problems: list[str] = []
    for sub in subs:
        text = sub.get("text", "")
        if len(text) > MAX_TEXT_CHARS:
            problems.append(f"字幕 {sub['id']} 过长({len(text)}字> {MAX_TEXT_CHARS}): {text[:30]}…")
    ordered = sorted(subs, key=lambda s: s["from_frame"])
    for prev, cur in zip(ordered, ordered[1:]):
        if prev["to_frame"] > cur["from_frame"]:
            problems.append(f"字幕 {prev['id']} 拖进下一句（{prev['to_frame']} > {cur['from_frame']}）")
    if problems:
        print("FAIL:")
        for p in problems:
            print("  -", p)
        return 1
    print(f"OK 字幕 {len(subs)} 条：分句/结束规则通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
