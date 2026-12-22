"""Finishing pass for a chosen draft: wet-coffee paw, darker prints, tighter crop, calmer background.

Usage: python tools/finish.py <pray|stare> <source.jpg> <output.jpg>
Needs Pillow and numpy. This runs at build time only; main.py needs neither.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SIZE = 1024
COFFEE = np.array([74, 38, 18], dtype=np.float32)

# Areas are in source pixels: the stained paw, the paw prints, and the square crop (left, top, side).
SHOTS = {
    "pray": {"paw": [(452, 480), (490, 482), (502, 590), (492, 632), (446, 632), (440, 560), (450, 520)],
             "prints": [(335, 880, 415, 910), (436, 864, 506, 888), (446, 902, 526, 930)], "crop": (62, 112, 896)},
    "stare": {"paw": [(416, 770), (482, 770), (496, 860), (484, 882), (424, 882), (414, 840)],
              "prints": [(438, 886, 500, 910), (500, 857, 545, 874), (507, 906, 572, 936)], "crop": (62, 112, 896)},
}


def soft_mask(draw_shape, blur):
    mask = Image.new("L", (SIZE, SIZE), 0)
    draw_shape(ImageDraw.Draw(mask))
    return np.asarray(mask.filter(ImageFilter.GaussianBlur(blur)), dtype=np.float32) / 255


def finish(shot, source, output):
    spec = SHOTS[shot]
    rgb = np.asarray(Image.open(source).convert("RGB"), dtype=np.float32)
    lum = rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    warmth = np.clip((rgb[..., 0] - rgb[..., 2] - 28) / 40, 0, 1)

    # Brown fur becomes soaked fur: coffee hue, darker body, the bright strands kept as wet highlights.
    paw = soft_mask(lambda d: d.polygon(spec["paw"], fill=255), 3) * warmth
    local = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)), dtype=np.float32)
    shade = np.clip(lum / 105, 0, 1.9)[..., None]
    gloss = np.clip((lum - local - 5) / 38, 0, 1)[..., None] * np.array([52, 40, 32], dtype=np.float32)
    wet = COFFEE * (0.3 + 0.6 * shade) + gloss
    rgb = rgb * (1 - paw[..., None]) + wet * paw[..., None]

    # Prints are the pixels darker than the wood around them.
    wood = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(ImageFilter.GaussianBlur(22)), dtype=np.float32)
    prints = soft_mask(lambda d: [d.rectangle(box, fill=255) for box in spec["prints"]], 3) * np.clip((wood - lum - 6) / 22, 0, 1)
    rgb = rgb * (1 - 0.5 * prints[..., None])

    # Quiet the window side so the eye stays on halo, face, paw and mug.
    y, x = np.mgrid[0:SIZE, 0:SIZE].astype(np.float32)
    quiet = np.clip((x - 545) / 160, 0, 1) * np.clip((650 - y) / 60, 0, 1)
    rgb = rgb * (1 - 0.3 * quiet[..., None])

    left, top, side = spec["crop"]
    image = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).crop((left, top, left + side, top + side))
    image = image.resize((SIZE, SIZE), Image.LANCZOS).filter(ImageFilter.UnsharpMask(1.6, 60, 2))
    image.save(output, "JPEG", quality=93, subsampling=0, optimize=True)


if __name__ == "__main__":
    finish(*sys.argv[1:4])
