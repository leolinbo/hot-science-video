#!/usr/bin/env python3
"""CI 用：build_timeline 端到端冒烟测试（临时项目 → 时间轴派生 → 断言）。

不依赖任何第三方库，纯标准库。构造最小项目：
- scene-config.json：2 个场景 × 1 句
- narration-by-scene.json：2 句
- voice-alignment.json：2 段（句级时间）
→ build_timeline 应产出 timeline.json（场景无缝、字幕 2 条）。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "skills" / "hot-science-video-skill" / "scripts" / "build_timeline.py"


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="hsv-smoke-") as td:
        proj = Path(td)
        (proj / "data").mkdir()
        (proj / "script").mkdir()
        (proj / "audio").mkdir()

        (proj / "data" / "scene-config.json").write_text(json.dumps({
            "width": 1920, "height": 1080, "scenes": [
                {"id": "s01", "narration_ids": ["n1"], "background": None, "elements": [
                    {"id": "e1", "src": "example/a.png", "type": "prop", "layer": 2,
                     "x": 100, "y": 100, "width": 200, "height": 200}]},
                {"id": "s02", "narration_ids": ["n2"], "background": None, "elements": []},
            ]}, ensure_ascii=False), encoding="utf-8")
        (proj / "script" / "narration-by-scene.json").write_text(json.dumps({
            "scenes": [
                {"scene_id": "s01", "sentences": [{"id": "n1", "text": "第一句。"}]},
                {"scene_id": "s02", "sentences": [{"id": "n2", "text": "第二句。"}]},
            ]}, ensure_ascii=False), encoding="utf-8")
        (proj / "audio" / "voice-alignment.json").write_text(json.dumps({
            "segments": [
                {"id": "n1", "text": "第一句。", "start": 0.0, "end": 2.0},
                {"id": "n2", "text": "第二句。", "start": 2.3, "end": 4.0},
            ]}, ensure_ascii=False), encoding="utf-8")

        r = subprocess.run([sys.executable, str(BUILD), "--project", str(proj), "--fps", "30"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        if r.returncode != 0:
            print("build_timeline 失败:", r.stderr[-500:])
            return 1

        tl = json.loads((proj / "data" / "timeline.json").read_text(encoding="utf-8"))
        scenes = tl["scenes"]
        subs = tl["subtitles"]

        assert len(scenes) == 2, f"场景数 {len(scenes)}"
        assert scenes[0]["to_frame"] == scenes[1]["from_frame"], "场景未无缝衔接"
        assert scenes[1]["to_frame"] == tl["duration_in_frames"], "末场景未覆盖 duration"
        assert len(subs) == 2 and subs[0]["text"] == "第一句。", "字幕错误"
        assert scenes[0]["elements"][0]["out_frame"] > scenes[0]["from_frame"], "元素提前消失"
        assert (proj / "data" / "timeline.props.json").is_file(), "props 包装版缺失"
        print("冒烟测试通过: 场景无缝、字幕 2 条、props 版生成")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
