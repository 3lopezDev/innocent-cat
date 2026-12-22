"""Writes the finished picture to /output/entry.png. Standard library only, no network."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PICTURE = os.path.join(HERE, "assets", "cat.jpg")
OUTPUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")


MAX_BYTES = 1024 * 1024
SIDE = 1024


def jpeg_size(data):
    """Return (width, height) from the JPEG frame header, or raise ValueError."""
    if data[:2] != b"\xff\xd8" or data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG")
    at = 2
    while at + 9 < len(data) and data[at] == 0xFF:
        marker = data[at + 1]
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height = int.from_bytes(data[at + 5:at + 7], "big")
            width = int.from_bytes(data[at + 7:at + 9], "big")
            return width, height
        at += 2 + int.from_bytes(data[at + 2:at + 4], "big")
    raise ValueError("no frame header")


def main():
    with open(PICTURE, "rb") as source:
        data = source.read()
    if len(data) > MAX_BYTES or jpeg_size(data) != (SIDE, SIDE):
        raise ValueError("the picture must be 1024x1024 and at most 1 MiB")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(os.path.join(OUTPUT_DIR, "entry.png"), "wb") as target:
        target.write(data)


if __name__ == "__main__":
    sys.exit(main())
