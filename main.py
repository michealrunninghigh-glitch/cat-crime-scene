"""Cat Crime Scene: a wordless gag in one frame.

Interrogation-lamp noir: a proud orange cat sits in the spotlight beside
the cracked flowerpot it clearly knocked off the shelf -- half-lidded eyes
slid away from the mess, a leaf stuck on its head, a guilt sweat drop,
soil on one paw, a paw-print trail in the dirt, chalk outline and
dot-count evidence markers around the scene, caution tape in front.
No words anywhere. Pure standard library: 2x supersampled rasterizer,
zlib PNG, 1024x1024. Set NOIR = False for the bright daytime variant.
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


NOIR = True

def background():
    if NOIR:
        rect(0, 0, W, 600, C("#2b3d5c"))
        rect(0, 600, W, 424, C("#2c2118"))
        for y in range(660, 1024, 64):
            rect(0, y, W, 5, C("#1e150e"))
        # interrogation lamp cone over the scene
        line(612, 0, 612, 58, 10, C("#0c1424"))
        poly([(540, 112), (684, 112), (646, 52), (578, 52)], C("#e8b90e"))
        outline([(540, 112), (684, 112), (646, 52), (578, 52)], 7, C("#0c1424"))
        poly([(558, 112), (666, 112), (1010, 930), (60, 930)], C("#46587a"))
        ellipse(535, 895, 485, 125, C("#52678c"))
        circle(612, 116, 17, C("#ffe9a8"))
    else:
        rect(0, 0, W, 592, WALL)
        rect(0, 452, W, 140, WALL2)
        rect(0, 580, W, 14, C("#d9b57e"))
        rect(0, 594, W, 430, FLOOR)
        for y in range(656, 1024, 64):
            rect(0, y, W, 5, FLOOR2)
        for x in (180, 470, 760):
            rect(x, 594, 5, 430, FLOOR2)
    if not NOIR:
        # crooked clock, stopped at the moment of the crime
        ell_o(168, 128, 92, 92, C("#fff6e3"), ow=10)
        for i in range(12):
            a = 2*math.pi*i/12
            circle(168+72*math.cos(a), 128+72*math.sin(a), 6 if i % 3 else 9, INK)
        line(168, 128, 168, 74, 11, INK)
        line(168, 128, 214, 152, 9, INK)
        circle(168, 128, 10, C("#c94f4f"))
    # shelf the pot fell from: books, empty gap with dusty paw, survivor plant
    shelf_y = 392 if NOIR else 372
    rect(40, shelf_y, 408, 22, C("#8a5a2b"))
    outline([(40, shelf_y), (448, shelf_y), (448, shelf_y+22), (40, shelf_y+22)], 6)
    for bx, bw, bc, tilt in ((62, 40, "#c94f4f", 0), (106, 34, "#3e7cb1", 0),
                             (144, 44, "#e9b44c", 14)):
        pts = [(bx+tilt, shelf_y-118), (bx+bw+tilt, shelf_y-118),
               (bx+bw, shelf_y), (bx, shelf_y)]
        poly(pts, C(bc)); outline(pts, 5)
        line(bx+6+tilt, shelf_y-92, bx+bw-6+tilt, shelf_y-92, 5, CREAM)
    paw_print(268, shelf_y-46, 1.15, C("#c9a06a") if not NOIR else C("#d9c9a8"), 0.25)
    # surviving small plant, tipping toward the edge
    ellipse(398, shelf_y-66, 40, 38, C("#7fb069"))
    poly([(366, shelf_y-58), (430, shelf_y-58), (420, shelf_y), (376, shelf_y)], POT)
    outline([(366, shelf_y-58), (430, shelf_y-58), (420, shelf_y), (376, shelf_y)], 5)
    bez((398, shelf_y-88), (440, shelf_y-30), (424, shelf_y+52), (448, shelf_y+118), 7, LEAFD)
    leaf(448, shelf_y+118, 62, 24, 1.1)
    if not NOIR:
        # crooked fish picture, top right
        fr = [(838, 44), (1008, 74), (992, 216), (822, 186)]
        poly(fr, C("#8a5a2b")); outline(fr, 8)
        inner = [(858, 66), (986, 92), (974, 192), (842, 164)]
        poly(inner, C("#bfe3ea"))
        ellipse(918, 134, 42, 21, C("#f2a03d"), 0.18)
        poly([(882, 122), (856, 104), (862, 148)], C("#f2a03d"))
        circle(944, 126, 5, INK)
    # rug
    ell_o(512, 838, 505, 172, RUG, ow=8)
    ellipse(512, 838, 452, 140, RUG2)
    ellipse(512, 838, 452, 140, RUG)
    for i in range(28):  # cream stitch dashes on rug border
        a = 2*math.pi*i/28
        x, y = 512+478*math.cos(a), 838+156*math.sin(a)
        circle(x, y, 5, CREAM)

def chalk_outline():
    for i in range(18):
        if i % 2 == 0:
            a0 = math.pi*(0.09 + 0.84*i/18); a1 = math.pi*(0.09 + 0.84*(i+0.82)/18)
            arc(312, 786, 336, 164, a0, a1, 14, CHALK, n=8)

def big_paw(cx, cy, rot):
    col = C("#33200f")
    ellipse(cx, cy, 30, 24, col, rot)
    for dx, dy in ((-34, -26), (-13, -38), (12, -38), (33, -24)):
        rx = dx*math.cos(rot) - dy*math.sin(rot)
        ry = dx*math.sin(rot) + dy*math.cos(rot)
        ellipse(cx+rx, cy+ry, 11, 15, col, rot)

def evidence_tent(cx, cy, s=1.0, dots=1):
    # classic evidence marker: white front face, yellow side, dot-count = number
    front = [(cx-46*s, cy), (cx-6*s, cy-76*s), (cx+30*s, cy)]
    side = [(cx-6*s, cy-76*s), (cx+52*s, cy-58*s), (cx+52*s, cy), (cx+30*s, cy)]
    poly(side, TAPE); outline(side, 6)
    poly(front, C("#ffffff")); outline(front, 6)
    spots = {1: [(0, -26)], 2: [(-14, -20), (12, -34)],
             3: [(-16, -16), (14, -22), (-2, -44)]}[dots]
    for dx, dy in spots:
        circle(cx+(dx-8)*s, cy+dy*s, 9*s, INK)

def flowerpot():
    # soil spill: big readable mound pouring from the mouth toward the cat
    blob = [(386, 742), (506, 762), (572, 820), (548, 892), (452, 910),
            (368, 896), (330, 828)]
    poly(blob, SOIL); outline(blob, 6, SOIL)
    for x, y, r in ((430, 800, 20), (512, 846, 16), (362, 856, 14),
                    (474, 770, 11), (540, 800, 10), (404, 892, 12)):
        circle(x, y, r, SOIL2)
    for x, y in ((452, 826), (396, 782), (522, 884)):
        circle(x, y, 6, C("#c9a06a"))
    leaf(430, 700, 88, 32, -0.35, LEAFD)   # one leaf flopped over the rim
    # leaves trapped behind/under the pot
    leaf(186, 688, 118, 42, -2.45)
    leaf(282, 672, 104, 38, -2.0, LEAFD)
    leaf(96, 856, 104, 38, 2.7)
    # overturned pot, bigger, mouth facing the cat, thick rim lip
    body = [(112, 664), (396, 640), (408, 862), (124, 848)]
    poly(body, POT); outline(body, 9)
    poly([(118, 712), (400, 700), (404, 756), (122, 760)], POTD)   # band
    poly([(114, 668), (396, 644), (400, 670), (116, 696)], C("#dd7a4a"))  # highlight
    lip = [(352, 624), (424, 630), (430, 876), (358, 870)]
    poly(lip, C("#b04a28")); outline(lip, 7)
    rim = ellipse(428, 753, 40, 124, POTD)
    outline(rim[::2], 9)
    ellipse(428, 753, 27, 102, SOIL)
    ellipse(428, 720, 19, 54, SOIL2)
    base = ellipse(118, 756, 18, 94, POTD)
    outline(base[::2], 8)
    ellipse(118, 756, 10, 72, C("#a54424"))
    # crack zigzag across the body
    path([(214, 652), (246, 706), (220, 756), (262, 812), (240, 850)], 7, INK)
    path([(246, 706), (302, 726)], 5, INK)
    shard = [(196, 902), (268, 878), (286, 920), (220, 934)]
    poly(shard, POT); outline(shard, 6)
    line(214, 900, 262, 892, 5, POTD)
    # paw-print trail marching from the spill to the cat: the smoking gun
    big_paw(338, 908, 0.85)
    big_paw(448, 930, 1.1)

def tape(y=968):
    band = [(-10, y), (1034, y-30), (1034, y+34), (-10, y+64)]
    poly(band, TAPE); outline(band, 7)
    for x in range(-40, 1080, 92):
        yy = y - 30*(x/1024)
        poly([(x, yy+2), (x+34, yy), (x+10, yy+62), (x-24, yy+64)], INK)

def scene():
    background()
    ellipse(688, 922, 238, 42, RUG2)
    ellipse(262, 886, 210, 42, RUG2)
    flowerpot()
    chalk_outline()
    cat(688)
    drop = [(866 + 26*math.sin(a)*(0.55-0.45*math.cos(a)),
             306 - 40*math.cos(a)) for a in
            [2*math.pi*i/28 for i in range(28)]]
    poly(drop, C("#7fd4f2")); outline(drop[::2], 6)
    evidence_tent(492, 692, 1.05, dots=1)
    evidence_tent(142, 936, 0.95, dots=2)
    tape()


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
