#!/usr/bin/env python3
"""透明 PNG 清元数据（保留 alpha 通道）。

与 strip_metadata.py 的区别：strip_metadata 会把 RGBA 压成 RGB（用于背景/成品图），
抠图产物必须保留透明通道，这里只重编码 PNG 去掉 tEXt/iCCP 等元数据块。

用法:
  python clean_png.py in.png [out.png]     # 默认写 in_clean.png
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image


def clean(path: str, out_path: str | None = None) -> Path:
    p = Path(path)
    img = Image.open(p)
    img.load()
    if img.mode not in ("RGBA", "LA", "P"):
        # 非透明图直接走 strip_metadata.py 的 RGB 逻辑
        from PIL import ImageOps
        img = ImageOps.exif_transpose(img)
        if img.mode in ("RGBA", "LA", "P"):
            img = img.convert("RGB")
    out = Path(out_path) if out_path else p.with_name(p.stem + "_clean.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    # PNG 重编码不带 tEXt/iCCP；RGBA 模式完整保留 alpha
    img.save(out, "PNG", optimize=True)
    reopened = Image.open(out)
    info = reopened.info
    print(f"OK {out} ({out.stat().st_size // 1024} KB, mode={img.mode})")
    print("remaining metadata keys:", sorted(info.keys()) if info else "none")
    return out


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    clean(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
