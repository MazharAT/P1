from PIL import Image

STOP = [0] * 16  # slutmarkoer: 16 nul-bits

def besked_til_bits(besked):
    bits = []
    for tegn in besked:
        byte = ord(tegn)
        for i in range(8):
            bits.append((byte >> (7 - i)) & 1)
    return bits

def bits_til_besked(bits):
    tegn = []
    for i in range(0, len(bits), 8):
        byte_bits = bits[i:i+8]
        if len(byte_bits) < 8:
            break
        vaerdi = 0
        for b in byte_bits:
            vaerdi = (vaerdi << 1) | b
        tegn.append(chr(vaerdi))
    return "".join(tegn)

def encode(sti_ind, besked, sti_ud):
    img = Image.open(sti_ind).convert("RGB")
    pixels = list(img.getdata())
    bits = besked_til_bits(besked) + STOP
    if len(bits) > len(pixels) * 3:
        raise ValueError("Beskeden er for stor til billedet")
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

def decode(sti):
    img = Image.open(sti).convert("RGB")
    pixels = list(img.getdata())
    bits = []
    for (r, g, b) in pixels:
        for kanal in (r, g, b):
            bits.append(kanal & 1)
    besked_bits = []
    for i in range(0, len(bits) - 15, 8):
        if bits[i:i+16] == STOP:
            break
        besked_bits.extend(bits[i:i+8])
    return bits_til_besked(besked_bits)
