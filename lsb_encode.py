import random
from PIL import Image
from pathlib import Path

HEADER_BITS = 32


def bytes_til_bits(data: bytes) -> list[int]:
    bits = []
    for byte in data:
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)
    return bits


def bits_til_bytes(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte_bits = bits[i : i + 8]
        if len(byte_bits) < 8:
            break
        vaerdi = 0
        for b in byte_bits:
            vaerdi = (vaerdi << 1) | b
        out.append(vaerdi)
    return bytes(out)


def encode_rate(
    sti_ind: str,
    sti_ud: str,
    rate: float,
    seed: int | None = 42,
) -> dict:
    """
    Embeds pseudo-random bits into a user-selected fraction (`rate` in [0.0, 1.0])
    of the image's total RGB LSB capacity.
    """
    if not (0.0 <= rate <= 1.0):
        raise ValueError("rate skal ligge mellem 0.0 og 1.0")

    img = Image.open(sti_ind).convert("RGB")
    pixels = list(img.getdata())

    max_bits = len(pixels) * 3
    target_bits = int(round(max_bits * rate))

    rng = random.Random(seed)
    bits = [rng.randint(0, 1) for _ in range(target_bits)]

    nye_pixels = []
    bit_index = 0
    changed_bits = 0

    for r, g, b in pixels:
        kanaler = [r, g, b]
        for i in range(3):
            if bit_index < target_bits:
                old_lsb = kanaler[i] & 1
                new_bit = bits[bit_index]
                if old_lsb != new_bit:
                    changed_bits += 1
                kanaler[i] = (kanaler[i] & 0b11111110) | new_bit
                bit_index += 1
        nye_pixels.append(tuple(kanaler))

    img.putdata(nye_pixels)
    img.save(sti_ud, "PNG")

    return {
        "max_bits": max_bits,
        "embedded_bits": target_bits,
        "changed_bits": changed_bits,
        "actual_change_ratio": (changed_bits / max_bits) if max_bits else 0.0,
    }


def encode(sti_ind: str, besked: str, sti_ud: str) -> None:
    img = Image.open(sti_ind).convert("RGB")
    pixels = list(img.getdata())

    if isinstance(besked, str) and Path(besked).is_file():
        filsti = Path(besked)
        payload_bytes = filsti.read_bytes()
    elif isinstance(besked, str):
        payload_bytes = besked.encode("utf-8")

    else:
        raise TypeError("Input skal være en tekststreng eller filsti")

    header_bytes = len(payload_bytes).to_bytes(4, byteorder="big")
    bits = bytes_til_bits(header_bytes + payload_bytes)

    max_bits = len(pixels) * 3
    if len(bits) > max_bits:
        raise ValueError(
            f"Beskeden er for stor til billedet ({len(bits)} bits krævet, {max_bits} tilgængelige)"
        )

    nye_pixels = []
    bit_index = 0
    for r, g, b in pixels:
        kanaler = [r, g, b]
        for i in range(3):
            if bit_index < len(bits):
                kanaler[i] = (kanaler[i] & 0b11111110) | bits[bit_index]
                bit_index += 1
        nye_pixels.append(tuple(kanaler))

    img.putdata(nye_pixels)
    img.save(sti_ud, "PNG")