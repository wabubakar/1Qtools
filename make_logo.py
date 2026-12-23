#!/usr/bin/env python3
"""1QTools logo assets — professional minimal: gradient tile + white 1Q + gold dot.
Regenerates logo.svg, favicon.svg, logo.png, favicon.png, favicon-32.png,
apple-touch-icon.png, og.jpg and logo-full.png in this folder."""
import pathlib
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).parent
BOLD = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
STOPS = [(0, (34, 211, 238)), (.38, (37, 99, 235)), (.72, (124, 58, 237)), (1, (217, 70, 239))]
GOLD = (245, 185, 66, 255)
WHITE = (255, 255, 255, 255)

SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="1QTools">
  <defs>
    <linearGradient id="g" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#22d3ee"/>
      <stop offset=".38" stop-color="#2563eb"/>
      <stop offset=".72" stop-color="#7c3aed"/>
      <stop offset="1" stop-color="#d946ef"/>
    </linearGradient>
  </defs>
  <rect width="512" height="512" rx="116" fill="url(#g)"/>
  <text x="248" y="338" font-family="Arial, Helvetica, sans-serif" font-size="228" font-weight="700" fill="#ffffff" text-anchor="middle" letter-spacing="-6">1Q</text>
  <circle cx="404" cy="352" r="21" fill="#f5b942"/>
</svg>
"""


def gradient(w, h):
    small = 256
    img = Image.new("RGB", (small, small))
    px = img.load()
    for y in range(small):
        for x in range(small):
            t = (x + y) / (2 * (small - 1))
            for i in range(len(STOPS) - 1):
                if STOPS[i][0] <= t <= STOPS[i + 1][0]:
                    a, b = STOPS[i], STOPS[i + 1]
                    f = (t - a[0]) / (b[0] - a[0])
                    px[x, y] = tuple(int(a[1][j] + (b[1][j] - a[1][j]) * f) for j in range(3))
                    break
    return img.resize((w, h), Image.BILINEAR)


def mark(size=1024):
    k = size / 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    mask = Image.new("L", (size, size), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, size - 1, size - 1], radius=int(116 * k), fill=255)
    img.paste(gradient(size, size).convert("RGBA"), (0, 0), mask)
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(BOLD, int(228 * k))
    d.text((248 * k, 262 * k), "1Q", font=font, fill=WHITE, anchor="mm")
    d.ellipse([(404 - 21) * k, (352 - 21) * k, (404 + 21) * k, (352 + 21) * k], fill=GOLD)
    return img


def main():
    (ROOT / "logo.svg").write_text(SVG)
    (ROOT / "favicon.svg").write_text(SVG)
    m = mark(1024)
    m.resize((512, 512), Image.LANCZOS).save(ROOT / "logo.png")
    m.resize((512, 512), Image.LANCZOS).save(ROOT / "favicon.png")
    m.resize((32, 32), Image.LANCZOS).save(ROOT / "favicon-32.png")
    m.resize((180, 180), Image.LANCZOS).save(ROOT / "apple-touch-icon.png")

    # Full wordmark (dark text, transparent) for sharing/documents.
    full = Image.new("RGBA", (1600, 512), (0, 0, 0, 0))
    full.paste(m.resize((512, 512), Image.LANCZOS), (0, 0), m.resize((512, 512), Image.LANCZOS))
    d = ImageDraw.Draw(full)
    d.text((580, 196), "1QTools", font=ImageFont.truetype(BOLD, 190), fill=(11, 16, 38, 255), anchor="lm")
    d.text((586, 330), "FREE ONLINE TOOLS  ·  BY 1QUANT",
           font=ImageFont.truetype(BOLD, 44), fill=(100, 110, 150, 255), anchor="lm")
    full.save(ROOT / "logo-full.png")

    # Open Graph share image 1200x630.
    og = Image.new("RGB", (1200, 630), (7, 11, 29))
    glow = gradient(1200, 630).point(lambda v: int(v * 0.35))
    og = Image.blend(og, glow, 0.55)
    og.paste(m.resize((380, 380), Image.LANCZOS), (90, 125), m.resize((380, 380), Image.LANCZOS))
    d = ImageDraw.Draw(og)
    d.text((540, 240), "1QTools", font=ImageFont.truetype(BOLD, 118), fill=(255, 255, 255), anchor="lm")
    d.rectangle([546, 322, 706, 332], fill=GOLD[:3])
    d.text((540, 392), "57 Free Online Tools", font=ImageFont.truetype(BOLD, 52),
           fill=(199, 206, 245), anchor="lm")
    d.text((540, 458), "Fast · Private · No sign-up · by 1QUANT",
           font=ImageFont.truetype(BOLD, 31), fill=(147, 157, 199), anchor="lm")
    og.save(ROOT / "og.jpg", quality=90)
    print("logo assets written")


if __name__ == "__main__":
    main()
