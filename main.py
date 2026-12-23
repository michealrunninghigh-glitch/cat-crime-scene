"""Cat Crime Scene: a wordless gag in one frame.

A proud orange cat sits beside the flowerpot it clearly knocked off the
shelf, half-lidded eyes slid away from the mess, a leaf stuck on its head,
soil on one paw, paw prints in the dirt, chalk outline and evidence tents
around the scene, caution tape in the foreground. No words anywhere.
Pure standard library: 2x supersampled rasterizer, zlib PNG, 1024x1024.
"""
import math, os, struct, sys, zlib

SS = 2
W = H = 1024
S = W * SS
px = bytearray(S * S * 3)

def C(hexs):
    return tuple(int(hexs[i:i+2], 16) for i in (1, 3, 5))

INK    = C("#3a2418")
WALL   = C("#f6e3c2")
WALL2  = C("#eed3a8")
FLOOR  = C("#a9743f")
FLOOR2 = C("#96622f")
RUG    = C("#1f7a72")
RUG2   = C("#175e57")
CAT    = C("#f08c2e")
CATD   = C("#d96f16")
CREAM  = C("#fff1dc")
PINK   = C("#f49bb4")
POT    = C("#c65a33")
POTD   = C("#a54424")
SOIL   = C("#4a2e1b")
SOIL2  = C("#5f3d24")
LEAF   = C("#3e9e4f")
LEAFD  = C("#2c7a3a")
TAPE   = C("#ffd21f")
CHALK  = C("#ffffff")

def span(y, x0, x1, col):
    if y < 0 or y >= S:
        return
    x0 = max(0, x0); x1 = min(S - 1, x1)
    if x1 < x0:
        return
    i = (y * S + x0) * 3
    px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    for yy in range(int(y*SS), int((y+h)*SS)):
        span(yy, int(x*SS), int((x+w)*SS)-1, col)

def poly(pts, col):
    p = [(x*SS, y*SS) for x, y in pts]
    ys = [q[1] for q in p]
    for yy in range(max(0, int(min(ys))), min(S-1, int(max(ys)))+1):
        nodes = []
        for i in range(len(p)):
            x1, y1 = p[i]; x2, y2 = p[(i+1) % len(p)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes)-1, 2):
            span(yy, int(nodes[i]), int(nodes[i+1]), col)

def ellipse(cx, cy, rx, ry, col, rot=0.0):
    pts = []
    for i in range(64):
        a = 2*math.pi*i/64
        ex, ey = rx*math.cos(a), ry*math.sin(a)
        pts.append((cx + ex*math.cos(rot) - ey*math.sin(rot),
                    cy + ex*math.sin(rot) + ey*math.cos(rot)))
    poly(pts, col)
    return pts

def circle(cx, cy, r, col):
    return ellipse(cx, cy, r, r, col)

def line(x1, y1, x2, y2, w, col):
    dx, dy = x2-x1, y2-y1
    L = math.hypot(dx, dy) or 1
    nx, ny = -dy/L*w/2, dx/L*w/2
    poly([(x1+nx, y1+ny), (x2+nx, y2+ny), (x2-nx, y2-ny), (x1-nx, y1-ny)], col)
    circle(x1, y1, w/2, col); circle(x2, y2, w/2, col)

def path(pts, w, col):
    for i in range(len(pts)-1):
        line(pts[i][0], pts[i][1], pts[i+1][0], pts[i+1][1], w, col)

def bez(p0, p1, p2, p3, w, col, n=28):
    pts = []
    for i in range(n+1):
        t = i/n; u = 1-t
        pts.append((u**3*p0[0] + 3*u*u*t*p1[0] + 3*u*t*t*p2[0] + t**3*p3[0],
                    u**3*p0[1] + 3*u*u*t*p1[1] + 3*u*t*t*p2[1] + t**3*p3[1]))
    path(pts, w, col)
    return pts

def outline(pts, w, col=INK):
    path(pts + [pts[0]], w, col)

def ell_o(cx, cy, rx, ry, col, rot=0.0, ow=7):
    pts = ellipse(cx, cy, rx, ry, col, rot)
    outline(pts[::2], ow)
    return pts

def arc(cx, cy, rx, ry, a0, a1, w, col, n=30):
    pts = [(cx + rx*math.cos(a0 + (a1-a0)*i/n),
            cy + ry*math.sin(a0 + (a1-a0)*i/n)) for i in range(n+1)]
    path(pts, w, col)

def paw_print(cx, cy, s, col, rot=0.0):
    ellipse(cx, cy, 13*s, 10*s, col, rot)
    for dx, dy in ((-16, -12), (-6, -17), (5, -17), (15, -11)):
        rx = dx*math.cos(rot) - dy*math.sin(rot)
        ry = dx*math.sin(rot) + dy*math.cos(rot)
        ellipse(cx+rx*s, cy+ry*s, 5.5*s, 7*s, col, rot)

def leaf(cx, cy, length, width, ang, col=LEAF):
    pts = []
    for i in range(25):
        t = i/24
        wdt = width * math.sin(math.pi*t) ** 0.8
        pts.append((cx + length*t*math.cos(ang) - wdt*math.sin(ang),
                    cy + length*t*math.sin(ang) + wdt*math.cos(ang)))
    for i in range(24, -1, -1):
        t = i/24
        wdt = width * math.sin(math.pi*t) ** 0.8
        pts.append((cx + length*t*math.cos(ang) + wdt*math.sin(ang),
                    cy + length*t*math.sin(ang) - wdt*math.cos(ang)))
    poly(pts, col)
    line(cx, cy, cx + length*math.cos(ang), cy + length*math.sin(ang), 3, LEAFD)

def background():
    rect(0, 0, W, 640, WALL)
    rect(0, 470, W, 170, WALL2)
    rect(0, 628, W, 16, C("#d9b57e"))
    rect(0, 644, W, 380, FLOOR)
    for y in range(690, 1024, 62):
        rect(0, y, W, 5, FLOOR2)
    for x in (140, 420, 700, 930):
        rect(x, 644, 5, 380, FLOOR2)
    # crooked picture frame, top right, clear of the ears
    fr = [(824, 56), (1004, 86), (986, 234), (806, 202)]
    poly(fr, C("#8a5a2b")); outline(fr, 8)
    inner = [(844, 78), (980, 104), (966, 210), (828, 182)]
    poly(inner, C("#bfe3ea"))
    ellipse(910, 152, 44, 22, C("#f2a03d"), 0.18)          # fish body
    poly([(868, 140), (840, 122), (846, 168)], C("#f2a03d"))
    circle(938, 144, 5, INK)
    # wall shelf the pot fell from: one empty gap, a dangling vine
    rect(64, 452, 330, 20, C("#8a5a2b"))
    outline([(64, 452), (394, 452), (394, 472), (64, 472)], 6)
    for bx, bw, bc in ((84, 34, "#c94f4f"), (122, 28, "#3e7cb1"), (154, 38, "#e9b44c")):
        rect(bx, 360, bw, 92, C(bc))
        outline([(bx, 360), (bx+bw, 360), (bx+bw, 452), (bx, 452)], 5)
    ellipse(330, 424, 30, 28, C("#7fb069"))                 # surviving small plant
    poly([(306, 424), (354, 424), (346, 452), (314, 452)], POT)
    bez((330, 404), (366, 448), (348, 500), (372, 548), 6, LEAFD)
    leaf(372, 548, 52, 20, 1.15)
    paw_print(252, 416, 0.85, C("#d9b57e"), 0.3)           # dusty paw print in the gap
    # rug
    ell_o(512, 822, 478, 158, RUG, ow=8)
    ellipse(512, 822, 428, 128, RUG2)
    ellipse(512, 822, 428, 128, RUG)

def chalk_outline():
    for i in range(40):
        if i % 2 == 0:
            a0 = 2*math.pi*i/40; a1 = 2*math.pi*(i+0.82)/40
            arc(318, 806, 292, 118, a0, a1, 7, CHALK, n=8)

def evidence_tent(cx, cy, s=1.0):
    pts = [(cx-34*s, cy), (cx, cy-58*s), (cx+34*s, cy)]
    poly(pts, TAPE); outline(pts, 6)
    poly([(cx, cy-58*s), (cx+34*s, cy), (cx+8*s, cy)], C("#e8b90e"))
    circle(cx-4*s, cy-20*s, 7*s, INK)

def flowerpot():
    # soil spill spreading from the pot mouth toward the cat
    blob = [(330, 742), (452, 726), (548, 762), (566, 806), (500, 848),
            (392, 862), (292, 838), (258, 790)]
    poly(blob, SOIL); outline(blob, 5, SOIL)
    for x, y, r in ((380, 780, 16), (462, 806, 13), (330, 816, 11),
                    (512, 782, 9), (420, 742, 8)):
        circle(x, y, r, SOIL2)
    # plant torn out by the roots, leaves splayed behind and in front
    for ang, ln in ((-2.75, 150), (-2.45, 175), (-3.05, 130), (-2.15, 120)):
        sx, sy = 352, 742
        ex, ey = sx + ln*math.cos(ang), sy + ln*math.sin(ang)*0.55
        bez((sx, sy), (sx-60, sy-38), (ex+30, ey-10), (ex, ey), 8, LEAFD)
        leaf(ex, ey, 86, 30, ang+0.5)
        leaf(ex, ey, 70, 25, ang-0.45, LEAFD)
    for i in range(6):  # exposed roots
        bez((368, 756), (410, 736+i*8), (438, 762+i*10),
            (462+((i*37) % 40), 748+i*16), 5, C("#c9a06a"))
    # overturned pot, mouth facing the cat
    body = [(128, 668), (352, 700), (368, 838), (150, 852)]
    poly(body, POT); outline(body, 8)
    poly([(150, 706), (356, 734), (360, 776), (152, 756)], POTD)
    rim = ellipse(362, 770, 34, 76, POTD)
    outline(rim[::2], 8)
    ellipse(362, 770, 22, 60, SOIL)
    ellipse(362, 752, 18, 34, SOIL2)
    bez((352, 800), (268, 842), (196, 820), (128, 862), 9, LEAFD)
    leaf(128, 862, 92, 34, 2.85)
    leaf(196, 826, 84, 30, -2.5)
    leaf(268, 848, 76, 28, 0.5, LEAFD)
    shard = [(196, 884), (258, 862), (272, 900), (214, 912)]  # broken shard
    poly(shard, POT); outline(shard, 6)
    # soil trail and paw prints marching from the pot to the cat
    for x, y, r in ((404, 884, 13), (452, 902, 10), (500, 918, 8)):
        circle(x, y, r, SOIL)
    paw_print(398, 838, 1.35, SOIL, 0.9)
    paw_print(440, 900, 1.35, SOIL, 1.25)
    leaf(806, 902, 64, 24, 0.35, LEAFD)  # one fallen leaf by the clean paw

def cat(cx=648):
    ell_o(cx, 772, 202, 158, CAT, ow=8)          # haunches
    ell_o(cx, 606, 152, 196, CAT, ow=8)          # upright chest
    ellipse(cx, 650, 96, 150, CREAM)
    poly([(cx-58, 522), (cx-28, 556), (cx, 528), (cx+28, 556), (cx+58, 522),
          (cx+40, 492), (cx-40, 492)], CREAM)    # chest fur tuft
    for dx in (-168, 168):
        arc(cx+dx, 740, 42, 74, -1.2, 1.2, 12, CATD)
    for dx in (-72, 72):                         # front legs planted
        line(cx+dx, 660, cx+dx, 856, 64, CAT)
        line(cx+dx-32, 680, cx+dx-32, 846, 7, INK)
        line(cx+dx+32, 680, cx+dx+32, 846, 7, INK)
        ell_o(cx+dx, 876, 52, 30, CAT, ow=7)
        for tx in (-18, 0, 18):
            line(cx+dx+tx, 856, cx+dx+tx, 884, 5, CATD)
    # tail curled proudly around the front paws, striped, cream tip
    bez((cx+186, 786), (cx+248, 876), (cx+56, 920), (cx-128, 900), 52, CAT)
    bez((cx+200, 772), (cx+258, 862), (cx+64, 894), (cx-116, 876), 7, INK)
    for x, y in ((cx+156, 888), (cx+80, 906), (cx+2, 908)):
        line(x, y-22, x+18, y+20, 14, CATD)
    outline(ellipse(cx-148, 896, 44, 27, CREAM, -0.25)[::2], 6)
    # soil on the paw nearest the mess: the smoking gun
    ellipse(cx-84, 862, 34, 20, SOIL, 0.4)
    ellipse(cx-58, 884, 22, 13, SOIL2, -0.3)
    circle(cx-104, 884, 9, SOIL)
    for sgn in (-1, 1):                          # ears
        ear = [(cx+sgn*118, 292), (cx+sgn*152, 138), (cx+sgn*34, 216)]
        poly(ear, CAT); outline(ear, 8)
        poly([(cx+sgn*104, 268), (cx+sgn*128, 178), (cx+sgn*58, 222)], PINK)
    ell_o(cx, 356, 156, 138, CAT, ow=8)          # head, chin lifted
    ellipse(cx, 424, 104, 74, CREAM)
    for dx in (-52, 0, 52):
        line(cx+dx, 228, cx+dx*0.8, 282, 13, CATD)
    for sgn in (-1, 1):
        line(cx+sgn*148, 372, cx+sgn*104, 384, 11, CATD)
        line(cx+sgn*142, 416, cx+sgn*102, 420, 11, CATD)
    # smug half-lidded eyes, pupils slid away from the mess
    for dx in (-64, 64):
        ell_o(cx+dx, 348, 34, 25, C("#ffffff"), ow=6)
        circle(cx+dx+16, 356, 12, INK)
        circle(cx+dx+20, 351, 4, C("#ffffff"))
        lid = [(cx+dx-36, 340), (cx+dx-20, 322), (cx+dx+20, 322),
               (cx+dx+36, 340), (cx+dx+18, 350), (cx+dx-18, 350)]
        poly(lid, CAT)
        arc(cx+dx, 344, 35, 24, math.pi*1.08, math.pi*1.92, 8, INK)
        arc(cx+dx, 306, 30, 14, math.pi*1.15, math.pi*1.85, 7, CATD)
    poly([(cx-17, 402), (cx+17, 402), (cx, 424)], C("#e56b8c"))  # nose
    outline([(cx-17, 402), (cx+17, 402), (cx, 424)], 5)
    arc(cx-20, 424, 22, 16, 0.15*math.pi, 0.95*math.pi, 7, INK)   # smug mouth
    arc(cx+20, 424, 22, 16, 0.05*math.pi, 0.85*math.pi, 7, INK)
    for sgn in (-1, 1):                          # whiskers
        for dy, tilt in ((-14, -16), (2, 0), (18, 16)):
            line(cx+sgn*66, 414+dy, cx+sgn*196, 406+dy+tilt, 5, C("#ffffff"))
    leaf(cx-58, 238, 104, 36, -2.25)             # incriminating leaf on head
    line(cx-58, 238, cx-96, 272, 6, LEAFD)

def tape(y=946):
    band = [(-10, y), (1034, y-34), (1034, y+30), (-10, y+64)]
    poly(band, TAPE); outline(band, 7)
    for x in range(-40, 1080, 92):
        yy = y - 34*(x/1024)
        poly([(x, yy+2), (x+34, yy), (x+10, yy+62), (x-24, yy+64)], INK)

def scene():
    background()
    ellipse(648, 918, 230, 44, RUG2)   # soft ground shadows
    ellipse(250, 876, 190, 40, RUG2)
    chalk_outline()
    flowerpot()
    cat(648)
    evidence_tent(438, 716)
    evidence_tent(312, 934, 0.9)
    tape()

def downsample():
    out = bytearray(W*H*3)
    for y in range(H):
        for x in range(W):
            i = (y*W+x)*3
            for ch in range(3):
                ssum = 0
                for dy in range(SS):
                    base = ((y*SS+dy)*S + x*SS)*3 + ch
                    for dx in range(SS):
                        ssum += px[base + dx*3]
                out[i+ch] = ssum // (SS*SS)
    return bytes(out)

def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag+data) & 0xffffffff)
    scan = b"".join(b"\x00" + raw[y*W*3:(y+1)*W*3] for y in range(H))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(scan, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    scene()
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    print(out, write_png(out, downsample()))
