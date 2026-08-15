#!/usr/bin/env python3
"""成片技术质检：ffprobe 规格 + ffmpeg 抽帧 + OpenCV 黑帧检测。

对应推文「渲染成功以后再做四遍检查」中的第一、二遍（文件+画面）：
  文件:  分辨率/帧率/编码/音轨/总时长        -> ffprobe
  画面:  黑帧/末帧状态/关键帧抽取           -> ffmpeg + OpenCV
语义审片（逐句口播对照）由 vision_qa.py + semantic-alignment-report 完成。

用法:
  python qa_video.py --video out/video.mp4 --out-dir ../../02_项目/C005_什么是洗钱/qa/final-frames \
      --extract-every 2
输出: <video 同目录>/qa-report.json + 终端摘要
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

EXPECTED = {"1920x1080": True, "1280x720": True, "1080x1920": True, "720x1280": True}


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def probe(video: Path) -> dict:
    r = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(video)])
    if r.returncode != 0:
        sys.exit(f"ffprobe 失败: {r.stderr}")
    return json.loads(r.stdout)


def black_frame_scan(video: Path, step: int = 1) -> list[float]:
    """OpenCV 逐帧（隔 step 帧）亮度扫描，返回黑帧时间点列表。"""
    try:
        import cv2
    except ImportError:
        print("(OpenCV 未安装，跳过黑帧检测：python -m pip install opencv-python)", file=sys.stderr)
        return []
    cap = cv2.VideoCapture(str(video))
    if not cap.isOpened():
        sys.exit("OpenCV 打不开视频")
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    black: list[float] = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        if idx % step == 0:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            mean = float(gray.mean())
            std = float(gray.std())
            if mean < 6.0 and std < 8.0:  # 近纯黑且无内容
                black.append(round(idx / fps, 2))
        idx += 1
    cap.release()
    return black


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--video", required=True, type=Path)
    ap.add_argument("--out-dir", type=Path, help="抽帧输出目录（默认 video 同目录 final-frames/）")
    ap.add_argument("--extract-every", type=float, default=0.0, help="每 N 秒抽一帧（0=不抽）")
    ap.add_argument("--black-step", type=int, default=1)
    args = ap.parse_args()

    video = args.video
    if not video.is_file():
        sys.exit(f"视频不存在: {video}")
    out_dir = args.out_dir or video.parent / "final-frames"
    out_dir.mkdir(parents=True, exist_ok=True)

    info = probe(video)
    streams = info.get("streams", [])
    vstream = next((s for s in streams if s.get("codec_type") == "video"), None)
    astream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not vstream:
        sys.exit("没有视频流")

    duration = float(info.get("format", {}).get("duration", 0) or 0)
    fps = vstream.get("r_frame_rate", "30/1")
    try:
        num, den = fps.split("/")
        fps_val = round(int(num) / int(den), 3)
    except Exception:  # noqa: BLE001
        fps_val = 0.0
    report = {
        "file": str(video),
        "format": info.get("format", {}).get("format_name"),
        "resolution": f"{vstream.get('width')}x{vstream.get('height')}",
        "fps": fps_val,
        "video_codec": vstream.get("codec_name"),
        "pixel_format": vstream.get("pix_fmt"),
        "has_audio": astream is not None,
        "audio_codec": astream.get("codec_name") if astream else None,
        "duration_seconds": round(duration, 3),
        "duration_ok": abs(duration) > 0,
        "issues": [],
    }
    if report["resolution"] not in EXPECTED:
        report["issues"].append(f"分辨率 {report['resolution']} 不在预期清单 {sorted(EXPECTED)}")
    if astream is None:
        report["issues"].append("缺少音轨")
    if fps_val <= 0:
        report["issues"].append("帧率解析失败")

    # 抽帧（关键帧 → qa/final-frames/）
    if args.extract_every > 0:
        r = run(["ffmpeg", "-y", "-i", str(video),
                 "-vf", f"fps=1/{args.extract_every}",
                 str(out_dir / "frame_%04d.jpg")])
        if r.returncode != 0:
            report["issues"].append(f"抽帧失败: {r.stderr[:200]}")
        else:
            report["frames_extracted"] = len(list(out_dir.glob("frame_*.jpg")))

    # 末帧状态
    r = run(["ffmpeg", "-y", "-sseof", "-0.1", "-i", str(video),
             "-frames:v", "1", str(out_dir / "last_frame.jpg")])
    report["last_frame_saved"] = r.returncode == 0

    # 黑帧
    black = black_frame_scan(video, step=args.black_step)
    if black:
        # 合并连续区间
        zones = []
        start = prev = black[0]
        for t in black[1:]:
            if t - prev <= 1.0:
                prev = t
            else:
                zones.append((start, prev))
                start = prev = t
        zones.append((start, prev))
        report["black_frame_zones_seconds"] = zones
        report["issues"].append(f"检测到黑帧区间: {zones}")

    report_path = video.parent / "qa-report.json"
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["issues"]:
        print("\n⚠️ 发现异常项：")
        for i in report["issues"]:
            print("  -", i)
    else:
        print("\n✅ 文件规格检查通过")
    return 1 if report["issues"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
