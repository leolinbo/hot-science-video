#!/usr/bin/env python3
"""CI 用：校验仓库内所有 JSON 文件可解析（排除 .git 与素材产物）。"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "node_modules", ".venv", "generated", "rejected", "tools", "spongebob"}
SKIP_SUFFIX = (".wav", ".mp3", ".mp4", ".srt")


def main() -> int:
    failed = 0
    total = 0
    for p in sorted(ROOT.rglob("*.json")):
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        total += 1
        try:
            json.loads(p.read_text(encoding="utf-8"))
        except Exception as exc:  # noqa: BLE001
            print(f"FAIL {p.relative_to(ROOT)}: {exc}")
            failed += 1
    print(f"JSON 校验: {total - failed}/{total} 通过")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
