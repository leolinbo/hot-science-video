#!/usr/bin/env python3
"""派生 timeline.json（单一信息源铁律的落地）。

推文文件生成方向（只改源文件，其余全部派生）:
  reference-analysis.json → project-plan.json → 故事脚本.md + story-review/
  → voice.mp3 + voice-alignment.json → scene-config.json → timeline.json → final-frames/ + deliverables/

本脚本完成最后一跳: scene-config.json + voice-alignment.json → timeline.json。
scene-config 只描述"场景里有什么"（无时间），声音决定一切时间：
  - 字幕: 每句旁白一条，start/end 取句段时间（可选词级高亮）
  - 场景: 起止 = 其 narration_ids 覆盖的句子时间范围
  - 元素: 进入 = 场景起点(+enter_delay)，退出 = 场景终点(-exit_lead)

用法:
  python build_timeline.py --project ../../02_项目/C005_什么是洗钱 --fps 30

校验依赖（tests/check_timeline.py 会再查一遍一致性）。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def load(p: Path, what: str) -> dict | list:
    if not p.is_file():
        sys.exit(f"缺少 {what}: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", required=True, type=Path, help="项目目录（含 data/ scene-config.json 等）")
    ap.add_argument("--fps", type=float, default=30.0)
    ap.add_argument("--enter-delay", type=float, default=0.25, help="元素进入相对场景起点的秒数")
    ap.add_argument("--exit-lead", type=float, default=0.25, help="元素退出相对场景终点的提前秒数")
    args = ap.parse_args()

    proj = args.project.resolve()
    data_dir = proj / "data"
    audio_dir = proj / "audio"
    scene_config = load(data_dir / "scene-config.json", "scene-config.json")
    narration_by_scene = load(data_dir / ".." / "script" / "narration-by-scene.json", "narration-by-scene.json") if (proj / "script" / "narration-by-scene.json").is_file() else None
    alignment = load(audio_dir / "voice-alignment.json", "voice-alignment.json")

    # 全局句子顺序（narration-by-scene.json 展开）
    global_sentences: list[dict] = []
    if isinstance(narration_by_scene, dict) and "scenes" in narration_by_scene:
        for sc in narration_by_scene["scenes"]:
            global_sentences.extend(sc.get("sentences", []))
    else:
        global_sentences = narration_by_scene or []

    # voice-alignment.segments 顺序对应 TTS 输入分句顺序 = 全局句子顺序
    segments = alignment.get("segments", [])
    if global_sentences and len(segments) != len(global_sentences):
        sys.exit(
            f"句子数量不一致: narration={len(global_sentences)} 条 vs "
            f"voice-alignment={len(segments)} 条 —— 先重新生成配音或对齐"
        )

    sentence_time: dict[str, dict] = {}
    for i, seg in enumerate(segments):
        sid = f"n{i + 1}"
        if global_sentences:
            sid = global_sentences[i].get("id", f"n{i + 1}")
        sentence_time[sid] = {"start": seg["start"], "end": seg["end"], "text": seg.get("text", "")}

    fps = float(args.fps)
    scenes_out = []
    subtitles_out = []
    for sc in scene_config.get("scenes", []):
        nids = sc.get("narration_ids") or [f"n{i+1}" for i in range(len(scene_config.get("scenes", [])))]
        times = [sentence_time[nid] for nid in nids if nid in sentence_time]
        if not times:
            sys.exit(f"场景 {sc.get('id')} 的 narration_ids {nids} 找不到对应句段时间")
        start_s = min(t["start"] for t in times)
        end_s = max(t["end"] for t in times)
        from_frame = int(start_s * fps)
        to_frame = max(from_frame + 1, int(end_s * fps))
        elements = []
        for el in sc.get("elements", []):
            elements.append({
                "id": el.get("id"),
                "src": el.get("src"),
                "type": el.get("type", "prop"),
                "layer": el.get("layer", 2),
                "x": el.get("x"), "y": el.get("y"),
                "width": el.get("width"), "height": el.get("height"),
                "enter": el.get("enter", "left"),
                "exit": el.get("exit", "fade"),
                "float": el.get("float", False),
                "in_frame": from_frame + int(args.enter_delay * fps),
                "out_frame": max(from_frame + 1, to_frame - int(args.exit_lead * fps)),
            })
        for nid in nids:
            if nid in sentence_time:
                st = sentence_time[nid]
                subtitles_out.append({
                    "id": nid,
                    "scene_id": sc.get("id"),
                    "text": st["text"],
                    "from_frame": int(st["start"] * fps),
                    "to_frame": max(int(st["start"] * fps) + 1, int(st["end"] * fps)),
                })
        scenes_out.append({
            "id": sc.get("id"),
            "from_frame": from_frame,
            "to_frame": to_frame,
            "background": sc.get("background"),
            "elements": elements,
        })

    # 场景无缝衔接：句间有 180ms 停顿（TTS join pause），场景按语音结束会留黑屏间隙。
    # 每个场景延伸到下一场景起点（画面保持，字幕仍跟随语音），最后场景到全片末尾。
    for i in range(len(scenes_out) - 1):
        next_from = scenes_out[i + 1]["from_frame"]
        if scenes_out[i]["to_frame"] < next_from:
            scenes_out[i]["to_frame"] = next_from
        # 元素 out_frame 也随场景延伸（避免提前消失留空）
        for el in scenes_out[i]["elements"]:
            if el["out_frame"] <= scenes_out[i]["from_frame"]:
                el["out_frame"] = scenes_out[i]["to_frame"] - 1

    duration = max((s["to_frame"] for s in scenes_out), default=1)
    timeline = {
        "fps": fps,
        "width": scene_config.get("width", 1920),
        "height": scene_config.get("height", 1080),
        "duration_in_frames": duration,
        "root_dir": str(proj.parents[1]),  # 项目根：02_项目 的上级
        "scenes": scenes_out,
        "subtitles": subtitles_out,
    }
    out = data_dir / "timeline.json"
    out.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    # 渲染用包装版（Remotion --props 直接作为组件 props，需 {"timeline": {...}}）
    props_out = data_dir / "timeline.props.json"
    props_out.write_text(json.dumps({"timeline": timeline}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"OK {out}")
    print(f"OK {props_out} (渲染用 --props)")
    print(json.dumps(timeline, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
