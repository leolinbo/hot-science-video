#!/usr/bin/env python3
"""APIMart gpt-4o 视觉审稿（推文「逐画面融合预览审稿」+「素材质量检查」的机器辅助）。

两种模式:
  单图逐张审:  python vision_qa.py --images qa/story-review/s01.png qa/story-review/s02.png \
                     --checklist "口播是否讲清一个完整意思；角色动作情绪是否符合剧情；..."
  多图对比:    python vision_qa.py --compare --images a.png b.png --question "哪个更像成片布局？"

默认 checklist 对应推文逐画面审核五项:
  1. 口播——当前句子有没有讲清一个完整意思
  2. 角色——人物、动作和情绪是否符合剧情
  3. 道具——当前对象能否准确解释知识点
  4. 构图——主体有没有挡脸、重叠或贴边
  5. 素材质量——透明边缘、水印和乱码是否干净

模型默认 gpt-4o（用户指定）；从项目根 .env 读 APIMART_API_KEY。
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("缺少 Pillow：python -m pip install pillow")

PROJECT_ROOT = Path(__file__).resolve().parents[3]
BASE_URL = "https://api.apimart.ai/v1/chat/completions"
MODEL = "gpt-4o"

DEFAULT_CHECKLIST = (
    "逐项回答以下检查，每项给出 通过/不通过 和一句话依据：\n"
    "1. 画面能否讲清当前知识点（不看字幕也能懂）\n"
    "2. 角色身份、动作、情绪是否与剧情一致\n"
    "3. 关键道具是否准确（如 账本≠合同）\n"
    "4. 构图：有无挡脸、重叠、贴边、字幕越界\n"
    "5. 素材质量：透明边缘/绿边、水印、乱码文字\n"
    "最后给一个总判定：APPROVE / REVISE（并说明要改哪里）"
)


def load_key() -> str:
    key = os.environ.get("APIMART_API_KEY", "")
    if key:
        return key
    env_file = PROJECT_ROOT / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("APIMART_API_KEY="):
                return line.split("=", 1)[1].strip()
    return ""


def _to_data_url(path: Path, max_side: int = 1280, quality: int = 85) -> str:
    img = Image.open(path)
    img.thumbnail((max_side, max_side))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality)
    return f"data:image/jpeg;base64,{base64.b64encode(buf.getvalue()).decode()}"


def ask(question: str, images: list[Path], model: str = MODEL) -> str:
    key = load_key()
    if not key:
        sys.exit("缺少 APIMART_API_KEY（环境变量或项目 .env）")
    content: list[dict] = [{"type": "text", "text": question}]
    for p in images:
        content.append({"type": "image_url", "image_url": {"url": _to_data_url(p)}})
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": content}],
        "max_tokens": 900,
        "stream": False,  # 必须显式 false，否则 APIMart 默认 SSE 流式
    }
    req = urllib.request.Request(
        BASE_URL,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            d = json.loads(r.read())
            return d["choices"][0]["message"]["content"]
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}: {e.read()[:300]}"
    except Exception as e:  # noqa: BLE001
        return f"ERR {type(e).__name__}: {e}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--images", nargs="+", type=Path, required=True)
    ap.add_argument("--checklist", default=DEFAULT_CHECKLIST)
    ap.add_argument("--question")
    ap.add_argument("--compare", action="store_true", help="多图一起发给模型对比")
    ap.add_argument("--model", default=MODEL)
    ap.add_argument("--json", action="store_true", help="逐图输出结构化结果")
    args = ap.parse_args()

    for p in args.images:
        if not p.is_file():
            sys.exit(f"图片不存在: {p}")

    if args.compare:
        print(ask(args.question or args.checklist, args.images, args.model))
        return 0

    results = []
    for p in args.images:
        print(f"--- {p} ---", file=sys.stderr)
        answer = ask(args.question or args.checklist, [p], args.model)
        if args.json:
            verdict = "APPROVE" if "APPROVE" in answer.upper() else "REVISE"
            results.append({"file": str(p), "verdict": verdict, "review": answer})
        else:
            print(answer)
    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
