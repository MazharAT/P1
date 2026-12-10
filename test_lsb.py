from pathlib import Path
from PIL import Image
import lsb_encode

def run_tests() -> None:
    tmp_dir = Path("test_tmp")
    tmp_dir.mkdir(exist_ok=True)

    # Create a 20x20 RGB image (400 pixels = 1200 LSB bits = 150 bytes total)
    # 4-byte header leaves 146 bytes max payload.
    cover_path = tmp_dir / "cover_20x20.png"
    Image.new("RGB", (20, 20), color=(120, 150, 180)).save(cover_path, "PNG")

    # 1. UTF-8 characters (Danish letters + emoji)
    utf8_msg = "Hvor er mit chalk? ÆØÅ æøå 🔐"
    stego_utf8 = tmp_dir / "stego_utf8.png"
    lsb_encode.encode(str(cover_path), utf8_msg, str(stego_utf8))
    assert lsb_encode.decode(str(stego_utf8)) == utf8_msg

    # 2. Null bytes inside payload (would break a 16-zero stop marker)
    null_msg = "A\x00\x00B"
    stego_null = tmp_dir / "stego_null.png"
    lsb_encode.encode(str(cover_path), null_msg, str(stego_null))
    assert lsb_encode.decode(str(stego_null)) == null_msg

    # 3. Exact max capacity (146 ASCII chars = 146 bytes + 4-byte header = 150 bytes)
    max_msg = "x" * 146
    stego_max = tmp_dir / "stego_max.png"
    lsb_encode.encode(str(cover_path), max_msg, str(stego_max))
    assert lsb_encode.decode(str(stego_max)) == max_msg

    # 4. Oversize message (147 bytes + 4-byte header = 151 bytes > capacity)
    too_big_msg = "x" * 147
    stego_big = tmp_dir / "stego_big.png"
    try:
        lsb_encode.encode(str(cover_path), too_big_msg, str(stego_big))
        raise AssertionError("Expected ValueError for oversize message")
    except ValueError:
        pass

    print("All tests passed!")

if __name__ == "__main__":
    run_tests()