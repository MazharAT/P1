from pathlib import Path
from PIL import Image
from lsb_encode import encode_rate

cover = Path("mitbillede.png")
if not cover.exists():
    cover = Path("test_cover.png")
    Image.new("RGB", (100, 100), color=(120, 150, 180)).save(cover, "PNG")
    print(f"Created fallback image: {cover}")

out_dir = Path("test_rates")
out_dir.mkdir(exist_ok=True)

for rate in [0.0, 0.25, 0.5, 1.0]:
    out_file = out_dir / f"stego_{int(rate * 100)}.png"
    stats = encode_rate(str(cover), str(out_file), rate=rate, seed=42)
    assert out_file.exists(), f"Missing output file: {out_file}"

    with Image.open(out_file) as im:
        assert im.format == "PNG"
        assert im.mode == "RGB"
        assert im.size == Image.open(cover).convert("RGB").size

    print(f"rate={rate:.2f} -> {stats}")

print("Verification passed!")