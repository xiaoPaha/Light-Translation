"""Generate the application icon (PNG + multi-resolution ICO) with Pillow."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "lighttranslation" / "assets" / "icons"
SIZE = 512

FONT_CANDIDATES = [
    Path(r"C:\Windows\Fonts\msyhbd.ttc"),
    Path(r"C:\Windows\Fonts\msyh.ttc"),
    Path(r"C:\Windows\Fonts\simhei.ttf"),
]


def load_font(size: int) -> ImageFont.FreeTypeFont:
    for candidate in FONT_CANDIDATES:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size)
    return ImageFont.load_default()


def rounded_mask(size: int, radius: int) -> Image.Image:
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, size, size), radius=radius, fill=255)
    return mask


def gradient(size: int, top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    image = Image.new("RGB", (size, size))
    draw = ImageDraw.Draw(image)
    for y in range(size):
        t = y / max(1, size - 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (size, y)], fill=color)
    return image


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    image = gradient(SIZE, (86, 124, 255), (124, 92, 246))
    overlay = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    mask = rounded_mask(SIZE, 112)
    image = Image.composite(image, Image.new("RGB", (SIZE, SIZE), (14, 17, 22)), mask).convert("RGBA")

    # Soft highlight in the upper-left corner.
    glow = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-160, -200, 330, 290), fill=(255, 255, 255, 40))
    image = Image.alpha_composite(image, glow)

    draw = ImageDraw.Draw(overlay)
    # Scan-frame corner brackets.
    length, width, inset = 86, 22, 64
    for x_sign, y_sign in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cx = inset if x_sign < 0 else SIZE - inset
        cy = inset if y_sign < 0 else SIZE - inset
        draw.rounded_rectangle(
            (min(cx, cx + x_sign * length), cy - width // 2, max(cx, cx + x_sign * length), cy + width // 2),
            radius=width // 2,
            fill=(255, 255, 255, 220),
        )
        draw.rounded_rectangle(
            (cx - width // 2, min(cy, cy + y_sign * length), cx + width // 2, max(cy, cy + y_sign * length)),
            radius=width // 2,
            fill=(255, 255, 255, 220),
        )

    font = load_font(248)
    text = "译"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    draw.text(
        ((SIZE - tw) / 2 - bbox[0], (SIZE - th) / 2 - bbox[1] - 8),
        text,
        font=font,
        fill=(255, 255, 255, 255),
    )
    image = Image.alpha_composite(image, overlay)

    image.save(OUT / "app.png")
    image.resize((256, 256), Image.LANCZOS).save(OUT / "tray.png")
    image.save(
        OUT / "app.ico",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("wrote", OUT / "app.ico")


if __name__ == "__main__":
    main()
