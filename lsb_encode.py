from PIL import Image

HEADER_BITS = 32  # 32-bit unsigned integer storing byte length (up to ~4 GB)

def bytes_til_bits(data: bytes) -> list[int]:
    bits = []
    for byte in data:
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)
    return bits

def bits_til_bytes(bits: list[int]) -> bytes:
    out = bytearray()
    for i in range(0, len(bits), 8):
        byte_bits = bits[i:i+8]
        if len(byte_bits) < 8:
            break
        vaerdi = 0
        for b in byte_bits:
            vaerdi = (vaerdi << 1) | b
        out.append(vaerdi)
    return bytes(out)

def encode(sti_ind: str, besked: str, sti_ud: str) -> None:
    img = Image.open(sti_ind).convert("RGB")
    pixels = list(img.getdata())

    payload_bytes = besked.encode("utf-8")
    header_bytes = len(payload_bytes).to_bytes(4, byteorder="big")
    bits = bytes_til_bits(header_bytes + payload_bytes)

    max_bits = len(pixels) * 3
    if len(bits) > max_bits:
        raise ValueError(
            f"Beskeden er for stor til billedet ({len(bits)} bits krævet, {max_bits} tilgængelige)"
        )

    nye_pixels = []
    bit_index = 0
    for (r, g, b) in pixels:
        kanaler = [r, g, b]
        for i in range(3):
            if bit_index < len(bits):
                kanaler[i] = (kanaler[i] & 0b11111110) | bits[bit_index]
                bit_index += 1
        nye_pixels.append(tuple(kanaler))

    img.putdata(nye_pixels)
    img.save(sti_ud, "PNG")

def decode(sti: str) -> str:
    img = Image.open(sti).convert("RGB")
    pixels = list(img.getdata())

    bits = []
    for (r, g, b) in pixels:
        for kanal in (r, g, b):
            bits.append(kanal & 1)

    if len(bits) < HEADER_BITS:
        raise ValueError("Billedet er for lille til at indeholde en gyldig header")

    header_bytes = bits_til_bytes(bits[:HEADER_BITS])
    payload_len = int.from_bytes(header_bytes, byteorder="big")
    total_bits = HEADER_BITS + payload_len * 8

    if total_bits > len(bits):
        raise ValueError("Ugyldig eller beskadiget beskedlængde i billedet")

    payload_bits = bits[HEADER_BITS:total_bits]
    return bits_til_bytes(payload_bits).decode("utf-8")