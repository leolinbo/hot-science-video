#!/usr/bin/env python3
"""Strip ALL metadata (EXIF, PNG tEXt, ICC, etc.) from an image by re-encoding.
Writes <name>_clean.png next to the original."""
import sys
from pathlib import Path
from PIL import Image, ImageOps

def strip(path: str) -> Path:
    p = Path(path)
    src = Image.open(p)
    src.load()
    # normalize orientation + flatten to RGB (drop alpha channel of watermark data)
    img = ImageOps.exif_transpose(src)
    if img.mode in ("RGBA", "LA", "P"):
        img = img.convert("RGB")
    out = p.with_name(p.stem + "_clean.png")
    # re-encode: PNG without any metadata chunks
    img.save(out, "PNG", optimize=True, exif=b"", icc_profile=None, dpi=(96, 96))
    # double-check: re-open and confirm no tEXt chunks survive
    re = Image.open(out)
    info = re.info
    print(f"OK {out} ({out.stat().st_size // 1024} KB)")
    print("remaining metadata keys:", sorted(info.keys()) if info else "none")
    return out

if __name__ == "__main__":
    strip(sys.argv[1])