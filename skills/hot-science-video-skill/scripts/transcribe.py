#!/usr/bin/env python3
"""转写脚本：faster-whisper 本地转写，输出句段 + 可选词级时间戳。

按推文流程：第一轮只做校对——把声音里确实存在的内容还原准确，
不直接让模型改稿（改稿是后面 Hermes 写故事时的动作）。

用法:
  # 参考视频转写（词级时间，供结构拆解）
  python transcribe.py --audio ref.mp4 --output-json data/reference-transcript.json --output-txt ref.txt --output-srt ref.srt --word-level

  # 配音音频词对齐（TTS 只给句段时间时，用它补词级高亮）
  python transcribe.py --audio audio/voice.wav --word-level --output-json audio/voice-words.json
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--audio", required=True, type=Path, help="参考视频或配音音频")
    ap.add_argument("--model", default="small", help="faster-whisper 模型: tiny/base/small/medium/large-v3")
    ap.add_argument("--language", default="zh", help="语言代码（None = 自动检测）")
    ap.add_argument("--device", default="auto", help="auto/cpu/cuda")
    ap.add_argument("--compute-type", default="int8", help="int8/float16/float32")
    ap.add_argument("--output-json", type=Path)
    ap.add_argument("--output-txt", type=Path)
    ap.add_argument("--output-srt", type=Path)
    ap.add_argument("--word-level", action="store_true", help="输出词级时间（字幕高亮/强制对齐用）")
    args = ap.parse_args()

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("缺少 faster-whisper：python -m pip install faster-whisper")

    print(f"[transcribe] 模型={args.model} device={args.device} 音频={args.audio}", file=sys.stderr)
    model = WhisperModel(args.model, device=args.device, compute_type=args.compute_type)
    segments_iter, info = model.transcribe(
        str(args.audio),
        language=args.language or None,
        word_timestamps=args.word_level,
        vad_filter=True,
        beam_size=5,
    )
    result = {
        "audio": str(args.audio),
        "language": info.language,
        "duration": round(info.duration, 3),
        "segments": [],
    }
    for seg in segments_iter:
        item = {
            "id": len(result["segments"]),
            "start": round(seg.start, 3),
            "end": round(seg.end, 3),
            "text": seg.text.strip(),
        }
        if args.word_level:
            item["words"] = [
                {"word": w.word, "start": round(w.start, 3), "end": round(w.end, 3)}
                for w in (seg.words or [])
            ]
        result["segments"].append(item)

    if args.output_json:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        args.output_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.output_txt:
        # 校对稿：只还原声音里确实存在的内容
        args.output_txt.parent.mkdir(parents=True, exist_ok=True)
        args.output_txt.write_text(
            "\n".join(s["text"] for s in result["segments"]) + "\n", encoding="utf-8")
    if args.output_srt:
        args.output_srt.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        for s in result["segments"]:
            lines += [str(s["id"] + 1), f"{srt_time(s['start'])} --> {srt_time(s['end'])}", s["text"], ""]
        args.output_srt.write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
