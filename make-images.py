#!/usr/bin/env python3
"""Labeled heroes for the 10-part Cilium / Calico eBPF kernel-5.15 series."""
import os
import math
from PIL import Image, ImageDraw, ImageFont

DIR = "/mnt/d/k/internetworking/owlman/Cilium/images"
os.makedirs(DIR, exist_ok=True)
W, H = 1200, 675
BG = (13, 15, 20); PANEL = (24, 28, 40); PANEL2 = (32, 37, 54); GRID = (28, 33, 47)
BLUE = (96, 165, 250); CYAN = (80, 200, 230); RED = (240, 72, 62)
AMBER = (245, 184, 61); GREEN = (74, 222, 128); VIOLET = (139, 124, 246)
WHITE = (240, 242, 248); GREY = (150, 158, 178); DARKGREY = (100, 108, 130)
FDIR = "/usr/share/fonts/truetype/dejavu/"

VIOL = []


def F(s, b=True):
    p = FDIR + ("DejaVuSans-Bold.ttf" if b else "DejaVuSans.ttf")
    if not os.path.exists(p):
        p = FDIR + "DejaVuSans.ttf"
    return ImageFont.truetype(p, s)


class Checked:
    """Proxy that flags any text drawn past the canvas edge."""
    def __init__(self, d):
        self._d = d

    def text(self, xy, t, font=None, fill=None, **kw):
        try:
            w = self._d.textlength(t, font=font)
        except ValueError:
            VIOL.append(("MULTILINE", t, xy, 0)); w = 0
        size = getattr(font, "size", 0)
        if xy[0] + w > 1188 or xy[1] + size > 668 or xy[0] < 0:
            VIOL.append((t, xy, round(w)))
        return self._d.text(xy, t, font=font, fill=fill, **kw)

    def __getattr__(self, n):
        return getattr(self._d, n)


def new():
    img = Image.new("RGB", (W, H), BG); d = Checked(ImageDraw.Draw(img))
    for x in range(0, W, 60): d.line([(x, 0), (x, H)], fill=GRID, width=1)
    for y in range(0, H, 60): d.line([(0, y), (W, y)], fill=GRID, width=1)
    d.rectangle([0, 0, W, 10], fill=(20, 22, 30)); d.rectangle([0, H - 10, W, H], fill=(20, 22, 30))
    return img, d


def wrap(d, t, f, mw):
    out, cur = [], ""
    for w in t.split():
        x = (cur + " " + w).strip()
        if d.textlength(x, font=f) <= mw: cur = x
        else: out.append(cur); cur = w
    if cur: out.append(cur)
    return out


def fit(d, t, mw, size, b=True, minsize=10):
    s = size
    while s > minsize and d.textlength(t, font=F(s, b)) > mw:
        s -= 1
    return F(s, b)


def header(d, t, s, c=BLUE):
    y = 24; f = F(32)
    for ln in wrap(d, t, f, 1080):
        d.text((60, y), ln, font=f, fill=c); y += 38
    d.text((60, y + 2), s, font=F(15, False), fill=GREY)
    return y + 28


def panel(d, x, y, w, h, fill=PANEL, outline=(52, 60, 84), width=2, radius=14):
    d.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=fill, outline=outline, width=width)


def center(d, cx, y, t, s, c, b=True):
    f = F(s, b); d.text((cx - d.textlength(t, font=f) / 2, y), t, font=f, fill=c)


def arrow(d, x1, y1, x2, y2, col=BLUE, w=3, size=10):
    d.line([(x1, y1), (x2, y2)], fill=col, width=w)
    a = math.atan2(y2 - y1, x2 - x1)
    p1 = (x2 - size * math.cos(a - math.pi / 6), y2 - size * math.sin(a - math.pi / 6))
    p2 = (x2 - size * math.cos(a + math.pi / 6), y2 - size * math.sin(a + math.pi / 6))
    d.polygon([p1, (x2, y2), p2], fill=col)


def box(d, x, y, w, h, t, s=None, c=BLUE, ts=18, ss=13):
    panel(d, x, y, w, h, outline=c, width=2)
    d.text((x + 14, y + 10), t, font=fit(d, t, w - 28, ts), fill=c)
    if s:
        yy = y + 10 + ts + 6
        for ln in wrap(d, s, F(ss, False), w - 28):
            d.text((x + 14, yy), ln, font=F(ss, False), fill=GREY); yy += ss + 5


def chip(d, x, y, w, h, t, c=BLUE, ts=14):
    panel(d, x, y, w, h, fill=PANEL2, outline=c, width=2, radius=8)
    d.text((x + 8, y + h / 2 - ts / 2 - 1), t, font=fit(d, t, w - 16, ts), fill=c)


def save(img, n): img.save(os.path.join(DIR, n), quality=92)


def badge(d, cx, cy, r, mark, c):
    d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=c, width=3, fill=(30, 20, 24))
    center(d, cx, cy - r + 6, mark, int(r * 1.2), c)


def podrow(d, y, count=3, x0=70, step=155, label="pod", drop_to=None):
    for i in range(count):
        x = x0 + i * step
        panel(d, x, y, 130, 64, outline=CYAN, width=2, radius=8)
        d.text((x + 10, y + 8), f"{label} {chr(65+i)}", font=F(14), fill=CYAN)
        d.text((x + 10, y + 28), "10.0.0.%d" % (11 + i), font=F(12, False), fill=GREY)
        d.line([(x + 65, y + 64), (x + 65, drop_to or y + 110)], fill=(70, 80, 110), width=2)


def kernband(d, x, y, w, h, label="Linux kernel"):
    panel(d, x, y, w, h, fill=(20, 24, 34), outline=BLUE, width=2, radius=10)
    d.text((x + 14, y + 8), label, font=F(15), fill=BLUE)


# ---------------------------------------------------------------- cover
img, d = new()
d.text((66, 86), "Cilium / Calico", font=F(58), fill=BLUE)
d.text((66, 158), "eBPF on Linux 5.15", font=F(42), fill=WHITE)
d.text((66, 220), "One kernel. Two CNIs. No fallback.", font=F(21), fill=AMBER)
d.text((66, 258), "A ten-part disclosure on the 5.15 verifier regression,", font=F(16, False), fill=GREY)
d.text((66, 282), "the Calico fixes that shipped late, and the controls", font=F(16, False), fill=GREY)
d.text((66, 306), "that make the failure survivable.", font=F(16, False), fill=GREY)
for i in range(10):
    x = 66 + i * 50
    d.rounded_rectangle([x, 356, x + 36, 364], radius=4, fill=RED if i == 6 else BLUE)
d.text((66, 388), "Impact 5.77  ·  rank 16 of 26  ·  C=0  ·  AVAIL and policy bypass", font=F(15, False), fill=AMBER)
d.text((66, 462), "The CNI is not an add-on to the network.", font=F(19), fill=WHITE)
d.text((66, 490), "It is the network.", font=F(19), fill=WHITE)
d.text((66, 530), "owlman.info  ·  documentation set v1.0.0", font=F(13, False), fill=DARKGREY)

# right-hand datapath
podrow(d, 128, 3, 650, 155, "pod")
kernband(d, 620, 250, 520, 150)
chip(d, 636, 286, 150, 36, "tc ingress", VIOLET)
chip(d, 800, 286, 150, 36, "policy map", VIOLET)
chip(d, 964, 286, 160, 36, "service LB", VIOLET)
chip(d, 636, 338, 220, 36, "verifier: 1,000,000 insns", AMBER)
chip(d, 870, 338, 254, 36, "XDP at the driver hook", CYAN)
d.line([(880, 420), (880, 470)], fill=RED, width=3)
d.polygon([(880, 478), (872, 464), (888, 464)], fill=RED)
d.text((900, 444), "one program rejected", font=F(14), fill=RED)
panel(d, 820, 486, 260, 64, fill=(40, 22, 26), outline=RED, width=2, radius=8)
d.text((834, 500), "no dataplane", font=F(16), fill=RED)
d.text((834, 524), "no policy enforcement", font=F(12, False), fill=GREY)
save(img, "cover-banner.jpg")

# ---------------------------------------------------------------- p1
img, d = new()
header(d, "The network you can't see", "Every pod's address, route and firewall comes from the CNI")
podrow(d, 140, 3, 70, 155, "pod", drop_to=300)
kernband(d, 60, 300, 500, 150)
chip(d, 76, 336, 140, 34, "tc ingress", VIOLET)
chip(d, 226, 336, 140, 34, "policy", VIOLET)
chip(d, 376, 336, 168, 34, "service LB", VIOLET)
d.text((76, 390), "one set of programs carries all three jobs", font=F(12, False), fill=GREY)
arrow(d, 560, 375, 610, 375, col=CYAN)
panel(d, 610, 300, 130, 150, outline=CYAN, width=2, radius=8)
d.text((622, 316), "node NIC", font=F(13), fill=CYAN)
d.text((622, 342), "eth0", font=F(12, False), fill=GREY)
d.text((622, 366), "XDP", font=F(12, False), fill=AMBER)
for i, (t, s, c) in enumerate([
        ("Addresses", "IPAM, veth, routes", CYAN),
        ("Policy", "labels to packet verdicts", VIOLET),
        ("Load balancing", "ClusterIP without kube-proxy", BLUE)]):
    box(d, 770, 140 + i * 112, 370, 94, t, s, c, ts=18, ss=12)
d.text((60, 500), "No second path exists for pod-to-pod traffic.", font=F(17), fill=WHITE)
d.text((60, 532), "If the programs do not load, the cluster has no network — not a slow one.", font=F(13, False), fill=GREY)
save(img, "part1-hero.jpg")

# ---------------------------------------------------------------- p2
img, d = new()
header(d, "Sixty percent of clusters", "The installed base behind the 5.15 failure")
panel(d, 60, 140, 600, 390)
bars = [("Cilium", 60, BLUE), ("Calico", 25, VIOLET), ("other CNIs", 15, (90, 98, 124))]
for i, (name, val, col) in enumerate(bars):
    y = 180 + i * 105
    d.text((90, y), name, font=F(16), fill=WHITE)
    d.rectangle([90, y + 26, 560, y + 52], outline=(52, 60, 84), width=1, fill=(20, 24, 34))
    w = int(470 * val / 60)
    d.rectangle([90, y + 26, 90 + w, y + 52], fill=col)
    d.text((90 + w + 10, y + 26), f"{val}%", font=F(17), fill=col)
d.text((90, 492), "survey figures cited in the corpus; who answered, not telemetry", font=F(11, False), fill=DARKGREY)
box(d, 700, 140, 440, 150, "Ubuntu 22.04 LTS", "GA kernel: 5.15  ·  HWE: 6.8", AMBER, ts=20, ss=13)
d.text((720, 230), "5.15.227", font=F(40), fill=WHITE)
d.text((720, 208), "the kernel in the report", font=F(12, False), fill=GREY)
box(d, 700, 310, 440, 100, "Upstream clock", "5.15.227 marked end-of-life, 1 Dec 2026", RED, ts=17, ss=12)
box(d, 700, 430, 440, 100, "Distribution clock", "Ubuntu standard support to 2027; ESM to 2032", GREEN, ts=17, ss=12)
d.text((60, 566), "A regression on an exotic kernel is a bug report. On 5.15 it is a fleet event.", font=F(15), fill=WHITE)
save(img, "part2-userbase.jpg")

# ---------------------------------------------------------------- p3
img, d = new()
header(d, "Six jobs, one datapath", "What a CNI does after the pod gets an address")
cards = [
    ("1  Addresses", "IPAM, veth, routes", CYAN),
    ("2  Policy", "labels to verdicts", VIOLET),
    ("3  Service LB", "ClusterIP, NAT, DSR", BLUE),
    ("4  Observability", "flow verdicts, identities", GREEN),
    ("5  Encryption", "WireGuard, IPsec, ztunnel", AMBER),
    ("6  Edge and host", "BGP, host endpoints, L2", RED),
]
for i, (t, s, c) in enumerate(cards):
    x = 60 + (i % 3) * 370; y = 150 + (i // 3) * 160
    box(d, x, y, 340, 130, t, s, c, ts=19, ss=13)
d.text((60, 486), "One packet traversal can enforce policy, translate a service and emit a flow record.", font=F(15), fill=WHITE)
d.text((60, 516), "That is the advantage. It is also why one verifier rejection is not a feature outage.", font=F(13, False), fill=GREY)
save(img, "part3-uses.jpg")

# ---------------------------------------------------------------- p4
img, d = new()
header(d, "No fallback", "Cilium is one dataplane; Calico is a policy model with several")
panel(d, 60, 140, 470, 390, outline=BLUE, width=2)
d.text((84, 160), "Cilium", font=F(24), fill=BLUE)
d.text((84, 194), "eBPF datapath + policy on top", font=F(13, False), fill=GREY)
for i, t in enumerate(["tc programs", "XDP acceleration", "identity maps", "Hubble flows"]):
    chip(d, 84, 232 + i * 52, 250, 38, t, BLUE, 13)
d.rounded_rectangle([352, 232, 500, 424], radius=8, outline=RED, width=2, fill=(40, 22, 26))
d.text((366, 248), "no alternate", font=F(16), fill=RED)
d.text((366, 274), "engine", font=F(16), fill=RED)
d.text((366, 306), "kernel says no,", font=F(12, False), fill=GREY)
d.text((366, 326), "there is no plan B", font=F(12, False), fill=GREY)
panel(d, 610, 140, 530, 390, outline=VIOLET, width=2)
d.text((634, 160), "Calico", font=F(24), fill=VIOLET)
d.text((634, 194), "policy model, several dataplanes", font=F(13, False), fill=GREY)
for i, (t, c) in enumerate([("iptables", GREEN), ("nftables", GREEN), ("eBPF", AMBER), ("VPP", CYAN), ("Windows", CYAN)]):
    chip(d, 634, 228 + i * 52, 220, 38, t, c, 13)
d.text((880, 240), "same policy,", font=F(14), fill=WHITE)
d.text((880, 262), "different engine", font=F(14), fill=WHITE)
d.text((880, 300), "the exit hatch", font=F(14), fill=GREEN)
d.text((880, 322), "that matters", font=F(14), fill=GREEN)
d.text((60, 560), "You are choosing a failure mode, not just a feature set.", font=F(16), fill=WHITE)
save(img, "part4-alternatives.jpg")

# ---------------------------------------------------------------- p5
img, d = new()
header(d, "The verifier is the gatekeeper", "Every program is proved safe before a single packet moves")
box(d, 60, 190, 170, 90, "bytecode", "compiled C", VIOLET, ts=18, ss=12)
arrow(d, 230, 235, 300, 235, col=GREY)
panel(d, 300, 150, 420, 220, outline=AMBER, width=3)
d.text((320, 166), "kernel verifier", font=F(20), fill=AMBER)
d.text((320, 198), "abstract interpretation, every path", font=F(12, False), fill=GREY)
d.rectangle([320, 230, 700, 258], outline=(70, 80, 110), width=2, fill=(20, 24, 34))
d.rectangle([320, 230, 690, 258], fill=AMBER)
d.text((320, 270), "budget: 1,000,000 processed instructions", font=F(13), fill=WHITE)
d.text((320, 300), "over budget -> -E2BIG, no attach", font=F(13), fill=RED)
arrow(d, 720, 235, 790, 235, col=GREY)
box(d, 790, 190, 130, 90, "JIT", "native code", GREEN, ts=18, ss=12)
arrow(d, 920, 235, 990, 235, col=GREY)
box(d, 990, 178, 150, 114, "hook", "tc or XDP", CYAN, ts=18, ss=12)
panel(d, 300, 400, 570, 110, fill=(40, 22, 26), outline=RED, width=2)
d.text((320, 416), "BPF program is too large. Processed 1000001 insn", font=F(14), fill=RED)
d.text((320, 444), "the log line that looks like a node failure", font=F(12, False), fill=GREY)
d.text((60, 548), "A program that verifies on 6.8 is not proven on 5.15. It is untested there.", font=F(16), fill=WHITE)
save(img, "part5-engine.jpg")

# ---------------------------------------------------------------- p6
img, d = new()
header(d, "The failures that look like something else", "An XDP program that vanishes; a binary that outlives its cluster")
cards = [
    ("#17540", "Calico Felix removes Cilium's XDP program", "bpftool net: xdp section empty", RED),
    ("#87884", "stale cilium-cni + 05-cilium.conf", "kubelet invokes a CNI that is gone", AMBER),
    ("#13155 / #13204", "verifier cost in parsing6.h", "1,000,000+ -> 810,522 insns", VIOLET),
]
for i, (t, s, n, c) in enumerate(cards):
    x = 60 + i * 370
    box(d, x, 150, 340, 300, t, s, c, ts=24, ss=14)
    d.line([(x + 14, 300), (x + 326, 300)], fill=(52, 60, 84), width=1)
    d.text((x + 14, 316), n, font=fit(d, n, 312, 13, False), fill=GREY)
d.text((60, 486), "Every one sits in the integration layer: a shared hook, a shared directory, a shared budget.", font=F(14), fill=WHITE)
d.text((60, 516), "None is visible in kubectl get pods.", font=F(15), fill=AMBER)
save(img, "part6-edges.jpg")

# ---------------------------------------------------------------- p7
img, d = new()
header(d, "The kernel is part of your CNI", "The first and most fundamental flaw")
box(d, 60, 150, 300, 140, "Cilium / Calico", "userspace agent + policy", VIOLET, ts=19, ss=13)
d.text((74, 238), "one program set per node", font=F(12, False), fill=GREY)
d.text((74, 260), "no userspace fallback", font=F(12, False), fill=RED)
d.line([(210, 290), (210, 390)], fill=AMBER, width=3)
d.line([(196, 330), (224, 358)], fill=RED, width=4)
d.line([(224, 330), (196, 358)], fill=RED, width=4)
d.text((236, 330), "5.15", font=F(14), fill=RED)
kernband(d, 60, 390, 620, 150, "Linux kernel")
chip(d, 76, 424, 180, 34, "verifier limits", AMBER)
chip(d, 270, 424, 180, 34, "helper set", CYAN)
chip(d, 464, 424, 200, 34, "hook semantics", VIOLET)
d.text((76, 480), "not a stable ABI: version becomes part of the product", font=F(12, False), fill=GREY)
panel(d, 720, 150, 420, 250, outline=BLUE, width=2)
d.text((740, 166), "\"the CNI is not an add-on", font=F(16), fill=WHITE)
d.text((740, 190), "to the network —", font=F(16), fill=WHITE)
d.text((740, 214), "it is the network.\"", font=F(16), fill=WHITE)
d.text((740, 250), "corpus, quoted in Part 7", font=F(11, False), fill=DARKGREY)
d.text((740, 290), "3.33 is Calico's version.", font=F(15), fill=AMBER)
d.text((740, 314), "Cilium's releases are 1.x.", font=F(13, False), fill=GREY)
d.text((740, 346), "#10911: Calico, 5.15, 3.30", font=F(13), fill=RED)
d.text((60, 570), "A kernel-version regression has no safe failure mode.", font=F(16), fill=WHITE)
save(img, "part7-verifier.jpg")

# ---------------------------------------------------------------- p8
img, d = new()
header(d, "Every fix lives on the newest branch", "The kernel and CNI matrix nobody owns")
d.line([(90, 250), (1120, 250)], fill=(70, 80, 110), width=3)
tags = [("v3.30.0", 150, RED, "12 debug calls"), ("v3.31.0", 390, RED, "12"),
        ("v3.32.0", 630, AMBER, "12"), ("v3.33.0", 880, GREEN, "10 — fixed")]
for name, x, c, note in tags:
    d.ellipse([x - 9, 241, x + 9, 259], fill=c, outline=WHITE, width=1)
    d.text((x - 38, 210), name, font=F(14), fill=c)
    d.text((x - 42, 270), note, font=F(11, False), fill=GREY)
d.text((90, 312), "parsing6.h  ·  the two fixes are absent before v3.33.0", font=F(13, False), fill=GREY)
rows = [
    ("Cilium 1.20.5", "kernel >= 5.10 (4.18 RHEL 8.10)", "netkit needs 6.8", BLUE),
    ("Calico 3.33", "kernel >= 5.10 with BTF/CO-RE", "3.33.0 is the fixed line", VIOLET),
    ("Ubuntu 22.04", "5.15 GA  ·  6.8 HWE", "5.15.227 EOL upstream", AMBER),
]
for i, (a, b, c, col) in enumerate(rows):
    y = 360 + i * 78
    panel(d, 60, y, 1080, 64, outline=col, width=2, radius=8)
    d.text((76, y + 10), a, font=F(15), fill=col)
    d.text((300, y + 10), b, font=F(13, False), fill=WHITE)
    d.text((300, y + 32), c, font=F(11, False), fill=GREY)
d.text((60, 610), "The fix exists on one branch; nothing backports it for you.", font=F(14), fill=WHITE)
save(img, "part8-versions.jpg")

# ---------------------------------------------------------------- p9
img, d = new()
header(d, "Three ways a cluster loses its network", "Upgrade, XDP ownership, and an uninstall that never finished")
chains = [
    ("Upgrade", ["3.32 on 5.15", "take 3.33", "verifier -E2BIG", "loud or silent"], RED),
    ("XDP ownership", ["Cilium attaches", "Felix reconciles", "program removed", "acceleration gone"], AMBER),
    ("Uninstall", ["remove Cilium", "binary survives", "conflist sorts first", "no sandbox"], VIOLET),
]
for i, (title, steps, c) in enumerate(chains):
    x = 60 + i * 370
    panel(d, x, 150, 340, 390, outline=c, width=2)
    d.text((x + 14, 164), title, font=F(19), fill=c)
    for j, s in enumerate(steps):
        y = 204 + j * 78
        chip(d, x + 18, y, 304, 50, s, c if j < 3 else RED, 13)
        if j < 3:
            arrow(d, x + 170, y + 50, x + 170, y + 72, col=(80, 90, 120), w=2, size=6)
d.text((60, 566), "The control plane is not the source of truth. The kernel is.", font=F(15), fill=WHITE)
save(img, "part9-chain.jpg")

# ---------------------------------------------------------------- p10
img, d = new()
header(d, "Pin, test, clean", "The remediation ladder for eBPF CNIs on 5.15")
steps = [
    ("1  Inventory", "kernel + CNI pair", CYAN),
    ("2  Pin", "3.32 on 5.15", AMBER),
    ("3  Canary", "one node, verifier log", BLUE),
    ("4  Deny path", "assert the block", GREEN),
]
for i, (t, s, c) in enumerate(steps):
    x = 60 + i * 275
    box(d, x, 150, 250, 110, t, s, c, ts=18, ss=12)
    if i < 3:
        arrow(d, x + 250, 205, x + 270, 205, col=(80, 90, 120), w=2, size=6)
panel(d, 60, 300, 520, 170, outline=VIOLET, width=2)
d.text((78, 316), "One CNI per node", font=F(19), fill=VIOLET)
d.text((78, 348), "#17540 was two CNIs fighting over an XDP hook.", font=F(13, False), fill=GREY)
d.text((78, 374), "Remove the loser; verify the pins and programs.", font=F(13, False), fill=GREY)
d.text((78, 414), "xdp-diagnostics.sh shows what the kernel has.", font=F(12), fill=AMBER)
panel(d, 610, 300, 530, 170, outline=GREEN, width=2)
d.text((628, 316), "Rollback without the network", font=F(19), fill=GREEN)
d.text((628, 348), "Pre-pull the previous image on every node.", font=F(13, False), fill=GREY)
d.text((628, 374), "Keep the manifest and the boot entry.", font=F(13, False), fill=GREY)
d.text((628, 414), "A failed dataplane cannot pull its own rescue.", font=F(12), fill=AMBER)
d.text((60, 520), "The two upstream diffs close the verifier class on 3.33.", font=F(14), fill=WHITE)
d.text((60, 548), "Without the deny-path test, the residual is unknown policy state.", font=F(15), fill=WHITE)
save(img, "part10-fix.jpg")

print("generated", len(os.listdir(DIR)), "files")
print("violations:", len(VIOL))
for v in VIOL:
    print("  ", v)
