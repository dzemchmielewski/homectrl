import io
from pathlib import Path

import cairosvg
from PIL import Image, ImageChops

RENDER_SCALE = 4       # render at 4x for accurate bbox detection
OUTPUT_SIZE = (16, 16)
MIN_CROP = 20          # minimum crop dimension before resize

HERE = Path(__file__).parent


def output_name(svg_path: Path) -> Path:
    name = svg_path.name
    if name.endswith(".svg.1"):
        stem = name[: -len(".svg.1")]
        return svg_path.parent / (stem + "_1.png")
    return svg_path.parent / (svg_path.stem + ".png")


def convert(svg_path: Path) -> Path:
    png_bytes = cairosvg.svg2png(url=str(svg_path), scale=RENDER_SCALE)
    img = Image.open(io.BytesIO(png_bytes)).convert("RGBA")

    # Find tight bounding box of non-transparent pixels
    bbox = img.split()[3].getbbox()  # alpha channel bbox — ignores color
    if bbox is None:
        bbox = (0, 0, img.width, img.height)

    # Enforce minimum crop size, expanding symmetrically
    x0, y0, x1, y1 = bbox
    w, h = x1 - x0, y1 - y0
    if w < MIN_CROP:
        pad = (MIN_CROP - w) // 2
        x0 = max(0, x0 - pad)
        x1 = min(img.width, x1 + pad)
    if h < MIN_CROP:
        pad = (MIN_CROP - h) // 2
        y0 = max(0, y0 - pad)
        y1 = min(img.height, y1 + pad)

    img = img.crop((x0, y0, x1, y1))
    img = img.resize(OUTPUT_SIZE, Image.LANCZOS)

    # Flatten onto white background
    bg = Image.new("RGB", img.size, (255, 255, 255))
    bg.paste(img, mask=img.split()[3])

    # Mark any pixel that differs from pure white as black.
    # Simple grayscale threshold would lose bright-colored content (e.g. yellow sun).
    white = Image.new("RGB", img.size, (255, 255, 255))
    diff = ImageChops.difference(bg, white).convert("L")
    bw = diff.point(lambda x: 0 if x > 50 else 255).convert("1")

    out = output_name(svg_path)
    bw.save(out)
    return out


if __name__ == "__main__":
    svgs = sorted(HERE.glob("*.svg")) + sorted(HERE.glob("*.svg.1"))
    for svg in svgs:
        out = convert(svg)
        print(f"{svg.name} -> {out.name}")
