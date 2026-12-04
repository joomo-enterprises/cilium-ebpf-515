#!/usr/bin/env python3
"""Pure-graphics companions for the Cilium / Calico eBPF series.

NO text, no fonts, no labels. Geometric datapath / kernel / XDP motifs only.
"""
import os
import math
from PIL import Image, ImageDraw

DIR = "/mnt/d/k/internetworking/owlman/Cilium/other_images"
os.makedirs(DIR, exist_ok=True)
W, H = 1200, 675
BG = (13, 15, 20); PANEL = (24, 28, 40); PANEL2 = (32, 37, 54); GRID = (28, 33, 47)
BLUE = (96, 165, 250); CYAN = (80, 200, 230); RED = (240, 72, 62)
AMBER = (245, 184, 61); GREEN = (74, 222, 128); VIOLET = (139, 124, 246)
WHITE = (240, 242, 248); GREY = (150, 158, 178); DARK = (52, 60, 84)


def new():
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    for x in range(0, W, 60):
        d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(0, H, 60):
        d.line([(0, y), (W, y)], fill=GRID, width=1)
    d.rectangle([0, 0, W, 10], fill=(20, 22, 30))
    d.rectangle([0, H - 10, W, H], fill=(20, 22, 30))
    return img, d


def glow(d, x, y, r, col):
    for i, a in enumerate([(0.10, 3.2), (0.18, 2.4), (0.30, 1.7), (1.0, 1.0)]):
        rr = int(r * a[1])
        c = tuple(int(BG[k] + (col[k] - BG[k]) * a[0]) for k in range(3))
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=c)
    d.ellipse([x - r, y - r, x + r, y + r], fill=col)


def node(d, x, y, r, col):
    glow(d, x, y, r, col)
    d.ellipse([x - r + 4, y - r + 4, x + r - 4, y + r - 4], fill=BG, outline=col, width=2)
    d.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col)


def conduit(d, pts, col, w=3):
    for i in range(len(pts) - 1):
        d.line([pts[i], pts[i + 1]], fill=col, width=w)
    for p in pts[1:-1]:
        d.rectangle([p[0] - w, p[1] - w, p[0] + w, p[1] + w], fill=col)


def slab(d, x, y, w, h, col, fill=PANEL, r=14, width=2):
    d.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=fill, outline=col, width=width)
    for i in range(4):
        yy = y + 14 + i * 10
        if yy < y + h - 10:
            d.line([(x + 14, yy), (x + w - 14, yy)], fill=tuple(int(c * 0.45) for c in col), width=1)


def cube(d, x, y, s, col):
    d.polygon([(x, y), (x + s, y - s // 2), (x + s, y + s // 2), (x, y + s)], outline=col, width=3)
    d.polygon([(x, y), (x + s // 2, y - s // 4), (x + s // 2, y + s * 3 // 4), (x, y + s)], fill=PANEL2, outline=col)
    d.line([(x + s // 2, y - s // 4), (x + s, y - s // 2)], fill=col, width=3)
    d.line([(x + s // 2, y + s * 3 // 4), (x + s, y + s // 2)], fill=col, width=3)


def packet(d, x, y, col, r=7):
    d.rounded_rectangle([x - r - 4, y - r, x + r + 4, y + r], radius=3, fill=PANEL2, outline=col, width=2)
    d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=col)


def ring(d, cx, cy, r, col, w=4):
    d.arc([cx - r, cy - r, cx + r, cy + r], 0, 360, fill=col, width=w)


def cross(d, cx, cy, s, col, w=5):
    d.line([(cx - s, cy - s), (cx + s, cy + s)], fill=col, width=w)
    d.line([(cx - s, cy + s), (cx + s, cy - s)], fill=col, width=w)


def check(d, cx, cy, s, col, w=5):
    d.line([(cx - s, cy), (cx - s // 3, cy + s * 2 // 3)], fill=col, width=w)
    d.line([(cx - s // 3, cy + s * 2 // 3), (cx + s, cy - s * 2 // 3)], fill=col, width=w)


def hexagon(d, cx, cy, r, col, fill=PANEL, w=3):
    pts = [(cx + r * math.cos(math.radians(60 * i - 30)),
            cy + r * math.sin(math.radians(60 * i - 30))) for i in range(6)]
    d.polygon(pts, fill=fill, outline=col, width=w)


def shield(d, cx, cy, w, h, col):
    pts = [(cx - w // 2, cy - h // 2), (cx + w // 2, cy - h // 2),
           (cx + w // 2, cy + h // 6), (cx, cy + h // 2),
           (cx - w // 2, cy + h // 6)]
    d.polygon(pts, fill=(22, 30, 26), outline=col, width=4)
    check(d, cx, cy - 4, 14, col)


def save(img, name): img.save(os.path.join(DIR, name), quality=92)


# 1 — pods over a kernel datapath
img, d = new()
xs = [200, 500, 800]
for i, x in enumerate(xs):
    slab(d, x - 70, 90, 140, 100, CYAN, r=10)
    d.rounded_rectangle([x - 34, 120, x + 34, 158], radius=6, fill=PANEL2, outline=CYAN, width=2)
    d.ellipse([x - 8, 131, x + 8, 147], fill=CYAN)
    conduit(d, [(x, 190), (x, 300)], (70, 82, 112), 3)
slab(d, 90, 300, 1020, 230, BLUE, r=18)
for i, col in enumerate([VIOLET, VIOLET, BLUE, CYAN]):
    slab(d, 130 + i * 235, 350, 200, 70, col, fill=PANEL2, r=8)
    for j in range(3):
        d.ellipse([150 + i * 235 + j * 26, 378, 166 + i * 235 + j * 26, 394], fill=col)
conduit(d, [(800, 400), (800, 470), (1080, 470)], GREEN, 4)
packet(d, 1040, 470, GREEN)
slab(d, 1000, 540, 150, 64, GREEN, fill=(22, 34, 26), r=10)
save(img, "part1.jpg")

# 2 — installed base bars and node grid
img, d = new()
for r in range(3):
    for c in range(8):
        slab(d, 120 + c * 58, 80 + r * 40, 44, 26, (60, 70, 100), fill=PANEL, r=5, width=1)
bars = [(180, 330, CYAN), (400, 170, VIOLET), (620, 100, (90, 98, 124))]
for x, h, col in bars:
    d.rounded_rectangle([x, 540 - h, x + 110, 540], radius=8, fill=col)
    glow(d, x + 55, 540 - h, 10, col)
d.line([(140, 540), (1040, 540)], fill=GREY, width=3)
ring(d, 900, 330, 100, AMBER, 18)
d.arc([800, 230, 1000, 430], -90, 210, fill=AMBER, width=18)
d.ellipse([880, 310, 920, 350], fill=BG, outline=AMBER, width=3)
save(img, "part2.jpg")

# 3 — six jobs around one datapath
img, d = new()
cx, cy = 600, 360
for i in range(6):
    a = math.radians(60 * i - 90)
    x, y = cx + 330 * math.cos(a), cy + 240 * math.sin(a)
    conduit(d, [(cx, cy), (x, y)], (66, 78, 110), 3)
    col = [CYAN, VIOLET, BLUE, GREEN, AMBER, RED][i]
    slab(d, x - 70, y - 50, 140, 100, col, r=12)
    if i % 3 == 0:
        ring(d, x, y, 24, col, 3)
    elif i % 3 == 1:
        for k in range(3):
            d.line([(x - 30, y - 20 + k * 20), (x + 30, y - 20 + k * 20)], fill=col, width=4)
    else:
        d.polygon([(x - 26, y + 18), (x, y - 22), (x + 26, y + 18)], outline=col, width=3)
hexagon(d, cx, cy, 110, WHITE, fill=PANEL2, w=3)
hexagon(d, cx, cy, 70, BLUE, fill=(18, 24, 36), w=3)
glow(d, cx, cy, 18, BLUE)
save(img, "part3.jpg")

# 4 — one tower with no exit vs a stack with a ramp
img, d = new()
slab(d, 120, 120, 190, 430, BLUE, r=16)
for i in range(4):
    slab(d, 145, 155 + i * 90, 140, 60, BLUE, fill=PANEL2, r=8)
cross(d, 215, 580, 26, RED, 6)
slab(d, 700, 120, 190, 430, VIOLET, r=16)
for i, col in enumerate([GREEN, GREEN, AMBER, CYAN]):
    slab(d, 725, 155 + i * 90, 140, 60, col, fill=PANEL2, r=8)
d.line([(890, 330), (1030, 330), (1080, 290)], fill=GREEN, width=5)
d.polygon([(1090, 280), (1066, 286), (1078, 302)], fill=GREEN)
packet(d, 1050, 306, GREEN)
d.line([(600, 300), (600, 400)], fill=DARK, width=4)
save(img, "part4.jpg")

# 5 — verifier gate and instruction budget
img, d = new()
for i in range(3):
    packet(d, 120 + i * 70, 300 + (i - 1) * 40, CYAN)
d.polygon([(330, 170), (430, 170), (390, 530), (370, 530)], outline=AMBER, width=4)
for i in range(6):
    x = 355 + i * 12
    d.line([(x, 185 + i * 4), (x + 8, 515 - i * 4)], fill=(90, 70, 40), width=2)
for i in range(4):
    conduit(d, [(420, 250 + i * 55), (520, 250 + i * 55), (560, 300 + i * 25), (650, 300 + i * 25)], AMBER, 2)
ring(d, 560, 110, 74, (70, 80, 110), 12)
d.arc([486, 36, 634, 184], 180, 330, fill=AMBER, width=12)
d.line([(618, 58), (634, 40)], fill=RED, width=6)
packet(d, 480, 470, RED)
cross(d, 480, 470, 16, RED, 4)
slab(d, 760, 220, 330, 220, GREEN, r=18)
for i in range(4):
    slab(d, 790 + i * 72, 260, 50, 140, GREEN, fill=PANEL2, r=6)
conduit(d, [(700, 330), (760, 330)], GREEN, 3)
save(img, "part5.jpg")

# 6 — three integration failures
img, d = new()
panel_x = [110, 460, 810]
for x in panel_x:
    slab(d, x, 110, 280, 450, DARK, fill=PANEL, r=14, width=2)
ring(d, 250, 220, 70, CYAN, 5)
d.arc([180, 150, 320, 290], 30, 150, fill=BG, width=8)
cross(d, 320, 220, 14, RED, 4)
for r in range(3):
    for c in range(3):
        slab(d, 500 + c * 60, 160 + r * 70, 44, 50, GREY, fill=PANEL2, r=4, width=1)
slab(d, 560, 230, 44, 50, RED, fill=(46, 24, 26), r=4, width=3)
for i in range(5):
    h = 40 + i * 34
    d.rounded_rectangle([850, 470 - h, 890, 470], radius=4,
                        fill=RED if i == 4 else AMBER)
cross(d, 870, 540, 22, RED, 5)
save(img, "part6.jpg")

# 7 — kernel slab, CNI cube, cracked link
img, d = new()
slab(d, 80, 380, 1040, 190, BLUE, r=20)
for i in range(5):
    slab(d, 120 + i * 190, 425, 150, 50, (60, 80, 120), fill=PANEL2, r=6, width=2)
cube(d, 520, 190, 140, VIOLET)
d.line([(590, 260), (590, 330)], fill=AMBER, width=6)
for i in range(4):
    d.line([(565 + i * 12, 300), (585 + i * 12, 325)], fill=RED, width=4)
    d.line([(585 + i * 12, 300), (565 + i * 12, 325)], fill=RED, width=4)
d.line([(590, 350), (590, 380)], fill=AMBER, width=6)
shield(d, 920, 200, 160, 180, GREEN)
save(img, "part7.jpg")

# 8 — branch line and matrix
img, d = new()
d.line([(120, 220), (1080, 220)], fill=(80, 92, 128), width=4)
for i, (x, col, mark) in enumerate([(220, RED, "x"), (460, RED, "x"), (720, AMBER, ""), (960, GREEN, "c")]):
    d.ellipse([x - 14, 206, x + 14, 234], fill=col)
    if mark == "x":
        cross(d, x, 300, 20, RED, 5)
        d.line([(x, 234), (x, 280)], fill=RED, width=3)
    elif mark == "c":
        check(d, x, 300, 22, GREEN, 6)
        d.line([(x, 234), (x, 278)], fill=GREEN, width=3)
    else:
        d.line([(x, 234), (x, 280)], fill=AMBER, width=3)
        d.ellipse([x - 10, 280, x + 10, 300], outline=AMBER, width=3)
for r in range(3):
    for c in range(6):
        slab(d, 150 + c * 150, 400 + r * 78, 120, 54, (70, 82, 112), fill=PANEL, r=8, width=2)
        d.line([(165, 420 + r * 78), (250, 420 + r * 78)], fill=(70, 82, 112), width=2)
save(img, "part8.jpg")

# 9 — three cascades into one cluster
img, d = new()
cols = [200, 600, 1000]
for i, x in enumerate(cols):
    col = [RED, AMBER, VIOLET][i]
    for j in range(4):
        slab(d, x - 80, 90 + j * 105, 160, 62, col, fill=PANEL, r=8)
        if j < 3:
            d.line([(x, 152 + j * 105), (x, 195 + j * 105)], fill=col, width=3)
    d.line([(x, 510), (x, 540), (560 + i * 40, 540)], fill=col, width=3)
for i in range(5):
    a = math.radians(72 * i - 90)
    hexagon(d, 600 + 120 * math.cos(a), 570 + 60 * math.sin(a), 34, BLUE, fill=PANEL2, w=2)
hexagon(d, 600, 570, 46, CYAN, fill=(18, 30, 36), w=3)
save(img, "part9.jpg")

# 10 — remediation ladder and shield
img, d = new()
for i in range(4):
    x = 110 + i * 220
    h = 90 + i * 55
    slab(d, x, 540 - h, 180, h, [CYAN, AMBER, BLUE, GREEN][i], r=10)
    glow(d, x + 90, 540 - h, 10, [CYAN, AMBER, BLUE, GREEN][i])
for i in range(3):
    x = 110 + i * 220 + 180
    d.line([(x, 540 - (90 + i * 55) + 30), (x + 40, 540 - (90 + (i + 1) * 55) + 30)],
           fill=GREY, width=3)
shield(d, 960, 250, 190, 220, GREEN)
for i in range(3):
    slab(d, 880 + i * 34, 470, 26, 70, VIOLET, fill=PANEL2, r=5, width=2)
    d.line([(884 + i * 34, 490), (902 + i * 34, 490)], fill=VIOLET, width=2)
save(img, "part10.jpg")

print("generated", len(os.listdir(DIR)), "pure-graphics files")
