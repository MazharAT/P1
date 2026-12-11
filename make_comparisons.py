from pathlib import Path
from PIL import Image, ImageDraw
from lsb_encode import encode_rate


def make_comparison_pair(
    cover: Image.Image,
    stego: Image.Image,
    out_full: Path,
    out_zoom: Path,
    crop_box: tuple[int, int, int, int] = (0, 0, 80, 80),
    zoom_scale: int = 5,
) -> None:
    w, h = cover.size
    gap = 12

    # 1. Full side-by-side image (Left = Cover, Right = Stego)
    full_canvas = Image.new("RGB", (w * 2 + gap, h), color=(30, 30, 30))
    full_canvas.paste(cover, (0, 0))
    full_canvas.paste(stego, (w + gap, 0))
    full_canvas.save(out_full, "PNG")

    # 2. Zoomed-in crop comparison
    x0, y0, x1, y1 = crop_box
    crop_w, crop_h = x1 - x0, y1 - y0
    zoom_w, zoom_h = crop_w * zoom_scale, crop_h * zoom_scale

    c_zoom = cover.crop(crop_box).resize((zoom_w, zoom_h), Image.Resampling.NEAREST)
    s_zoom = stego.crop(crop_box).resize((zoom_w, zoom_h), Image.Resampling.NEAREST)

    zoom_canvas = Image.new("RGB", (zoom_w * 2 + gap, zoom_h), color=(30, 30, 30))
    zoom_canvas.paste(c_zoom, (0, 0))
    zoom_canvas.paste(s_zoom, (zoom_w + gap, 0))

    draw = ImageDraw.Draw(zoom_canvas)
    draw.rectangle([0, 0, zoom_w - 1, zoom_h - 1], outline=(255, 255, 255), width=1)
    draw.rectangle(
        [zoom_w + gap, 0, zoom_w * 2 + gap - 1, zoom_h - 1],
        outline=(255, 255, 255),
        width=1,
    )
    zoom_canvas.save(out_zoom, "PNG")


def run_all(
    cover_path: str = "mitbillede.png",
    out_dir: str = "comparison_out",
    rates: list[float] | None = None,
    seed: int = 42,
    crop_box: tuple[int, int, int, int] = (0, 0, 80, 80),
    zoom_scale: int = 5,
) -> None:
    if rates is None:
        rates = [0.0, 0.05, 0.10, 0.25, 0.50, 0.75, 1.0]

    cover_file = Path(cover_path)
    if not cover_file.exists():
        cover_file = Path("test_cover.png")
        Image.new("RGB", (120, 120), color=(120, 150, 180)).save(cover_file, "PNG")
        print(f"Created fallback image: {cover_file}")

    dest = Path(out_dir)
    dest.mkdir(exist_ok=True)

    cover_img = Image.open(cover_file).convert("RGB")

    for r in rates:
        pct = int(round(r * 100))
        stego_path = dest / f"stego_{pct}.png"
        full_path = dest / f"compare_{pct}.png"
        zoom_path = dest / f"compare_{pct}_zoom.png"

        stats = encode_rate(str(cover_file), str(stego_path), rate=r, seed=seed)
        stego_img = Image.open(stego_path).convert("RGB")

        make_comparison_pair(
            cover=cover_img,
            stego=stego_img,
            out_full=full_path,
            out_zoom=zoom_path,
            crop_box=crop_box,
            zoom_scale=zoom_scale,
        )
        print(f"Rate {pct:3d}% -> saved {full_path.name} & {zoom_path.name} (changed={stats['changed_bits']})")

    print(f"Done! All files saved in '{dest.resolve()}'.")


if __name__ == "__main__":
    run_all()