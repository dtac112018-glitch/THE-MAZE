#!/usr/bin/env python3
"""Generate the jumpscare face texture -> assets/scare_face.png"""
import os, math, random
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "assets")
W = H = 512
img = Image.new("RGB", (W, H), (0, 0, 0))
d = ImageDraw.Draw(img)
random.seed(7)

# red vignette / blood edges
vig = Image.new("L", (W, H), 0)
vd = ImageDraw.Draw(vig)
vd.ellipse((-120, -120, W + 120, H + 120), fill=255)
vig = vig.filter(ImageFilter.GaussianBlur(120))
red = Image.new("RGB", (W, H), (120, 0, 0))
img = Image.composite(red, img, vig.point(lambda p: int(p * 0.55)))
d = ImageDraw.Draw(img)

# glowing eye sockets
for cx, cy in (172, 205), (340, 205):
    glow = Image.new("L", (W, H), 0)
    gd = ImageDraw.Draw(glow)
    gd.ellipse((cx - 70, cy - 52, cx + 70, cy + 52), fill=220)
    glow = glow.filter(ImageFilter.GaussianBlur(22))
    redglow = Image.new("RGB", (W, H), (255, 30, 10))
    img = Image.composite(redglow, img, glow)
    d = ImageDraw.Draw(img)
    d.ellipse((cx - 46, cy - 34, cx + 46, cy + 34), fill=(245, 235, 220))
    d.ellipse((cx - 16, cy - 20, cx + 16, cy + 26), fill=(10, 0, 0))

# jagged screaming mouth
mouth = []
for i in range(13):
    x = 130 + i * 21
    y = 330 + random.randint(-14, 14)
    mouth.append((x, y))
poly = mouth + [(408, 430), (104, 430)]
d.polygon(poly, fill=(28, 0, 0))
# teeth
for i in range(9):
    x = 150 + i * 24
    h = random.randint(18, 40)
    d.polygon([(x, 330), (x + 18, 330), (x + 9, 330 + h)], fill=(210, 200, 180))
    d.polygon([(x + 4, 414), (x + 22, 414), (x + 13, 414 - h)], fill=(190, 180, 165))

# blood streaks under eyes
for cx, cy in (172, 250), (340, 250):
    for _ in range(4):
        x = cx + random.randint(-28, 28)
        d.line((x, cy, x + random.randint(-8, 8), cy + random.randint(50, 120)),
               fill=(90, 0, 0), width=random.randint(2, 5))

img = img.filter(ImageFilter.GaussianBlur(0.6))
img.save(os.path.join(ASSETS, "scare_face.png"))
print("wrote assets/scare_face.png")
