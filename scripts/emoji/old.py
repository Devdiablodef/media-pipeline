"""Нынешний набор WinDrop (44): те же сюжеты и движения, но в векторе и в одной манере."""
import math
from lot import *
E = {}
def emo(name, dur):
    def w(f): E[name] = build(name, dur, *f()); return f
    return w


# ── Кристалл
GL, GA, GB_, GR, GD, g1, g2 = (34, 208), (130, 80), (382, 80), (478, 208), (256, 454), (194, 208), (318, 208)
GEM = poly(GL, GA, GB_, GR, GD)
FACETS = (((GL, GA, g1), "#7FE6FF"), ((GA, GB_, g2, g1), "#D8F9FF"), ((GB_, GR, g2), "#5ACBF8"), ((GL, g1, GD), "#2DB8F5"), ((g1, g2, GD), "#7CE0FF"), ((g2, GR, GD), "#1287D6"))
def gem(outline=True, lines="#0E6FB3"):
    return G(ink(GEM) if outline else None, S(GEM, fill("#2DB8F5")), *[S(poly(*p), stroke(lines, 4, 55), fill(c)) for p, c in FACETS],
             S(poly((92, 178), (142, 111), closed=False), stroke("#FFFFFF", 13, 95)))
def mini(x, y, k, **t): return G(gem(), p=(x, y), a=(256, 262), s=k, **t)


@emo("gem", 3)
def _():
    return [G(G(gem(), shine(GEM, 1.55, .6, power=.75), at=(256, 262), s=95), at=(256, 262), r=K((0, 0), (.45, -6), (1.1, 6), (1.7, -3), (2.2, 0), (3, 0)), s=K((0, 96), (.75, 101), (1.5, 96), (2.25, 100), (3, 96))),
            spark(432, 84, 62, .35, .7), spark(76, 330, 46, .75, .6), spark(404, 356, 38, 2.15, .6)]


# ── Символы и стрелки: прыжок с пружиной
def hop(*kids, base=430, h=46, t=0., T=2., extra=None):
    y = K((0, (0, 0)), (.18, (0, 0), "out"), (.42, (0, -h), "into"), (.66, (0, 0)), (.8, (0, -h * .22), "io"), (.94, (0, 0)), (T, (0, 0)))
    s = K((0, (100, 100)), (.16, (108, 88), "out"), (.3, (94, 107)), (.5, (97, 103), "into"), (.68, (109, 88), "out"), (.86, (98, 102)), (1, (100, 100)), (T, (100, 100)))
    return G(G(*kids, at=(256, base), s=s), p=y)

for nm, ch in (("dollar", "$"), ("rub", "₽")):
    P_ = text(ch, 396, 250, 262)
    E[nm] = build(nm, 2, hop(sticker(P_, "y", bev=22, hi=8, sheen=dict(t0=1.15, dur=.5, end=2)), base=bounds(P_)[3], h=40))

ARW = poly((184, 74), (328, 74), (328, 262), (446, 262), (256, 446), (66, 262), (184, 262))
def arrow(rot, d):
    pth = move(ARW, rot=rot, about=(256, 256)); dx, dy = d
    k = lambda q: (dx * q, dy * q)
    return build("a", 2, G(sticker(pth, "y", bev=22, hi=8, rnd=16, sheen=dict(t0=1.1, dur=.5, end=2)), p=K((0, k(0)), (.22, k(-16), "out"), (.45, k(26)), (.7, k(-6)), (.88, k(14)), (1.08, k(0)), (2, k(0)))))
for nm, rot, d in (("down", 0, (0, 1)), ("left", 90, (-1, 0)), ("up", 180, (0, -1)), ("right", -90, (1, 0))): E[nm] = arrow(rot, d)


@emo("percent", 3)
def _():
    st, pc = spikes(256, 256, 236, 176, 16), text("%", 250, 252, 250)
    a = 360 / 16
    # объём и контур не крутятся вместе со звездой: крутится каждая копия
    r = K((0, 0, "lin"), (3, a)); lay = lambda q, *f: G(S(st, *f), at=(256, 256), r=r, p=q)
    return [G(*[lay(q, stroke(INK, 34), fill(INK)) for q in ((0, 0), (6, 14), (12, 30))], *[lay((0, y), fill(C["y"][2])) for y in (16, 8)], lay((0, 0), fill(C["y"][0])), lay((0, 7), fill("#FFE000")),
              at=(256, 256), s=95),
            G(sticker(pc, "p", bev=14, hi=5, w=17, off=(6, 8)), at=(256, 256), s=K((0, 100), (.25, 90, "back"), (.6, 112), (.95, 100), (1.5, 100), (1.75, 90, "back"), (2.1, 112), (2.45, 100), (3, 100)), r=K((0, -4), (1.5, 6), (3, -4))),
            spark(424, 92, 50, .35, .6), spark(92, 412, 44, 1.9, .6)]


@emo("crown", 2.6)
def _():
    cr = poly((74, 398), (52, 196), (166, 296), (256, 128), (346, 296), (460, 196), (438, 398)); band = rect(66, 382, 380, 78, 16)
    balls = [(50, 178, 27), (256, 104, 31), (462, 178, 27)]
    sil = [cr, band, *[ell(x, y, r) for x, y, r in balls]]
    jew = lambda x, c, l, r=19: G(S(ell(x, 424, r + 6), fill(INK)), S(ell(x, 424, r), fill(c)), S(ell(x - 6, 417, 6), fill(l)))
    g = G(*[ink(q, deep=14) for q in sil], body(cr, "y", 12, 8, 6), shine(cr, 1.3, .5, end=2.6), G(S(band, stroke(INK, 14), fill(INK)), body(band, "o", 12, 6)),
          jew(146, "#3AD4FF", "#D8F9FF"), jew(256, "#FF3B5C", "#FFC0C8", 23), jew(366, "#3AD4FF", "#D8F9FF"), *[G(S(ell(x, y, r + 7), fill(INK)), body(ell(x, y, r), "gold", 8, 5)) for x, y, r in balls])
    return [hop(g, base=470, h=22, T=2.6), spark(420, 110, 48, .95, .6, end=2.6), spark(110, 118, 40, 1.8, .6, end=2.6)]


# ── Монета: крутится за счёт ширины овала, контур не сплющивается
def coinflip(front, back, turns, T, r=196, cx=250, cy=250, hold=None):
    """turns — ключи (сек, градусы, плавность). Лица меняются на ребре."""
    ks, faces = [], ([], [])
    steps = []
    for (t0, a0, e), (t1, a1, _) in zip(turns, turns[1:]):
        m = max(1, round(abs(a1 - a0) / 15)); 
        for i in range(m):
            u = i / m; steps.append((t0 + (t1 - t0) * u, a0 + (a1 - a0) * (u if e == "lin" else (1 - (1 - u) ** 2.4) if e == "out" else (u * u * (3 - 2 * u)))))
    steps.append((turns[-1][0], turns[-1][1]))
    w = lambda a: abs(math.cos(math.radians(a)))
    size = lambda q, dy=0: K(*[(t, (max(10, 2 * q * w(a)), 2 * q), "lin") for t, a in steps])
    vis = lambda k: K(*[(t, 100 if (math.cos(math.radians(a + .01)) > 0) == (k == 0) else 0, "hold") for t, a in steps])
    sq = K(*[(t, (100 * w(a), 100), "lin") for t, a in steps])
    th = K(*[(t, (cx + 26 * math.sin(math.radians(a)) * (1 if math.cos(math.radians(a)) >= 0 else -1), cy + 10), "lin") for t, a in steps])
    o = lambda s, p, *f: S(oval(p, s), *f)
    return G(*[o(size(r), q, stroke(INK, 2 * W), fill(INK)) for q in ((cx, cy), (cx + 7, cy + 13), (cx + 13, cy + 26))], o(size(r), (cx, cy + 14), fill("#B97A00")), o(size(r), (cx, cy + 7), fill("#B97A00")), o(size(r), (cx, cy), fill("#FFF08A")), o(size(r - 3), (cx, cy + 5), fill("#FFD21A")),
             o(size(r * .80), (cx, cy + 3), fill("#D99A00")), o(size(r * .76), (cx, cy + 6), fill("#FFC414")),
             *[G(f, at=(cx, cy), s=sq, o=vis(k)) for k, f in enumerate((front, back))],
             G(S(svg(f"M{cx - r * .82},{cy - r * .28} A{r * .87},{r * .87} 0 0 1 {cx - r * .2},{cy - r * .84}"), stroke("#FFFFFF", 15, 85)), S(ell(cx + r * .02, cy - r * .86, 7), fill("#FFFFFF", 85)), at=(cx, cy), s=sq))
def face(ch, c="#B65C00", l="#FFE67A"): P_ = text(ch, 250, 250, 254); return G(S(P_, fill(l), p=(0, 7)), S(P_, fill(c)))
GEMF = G(S(GEM, stroke("#8A5200", 34), fill("#8A5200")), gem(False), p=(250, 256), a=(256, 262), s=42)

E["coin2"] = build("coin2", 2.8, coinflip(face("₽"), face("₽"), [(0, 0, "io"), (1.2, 540 + 180, "io"), (2.8, 720, "lin")], 2.8), shine(ell(250, 252, 190), 1.5, .6, power=.85, end=2.8), spark(414, 100, 56, 1.35, .6, end=2.8), spark(100, 388, 42, 2.0, .6, end=2.8))
E["coin"] = build("coin", 3, coinflip(face("₽", "#3A2400"), GEMF, [(0, 0, "hold"), (.35, 0, "io"), (1.15, 180, "io"), (1.85, 180, "io"), (2.65, 360, "io"), (3, 360, "lin")], 3), spark(424, 104, 58, 1.0, .6), spark(92, 392, 44, 1.5, .6), spark(420, 392, 40, 2.4, .55))


# ── Колесо
SEG = ("#FFD60A", "#FF3D8E", "#2E6BFF", "#27C267", "#7B3DF5", "#FF8A1F", "#3AD4FF")
def disc(cx, cy, r, segs, icons, spin, wob=0):
    k = len(segs); a = 360 / k; ro = ell(cx, cy, r)
    return G(ink(ro, deep=10), S(ro, fill("#C98700"), p=(0, 10)), S(ro, fill("#FFF08A")), S(ell(cx, cy + 4, r - 3), fill("#FFD21A")), S(ell(cx, cy, r * .865), fill(INK)),
             G(*[S(pie(cx, cy, r * .84, a * i, a * (i + 1)), stroke(INK, 7), fill(c)) for i, c in enumerate(segs)], *[G(ic, at=(cx, cy), r=a * (i + .5)) for i, ic in enumerate(icons)], at=(cx, cy), r=spin),
             S(pie(cx, cy, r * .84, 270, 360), fill("#FFFFFF", 16)), S(ell(cx, cy, r * .22 + 8), fill(INK)), body(ell(cx, cy, r * .22), "gold", 7, 6))
def pointer(cx, y, spin_t, T, s=1.0):
    p = poly((cx - 44 * s, y), (cx + 44 * s, y), (cx, y + 96 * s))
    tick = [(0, 0)] + [(q, v) for i in range(int(spin_t / .16)) for q, v in ((.08 + i * .16, 15 * (1 - i * .16 / spin_t * .6)), (.16 + i * .16, 0))] + [(T, 0)]
    return G(sticker(p, "r", bev=0, hi=6, rnd=10, w=16, off=(6, 8)), at=(cx, y + 10), r=K(*tick))
SPIN = lambda T, a=720: K((0, 0, (.35, 0, .12, 1)), (T * .8, a, "lin"), (T, a))

E["wheel"] = build("wheel", 3, disc(250, 270, 204, SEG[:7], [], SPIN(3, 360 * 3)), pointer(250, 22, 1.9, 3), spark(436, 110, 54, 2.35, .6), spark(74, 420, 44, 2.45, .5))

def star5(cx, cy, r): return spikes(cx, cy, r, r * .5, 5)
def gif_ic(cx, cy, s): return G(S(rect(cx - 26, cy - 14, 52, 42, 5), stroke(INK, 10), fill("#FF3D8E")), S(rect(cx - 31, cy - 24, 62, 18, 5), stroke(INK, 10), fill("#FF6FAA")), S(rect(cx - 6, cy - 22, 12, 48), fill("#FFD60A")), at=(cx, cy), s=s)
def coin_ic(cx, cy, r): return G(S(ell(cx, cy, r), stroke(INK, 10), fill("#FFC414")), S(ell(cx - r * .3, cy - r * .3, r * .3), fill("#FFF6C0")))
@emo("wheel_prizes", 3)
def _():
    cx, cy, r = 250, 236, 186; y = cy - r * .54
    ic = [gif_ic(cx, y, 92) if i % 3 == 0 else coin_ic(cx, y, 27) if i % 3 == 1 else S(star5(cx, y, 34), stroke(INK, 10), fill("#FFFFFF")) for i in range(6)]
    fly = lambda x, y1, r_, t0: G(coin_ic(0, 0, r_), p=K((0, (cx, cy), "hold"), (t0, (cx + (x - cx) * .45, cy - 40), "out"), (t0 + .3, (x, y1), "into"), (min(2.98, t0 + .62), (x + (x - cx) * .12, y1 + 90), "hold"), (3, (cx, cy))), o=K((0, 0, "hold"), (t0, 100, "hold"), (t0 + .45, 100, "lin"), (min(2.98, t0 + .62), 0, "hold"), (3, 0)))
    st = rect(96, 440, 308, 46, 16)
    return [sticker(poly((206, 380), (294, 380), (322, 446), (178, 446)), "o", bev=0, hi=0), sticker(st, "o", bev=12, hi=6), disc(cx, cy, r, ("#FF3D8E", "#2E6BFF", "#27C267", "#7B3DF5", "#FF8A1F", "#3AD4FF"), ic, SPIN(3, 720)), pointer(cx, 14, 1.9, 3, .92),
            fly(76, 92, 30, 2.3), fly(430, 100, 34, 2.32), fly(64, 262, 24, 2.38), fly(442, 272, 26, 2.36), spark(420, 60, 46, 2.3, .6), spark(70, 160, 40, 2.36, .55)]


# ── Коробки
def box(cx, y, w, h, c, rib="p"):
    b = rect(cx - w / 2, y, w, h, 12); rb = rect(cx - w * .1, y + 4, w * .2, h - 2, 0)
    return G(ink(b, deep=12), body(b, c, 16, 0), S(rect(cx - w / 2, y, w, 26), fill(C[c][2], 70)), S(rb, fill(C[rib][1])), S(rect(cx - w * .1, y + h - 14, w * .2, 28), fill(C[rib][2])), S(rect(cx - w * .1 - 8, y + 6, 8, h + 6), fill(INK)), S(rect(cx + w * .1, y + 6, 8, h + 6), fill(INK)))
BOW = svg("M0,0 C-34,-74 -112,-92 -126,-46 C-136,-10 -66,14 0,0Z")
def lid(cx, y, w, h, c, rib="p", bow=1.0):
    l = rect(cx - w / 2, y, w, h, 12); lb = move(BOW, cx, y - 6, bow); rbw = move(BOW, cx, y - 6, -bow, bow); kn = ell(cx, y - 18 * bow, 24 * bow, 22 * bow)
    return G(ink(l, deep=12), ink(lb), ink(rbw), S(rect(cx - w * .1, y, w * .2, h), fill(INK)), body(l, c, 12, 6), S(rect(cx - w * .1 - 8, y + 2, w * .2 + 16, h + 10), fill(INK)), S(rect(cx - w * .1, y + 2, w * .2, h + 10), fill(C[rib][1])),
             *[G(S(q, stroke(INK, 14), fill(INK)), body(q, rib, 8, 6)) for q in (lb, rbw)], *[S(move(svg("M-34,-18 C-56,-38 -84,-50 -98,-38"), cx, y - 6, sx, bow), stroke(C[rib][2], 9)) for sx in (bow, -bow)], G(S(kn, stroke(INK, 15), fill(INK)), body(kn, rib, 6, 5)))
@emo("gift2", 2.8)
def _():
    t = 2.8
    return [G(G(box(250, 256, 292, 208, "y")), G(lid(250, 204, 356, 66, "y"), at=(400, 270), p=K((0, (0, 0)), (.3, (0, 0), "out"), (.55, (0, -44), "io"), (.8, (0, -30), "into"), (1.0, (0, 0)), (t, (0, 0))), r=K((0, 0), (.3, 0, "out"), (.55, 11), (.72, 4), (1.0, 0), (t, 0))),
              at=(250, 470), r=K((0, 0), (.12, -5), (.28, 5), (.42, -3), (.6, 0), (1.5, 0), (1.62, 4), (1.76, -4), (1.9, 2), (2.05, 0), (t, 0)), s=K((0, (100, 100)), (.2, (105, 93), "out"), (.5, (97, 104)), (1.0, (105, 94), "out"), (1.2, (100, 100)), (t, (100, 100)))),
            spark(424, 124, 50, .5, .6, end=t), spark(86, 170, 42, .62, .6, end=t), spark(430, 330, 38, 1.8, .6, end=t)]


@emo("chest", 2.8)
def _():
    T = 2.8; wood = "b"
    top, bot = svg("M66,196 L66,128 C66,72 98,52 146,52 L354,52 C402,52 434,72 434,128 L434,196Z"), rect(50, 270, 400, 190, 14)
    strap = lambda x, y, w, h: G(S(rect(x - 7, y, w + 14, h), fill(INK)), S(rect(x, y, w, h), fill("#FFD21A")), S(rect(x, y, w * .3, h), fill("#FFEE84")))
    coins = [(108, 254, 34), (174, 238, 40), (246, 244, 40), (312, 250, 38), (376, 258, 34)]
    lidg = G(ink(top, deep=6), body(top, wood, 0, 9), S(rect(66, 160, 368, 36), fill(C[wood][2])), strap(110, 54, 40, 142), strap(350, 54, 40, 142))
    glow = S(ell(250, 230, 190, 60), grad([(0, "#FFE96B", .9), (1, "#FFE96B", 0)], (250, 230), (420, 230), True))
    heap = G(*[G(S(ell(x, y, r + 8, r * .72 + 8), fill(INK)), S(ell(x, y + 5, r, r * .72), fill("#C98700")), S(ell(x, y, r, r * .72), fill("#FFD21A")), S(ell(x - 4, y - 5, r * .55, r * .3), fill("#FFF08A"))) for x, y, r in coins])
    lock = G(S(rect(212, 280, 76, 92, 18), stroke(INK, 16), fill(INK)), body(rect(212, 280, 76, 92, 18), "gold", 8, 6), S(ell(250, 318, 13), fill(INK)), S(poly((243, 322), (257, 322), (261, 352), (239, 352)), fill(INK)))
    chest = G(ink(rect(66, 190, 368, 90), deep=0), S(rect(66, 190, 368, 90), fill("#3A1C08")), G(lidg, at=(250, 200), p=K((0, (0, 0)), (.35, (0, 0), "out"), (.6, (0, -14), "io"), (.95, (0, 0)), (T, (0, 0)))), glow, heap,
              G(mini(352, 210, 34), at=(352, 236), p=K((0, (0, 0)), (.35, (0, 0), "out"), (.62, (4, -62), "into"), (.95, (0, 0)), (1.08, (0, -8)), (1.2, (0, 0)), (T, (0, 0))), r=K((0, 14), (.62, -10), (.95, 14), (T, 14))),
              ink(bot, deep=12), body(bot, wood, 16, 8), S(rect(50, 334, 400, 7), fill(C[wood][2])), S(rect(50, 398, 400, 7), fill(C[wood][2])), strap(92, 272, 44, 202), strap(364, 272, 44, 202), lock, shine(bot, 1.7, .55, power=.5, end=T))
    return [G(chest, at=(250, 470), s=K((0, (100, 100)), (.2, (106, 92), "out"), (.45, (97, 105), "into"), (.95, (105, 94), "out"), (1.15, (100, 100)), (T, (100, 100))), r=K((0, 0), (.3, 0), (.5, 3), (.75, -2), (.95, 0), (T, 0)), p=K((0, (0, 0)), (.22, (0, 0), "out"), (.5, (0, -16), "into"), (.92, (0, 0)), (T, (0, 0)))),
            spark(98, 92, 50, .55, .6, end=T), spark(438, 104, 46, .7, .6, end=T), spark(236, 170, 36, 1.5, .6, end=T)]


# ── Слова из нескольких эмодзи: одна сцена на всех, каждый эмодзи — своё окно 512 px
def word(names, letters, T, y0=236):
    """letters: [(контур или 'gem', цвет, x-центр)] в общих координатах слова."""
    for k, nm in enumerate(names):
        inks, faces, X = [], [], -512 * k
        for i, (pth, c, b) in enumerate(letters):
            if b[2] + X < -70 or b[0] + X > 582: continue
            t = .15 + .07 * i
            hp = K((0, (0, 0)), (t, (0, 0), "out"), (t + .2, (0, -40), "into"), (t + .42, (0, 0), "out"), (t + .52, (0, -8), "io"), (t + .64, (0, 0)), (T, (0, 0)))
            q = move(pth, X)
            if c == "gem":
                gx, gy, gk = (b[0] + b[2]) / 2 + X, (b[1] + b[3]) / 2, ((b[2] - b[0]) / 4.44, (b[3] - b[1]) / 3.74)
                inks.append(G(ink(q), p=hp)); faces.append(G(G(gem(False), p=(gx, gy), a=(256, 267), s=gk), p=hp))
            else:
                inks.append(G(ink(q, deep=20), p=hp)); faces.append(G(body(q, c, 24, 7), shine(q, 1.35, .75, x=(100 + X, letters[-1][2][2] + X), w=260, power=.8, end=T), p=hp))
        E[nm] = build(nm, T, *inks, *faces)
def layout(s, size, x0, cy, colors, track=0):
    gl = text(s, size, 0, 0, track=track, each=True); L = bounds(sum(gl, []))
    gl = [move(g, x0 - L[0], cy - (L[1] + L[3]) / 2) for g in gl]; return [[g, c, bounds(g)] for g, c in zip(gl, colors)]
lw = layout("WINDROP", 412, 322, 236, "yyywwww", -9)
b = lw[5][2]; cx, cy, w_ = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2 + 8, (b[2] - b[0]) * 1.12
gm = move(GEM, cx - 256, cy - 267); gm = move(gm, sx=w_ / 444, sy=(b[3] - b[1] + 14) / 374, about=(cx, cy)); lw[5] = [gm, "gem", bounds(gm)]
word([f"logo{i}" for i in range(1, 6)], lw, 2.7)
word([f"sale{i}" for i in range(1, 4)], layout("SALE", 424, 210, 236, "pppp", -14), 2.7)
word([f"d247_{i}" for i in range(1, 4)], layout("24/7", 424, 230, 236, "yywy", -7), 2.7)


# ── Ракета
@emo("rocket", 2)
def _():
    T = 2
    bod = svg("M0,-206 C58,-160 86,-88 86,-6 L74,96 L-74,96 L-86,-6 C-86,-88 -58,-160 0,-206Z"); nose = svg("M0,-206 C36,-177 61,-140 74,-94 C28,-78 -28,-78 -74,-94 C-61,-140 -36,-177 0,-206Z")
    finl = svg("M-82,6 C-138,38 -160,96 -150,158 L-72,112Z"); finr = move(finl, sx=-1, sy=1); mid = rect(-17, 34, 34, 100, 15)
    fl = lambda a, b, w: svg(f"M{-w},92 C{-w * 1.15},{92 + a * .45} {-w * .5},{92 + a * .7} {b},{92 + a} C{w * .5},{92 + a * .7} {w * 1.15},{92 + a * .45} {w},92Z")
    fk = lambda w, *q: K(*[(i * T / (len(q) - 1), fl(a, b, w), "io") for i, (a, b) in enumerate(q)])
    q1, q2 = ((128, 0), (158, 10), (118, -8), (166, -6), (124, 8), (154, 0), (128, 0)), ((78, 0), (100, 6), (70, -5), (104, -4), (74, 5), (96, 0), (78, 0))
    F1, F2 = fk(56, *q1), fk(32, *q2)
    r = G(S(F1, stroke(INK, 38), fill(INK)), S(F1, stroke(INK, 38), fill(INK), p=(8, 8)), *[ink(q, off=(3, 19)) for q in (bod, finl, finr)], S(F1, fill("#FF6A1A")), S(F2, fill("#FFE04A")),
          body(finl, "v", 0, 6), body(finr, ("#8B45FF", "#6A26E0", "#4A12B0"), 0, 0), S(bod, fill("#FFFFFF")), S(svg("M30,-174 C66,-130 86,-70 86,-6 L74,96 L22,96 C48,20 52,-90 30,-174Z"), fill("#CFD3EA")), S(rect(-76, 74, 152, 22), fill("#AEB4D4")),
          S(nose, stroke(INK, 0), fill("#FF3D8E")), S(svg("M18,-191 C44,-166 64,-134 74,-94 C58,-88 44,-85 30,-84 C44,-120 38,-160 18,-191Z"), fill("#C41F66")), S(svg("M-74,-94 C-28,-78 28,-78 74,-94", ), stroke(INK, 11)),
          S(ell(0, -18, 50), fill(INK)), S(ell(0, -18, 39), fill("#FFFFFF")), S(ell(0, -18, 33), fill("#1596D6")), S(ell(0, -14, 31), fill("#3AD4FF")), S(svg("M-20,-24 A24,24 0 0 1 2,-41"), stroke("#FFFFFF", 8)),
          G(S(mid, stroke(INK, 20), fill(INK)), body(mid, "v", 6, 5)))
    lines = []
    for x, y, L, t0 in ((96, 118, 78, .0), (420, 300, 92, .35), (60, 300, 60, .7), (330, 440, 74, 1.05), (210, 60, 56, 1.4)):
        go = K((0, (x + 150, y - 150), "hold"), (t0, (x + 150, y - 150), "lin"), (t0 + .5, (x - 170, y + 170), "hold"), (T, (x - 170, y + 170)))
        lines.append(S(poly((0, 0), (-L, L), closed=False), stroke("#FFFFFF", 13), p=go, o=K((0, 0, "hold"), (t0, 0, "lin"), (t0 + .12, 100), (t0 + .38, 100, "lin"), (t0 + .5, 0, "hold"), (T, 0))))
    shake = K(*[(i * T / 16, (3.5 * math.sin(i * 2.4), 3.5 * math.cos(i * 3.1)) if 0 < i < 16 else (0, 0), "io") for i in range(17)])
    return [*lines, G(G(r, p=shake), p=K((0, (276, 238)), (T / 2, (290, 224)), (T, (276, 238))), r=45, s=103)]


# ── Подарок, который открывается
@emo("gift", 3)
def _():
    T = 3; rays = G(*[S(pie(250, 252, 246, a, a + 11), grad([(0, "#FFF3A6", 1), (.7, "#FFD21A", .9), (1, "#FFD21A", 0)], (250, 252), (250, 12), True)) for a in range(-100, 100, 22)], at=(250, 252), r=K((0, -8), (T, 14)), s=K((0, 0, "hold"), (.62, 0, "back"), (.95, 100), (2.45, 100, "into"), (2.65, 0, "hold"), (T, 0)))
    up = K((0, (0, 0)), (.5, (0, 0), "out"), (.8, (16, -88), "io"), (1.25, (14, -78)), (1.8, (16, -87)), (2.35, (14, -80), "into"), (2.65, (0, 0)), (T, (0, 0)))
    return [G(rays, G(S(rect(120, 236, 260, 40), fill("#7A4B00"))), G(box(250, 256, 296, 206, "y")), G(lid(250, 206, 354, 64, "y", bow=.86), at=(250, 250), p=up, r=K((0, 0), (.5, 0, "out"), (.8, -14), (1.25, -9), (1.8, -14), (2.35, -10, "into"), (2.65, 0), (T, 0))),
              at=(250, 470), r=K((0, 0), (.1, -4), (.22, 4), (.34, -4), (.46, 0), (T, 0)), s=K((0, (100, 100)), (.44, (106, 91), "out"), (.72, (96, 104)), (1, (100, 100)), (2.6, (100, 100)), (2.72, (105, 94)), (T, (100, 100)))),
            spark(84, 150, 44, .8, .6), spark(424, 176, 48, 1.1, .6), spark(100, 214, 34, 1.75, .55), spark(404, 92, 38, 1.9, .5)]


# ── Огонь DROP
@emo("fire", 2)
def _():
    T = 2
    def F(a=0, b=0, c=0): return svg(f"M{262 + a},{30 + b} C{250 + a},{104 + b} {322 + c},{140} {372 + c},{204} C{432 + c},{282} {430},{372} {376},{424} C{330},{466} {272},{474} {250},{474} C{180},{474} {118},{440} {92},{384} C{62},{318} {84},{250} {122 - c},{206} C{132 - c},{244} {150},{262} {176},{266} C{160 + a * .4},{180} {190 + a},{96 + b} {262 + a},{30 + b}Z")
    def Y(a=0, b=0): return svg(f"M{262 + a},{232 + b} C{262 + a},{272} {330},{290} {346},{352} C{360},{412} {312},{452} {252},{452} C{192},{452} {146},{414} {156},{354} C{162},{322} {184 + a},{306} {196 + a},{286} C{204},{304} {216},{312} {228},{310} C{226},{280} {240 + a},{252 + b} {262 + a},{232 + b}Z")
    q = ((0, 0, 0), (16, 10, 6), (-12, -4, -4), (14, 6, 4), (-8, 8, -5), (0, 0, 0)); f = K(*[(i * T / 5, F(*v), "io") for i, v in enumerate(q)]); y = K(*[(i * T / 5, Y(v[0] * .8, v[1]), "io") for i, v in enumerate(((0, 0), (-12, 8), (10, -4), (-9, 6), (8, 2), (0, 0)))])
    st = (stroke(INK, 2 * W), fill(INK)); sp = []
    for x, y0, r, t0 in ((116, 190, 11, 0), (392, 170, 13, .5), (330, 92, 9, .95), (170, 120, 10, 1.3)):
        sp.append(G(S(ell(0, 0, r + 6), fill(INK)), S(ell(0, 0, r), fill("#FFD60A")), p=K((0, (x, y0), "hold"), (t0, (x, y0), "out"), (t0 + .65, (x + 14, y0 - 110), "hold"), (T, (x, y0))), s=K((0, 0, "hold"), (t0, 0, "out"), (t0 + .15, 100, "lin"), (t0 + .65, 0, "hold"), (T, 0))))
    tx = text("DROP", 86, 252, 400, italic=True)
    return [*sp, G(S(f, *st), S(f, *st, p=OFF), S(f, *st, p=(6, 8)), S(f, fill("#B81220")), S(f, grad([(0, "#FF8A1F", 1), (.55, "#FF4A1F", 1), (1, "#FF2F2F", 1)], (0, 40), (0, 470)), at=(256, 474), s=(97, 97.5)),
                   S(y, fill("#FF8A1F"), at=(252, 452), s=(107, 106)), S(y, grad([(0, "#FFF08A", 1), (.6, "#FFD60A", 1), (1, "#FFC414", 1)], (0, 240), (0, 452))), G(S(tx, stroke("#FFFFFF", 0), fill(INK))), at=(256, 474), s=K((0, (100, 100)), (.5, (98, 103)), (1, (101, 98)), (1.5, (98.5, 102)), (T, (100, 100))))]


# ── Плашки со словом
def plaque(s, c, tc, size, w, tilt, anim, T=3, tshade=None, h=208, sheen=1.45):
    pl = rect(256 - w / 2, 256 - h / 2, w, h, 46); inn = rect(256 - w / 2 + 17, 256 - h / 2 + 17, w - 34, h - 38, 32); tx = text(s, size, 252, 252, italic=True)
    g = G(ink(pl, deep=20), body(pl, c, 24, 8), S(inn, stroke("#FFFFFF", 6, 55)), S(tx, fill(tshade or C[c][2]), p=(0, 9)) if tc == INK else G(S(tx, stroke(INK, 26), fill(INK)), S(tx, stroke(INK, 26), fill(INK), p=(5, 11)), S(tx, fill("#BFC0D6"), p=(0, 8))), S(tx, fill(tc)), shine(pl, sheen, .55, power=.7, end=T))
    return G(g, at=(256, 256), **{"r": tilt, **anim})
beat = lambda T, k=9: K((0, 100), (.2, 100 - k * .5, "out"), (.42, 100 + k), (.7, 98, "io"), (.95, 100), (T / 2, 100), (T / 2 + .2, 100 - k * .5, "out"), (T / 2 + .42, 100 + k), (T / 2 + .7, 98), (T / 2 + .95, 100), (T, 100))
E["win"] = build("win", 3, plaque("WIN", "y", INK, 164, 424, 0, dict(s=beat(3), r=K((0, -9), (1.5, -4), (3, -9)))), spark(448, 128, 48, .5, .6), spark(66, 392, 42, 2.0, .6))
E["x100"] = build("x100", 3, plaque("x100", "o", INK, 134, 436, 0, dict(s=beat(3), r=K((0, 8), (1.5, 4), (3, 8)))), spark(70, 126, 46, .5, .6), spark(444, 398, 42, 2.0, .6))
E["gg"] = build("gg", 3, plaque("GG", "p", "#FFFFFF", 206, 384, 0, dict(r=K((0, 5), (.4, 15), (1.05, -9), (1.6, 11), (2.15, -4), (2.6, 7), (3, 5)), s=94), h=262))
E["izi"] = build("izi", 3, plaque("ИЗИ", "c", INK, 152, 430, 0, dict(p=K((0, (0, 0)), (.75, (0, -20)), (1.5, (0, 0)), (2.25, (0, 14)), (3, (0, 0))), r=K((0, 1), (.9, -9), (2.1, 5), (3, 1)))))
def _okup():
    T = 3; pl = plaque("ОКУП", "g", INK, 122, 440, 0, {}, T, sheen=.8)
    ring = S(ell(256, 256, 150, 80), stroke("#9CF7BC", K((0, 0, "hold"), (2.2, 34, "out"), (2.66, 0, "hold"), (T, 0))), at=(256, 256), s=K((0, 60, "hold"), (2.2, 90, "out"), (2.66, 172, "hold"), (T, 172)))
    pop = K((0, 100), (1.6, 100, "into"), (1.8, 0, "hold"), (1.9, 150, "into"), (2.2, 92, "out"), (2.36, 106, "io"), (2.52, 98), (2.68, 100), (T, 100))
    return build("okup", T, ring, G(pl, at=(256, 256), s=pop, r=K((0, -6), (1.6, -6, "into"), (1.8, 10, "hold"), (1.9, -26, "into"), (2.2, -6), (T, -6)), o=K((0, 100, "hold"), (1.8, 0, "hold"), (1.9, 0, "out"), (2.02, 100, "hold"), (T, 100))), spark(446, 128, 48, 2.3, .6), spark(76, 388, 42, 2.38, .58), spark(440, 396, 36, .4, .6))
E["okup"] = _okup()


# ── Апгрейд x2
@emo("x2", 2)
def _():
    T = 2; a = move(ARW, rot=180, about=(256, 256)); a = move(a, 0, 6); tx = text("x2", 150, 256, 366, italic=True); ln = []
    for x, L, t0 in ((74, 84, 0), (438, 96, .45), (110, 60, .9), (404, 70, 1.3)):
        ln.append(S(poly((x, 0), (x, L), closed=False), stroke("#FFFFFF", 13), p=K((0, (0, 470), "hold"), (t0, (0, 470), "lin"), (t0 + .5, (0, 40), "hold"), (T, (0, 470))), o=K((0, 0, "hold"), (t0, 0, "lin"), (t0 + .12, 100), (t0 + .38, 100, "lin"), (t0 + .5, 0, "hold"), (T, 0))))
    return [*ln, G(sticker(a, "g", bev=22, hi=9, rnd=16, sheen=dict(t0=1.1, dur=.5, end=T, power=.65)), G(S(tx, stroke(INK, 34), fill(INK)), S(tx, stroke(INK, 34), fill(INK), p=(6, 12)), S(tx, fill("#BFC0D6"), p=(0, 8)), S(tx, fill("#FFFFFF")), at=(256, 366), s=K((0, 100), (.3, 100, "out"), (.5, 114), (.8, 100), (T, 100))),
                   at=(256, 460), p=K((0, (0, 6)), (.24, (0, 14), "out"), (.52, (0, -20), "io"), (.86, (0, 6)), (1.16, (0, 12), "out"), (1.4, (0, -8)), (1.7, (0, 6)), (T, (0, 6))), s=K((0, (100, 100)), (.24, (105, 94), "out"), (.46, (96, 105)), (.86, (102, 98)), (1.1, (100, 100)), (T, (100, 100))))]


# ── Циферблат апгрейда: стрелка тормозит в зелёном секторе
@emo("timer", 3)
def _():
    cx, cy, r = 250, 248, 204; ro = ell(cx, cy, r); hit = K((0, 0, "hold"), (2.0, 0, "out"), (2.12, 85), (2.3, 15), (2.45, 80), (2.8, 0, "hold"), (3, 0))
    dots = G(*[S(ell(cx + 176 * math.sin(math.radians(i * 30)), cy - 176 * math.cos(math.radians(i * 30)), 9), stroke(INK, 7), fill("#FFD60A" if i % 3 else "#FFFFFF")) for i in range(12)])
    hand = rect(cx - 13, cy - 150, 26, 168, 13)
    return [G(ink(ro, deep=14), S(ro, fill("#3F0F9E"), p=(0, 14)), S(ro, fill("#B98AFF")), S(ell(cx, cy + 6, r - 2), grad([(0, "#8B45FF", 1), (1, "#5E1FD0", 1)], (0, 50), (0, 450))),
              G(S(pie(cx, cy, r - 6, 0, 72), stroke(INK, 11), grad([(0, "#5DF08F", 1), (1, "#1FB655", 1)], (0, 60), (0, 250))), S(pie(cx, cy, r - 6, 0, 72), fill("#FFFFFF", hit))), dots,
              G(S(hand, stroke(INK, 22), fill(INK)), body(hand, "r", 0, 5), at=(cx, cy), r=K((0, 36, (.3, 0, .1, 1)), (2.0, 36 + 1080, "io"), (2.2, 1080 + 28), (2.4, 1080 + 40), (2.6, 1080 + 36, "lin"), (3, 1080 + 36))),
              S(ell(cx, cy, 45), fill(INK)), body(ell(cx, cy, 34), "gold", 8, 6), at=(cx, cy), s=K((0, 100), (1.95, 100, "out"), (2.12, 105), (2.35, 99), (2.55, 100), (3, 100))),
            spark(424, 78, 58, 2.05, .7), spark(76, 92, 44, 2.2, .6), spark(446, 250, 38, 2.3, .6)]


# ── Кристалл с эмоциями: грани мягче, чтобы лицо читалось
SOFT = (((GL, GA, g1), "#8BE9FF"), ((GA, GB_, g2, g1), "#C9F6FF"), ((GB_, GR, g2), "#6AD6FB"), ((GL, g1, GD), "#33C6F7"), ((g1, g2, GD), "#55D8FF"), ((g2, GR, GD), "#22ABE8"))
RED = ("#FF9C94", "#FFC2B8", "#FF7F7A", "#F0384A", "#FF5C62", "#CE1F38")
def dia(red=None): return G(ink(GEM), S(GEM, fill("#33C6F7")), *[S(poly(*p), stroke("#1C93CF", 3, 40), fill(c)) for p, c in SOFT], G(*[S(poly(*p), stroke("#A0122A", 3, 40), fill(c)) for (p, _), c in zip(SOFT, RED)], o=red) if red else None, S(poly((92, 178), (142, 111), closed=False), stroke("#FFFFFF", 13, 95)))
eye = lambda x, y, **t: G(S(ell(x, y, 17, 21), fill(INK)), S(ell(x + 5, y - 7, 6), fill("#FFFFFF")), **t)
EY = 262
def blink(*ts, T=3):
    k = [(0, (100, 100), "hold")]
    for t in ts: k += [(t, (100, 100), "io"), (t + .07, (100, 8), "io"), (t + .16, (100, 100), "hold")]
    return K(*k, (T, (100, 100)))

@emo("diamond", 3)
def _():
    return [G(G(gem(), shine(GEM, 1.3, .6), at=(256, 262), s=95), at=(256, 262), r=K((0, -4), (.75, 4), (1.5, -4), (2.25, 4), (3, -4)), p=K((0, (0, 0)), (.75, (0, -14)), (1.5, (0, 0)), (2.25, (0, -14)), (3, (0, 0)))), spark(438, 88, 60, .3, .7), spark(70, 336, 44, 1.0, .6), spark(420, 372, 40, 1.9, .6), spark(92, 92, 36, 2.35, .55)]

@emo("diamond_star", 2.4)
def _():
    T = 2.4; st = star5(0, 0, 45)
    sz, tr = K((0, 92), (.3, 112), (.6, 92), (.9, 112), (1.2, 92), (1.5, 112), (1.8, 92), (2.1, 112), (T, 92)), K((0, 0, "lin"), (T, 72)); e = lambda x: G(*[S(st, *f, p=(x, EY - 10 + dy), s=sz, r=tr) for f, dy in (((stroke(INK, 22), fill(INK)), 0), ((fill("#C98700"),), 5), ((fill("#FFE000"),), 0))])
    m = svg("M202,306 C230,318 282,318 310,306 C310,352 288,374 256,374 C224,374 202,352 202,306Z")
    j = lambda t: [(t, (0, 14), "out"), (t + .3, (0, -52), "into"), (t + .6, (0, 14), "io")]
    sq = lambda t: [(t, (110, 88), "out"), (t + .16, (94, 107)), (t + .42, (97, 104), "into"), (t + .6, (110, 88))]
    g = G(dia(), e(196), e(316), S(m, stroke(INK, 12), fill("#7A0E2E")), S(svg("M226,358 C236,340 276,340 286,358 C276,371 236,371 226,358Z"), fill("#FF5C8A")), S(svg("M212,311 C238,319 274,319 300,311 L297,326 C274,332 238,332 215,326Z"), fill("#FFFFFF")), shine(GEM, .9, .5, end=T, power=.55))
    return [G(G(g, at=(256, 454), s=90), at=(256, 454), p=K(*j(0), *j(.6)[1:], *j(1.2)[1:], *j(1.8)[1:]), s=K(*sq(0), *sq(.6)[1:], *sq(1.2)[1:], *sq(1.8)[1:])), spark(70, 116, 46, .1, .55, end=T), spark(440, 128, 50, .7, .55, end=T), spark(84, 372, 40, 1.3, .55, end=T), spark(424, 388, 38, 1.75, .55, end=T)]

@emo("diamond_smile", 3)
def _():
    gl = svg("M128,232 L384,232 C384,232 386,300 332,302 C288,303 276,266 270,254 L242,254 C236,266 224,303 180,302 C126,300 128,232 128,232Z")
    sm = svg("M208,330 C230,356 284,356 306,326")
    down = K((0, (0, 0)), (1.5, (0, 0), "into"), (1.78, (0, -340), "hold"), (2.2, (0, -340), "into"), (2.56, (0, 8), "out"), (2.68, (0, -8)), (2.82, (0, 0)), (3, (0, 0)))
    gls = G(S(gl, stroke(INK, 12), fill(INK)), S(svg("M150,244 L196,244 L170,288 C156,280 150,262 150,244Z M290,244 L330,244 L306,284 C294,276 288,262 290,244Z"), fill("#FFFFFF", 30)), S(poly((150, 246), (238, 246), closed=False), stroke("#6B5AA8", 5)), p=down)
    return [G(G(dia(), eye(196, EY, at=(196, EY), s=blink(1.95)), eye(316, EY, at=(316, EY), s=blink(1.95)), S(sm, stroke(INK, 13)), shine(GEM, .7, .55, power=.6), gls, at=(256, 262), s=95), at=(256, 262), r=K((0, 0), (.4, 5), (1, -5), (1.5, 0), (2.5, 0, "out"), (2.68, 4), (3, 0)), p=K((0, (0, 0)), (2.52, (0, 0), "out"), (2.64, (0, 14)), (2.84, (0, 0)), (3, (0, 0)))), spark(384, 240, 44, .25, .6)]

@emo("diamond_wink", 3)
def _():
    m = svg("M204,312 C232,334 284,334 314,306 C312,348 290,368 262,368 C232,368 210,346 204,312Z"); tg = svg("M236,352 C240,336 288,332 294,344 C298,384 286,398 268,398 C248,398 238,384 236,352Z")
    hopk = K((0, (0, 8)), (.35, (0, 14), "out"), (.72, (0, -40), "into"), (1.08, (0, 14), "out"), (1.25, (0, 4)), (1.9, (0, 14), "out"), (2.2, (0, -24), "into"), (2.52, (0, 14), "out"), (2.7, (0, 8)), (3, (0, 8)))
    return [G(G(dia(), eye(196, EY), S(svg("M284,272 C300,248 328,246 346,262"), stroke(INK, 15)), S(svg("M160,216 C176,200 202,198 218,206"), stroke(INK, 12)), S(m, stroke(INK, 12), fill("#7A0E2E")), S(tg, stroke(INK, 9), fill("#FF5C8A")), S(svg("M266,352 L267,378"), stroke("#C41F66", 6)), S(ell(148, 316, 24, 14), fill("#FF6FA8", 70)), S(ell(362, 312, 24, 14), fill("#FF6FA8", 70)), shine(GEM, 1.5, .5, power=.5), at=(256, 454), s=91),
              at=(256, 454), p=hopk, r=K((0, -4), (.35, -6), (.72, 7), (1.25, -5), (2.2, 6), (3, -4)), s=K((0, (100, 100)), (.35, (107, 92), "out"), (.55, (95, 105)), (.95, (98, 103), "into"), (1.1, (107, 91), "out"), (1.3, (100, 100)), (1.9, (105, 94), "out"), (2.1, (96, 104)), (2.5, (106, 93), "out"), (2.7, (100, 100)), (3, (100, 100)))), spark(432, 96, 48, .75, .6)]

@emo("diamond_cry", 3)
def _():
    dr = svg("M0,-24 C14,-2 20,8 20,18 A20,20 0 0 1 -20,18 C-20,8 -14,-2 0,-24Z"); fall = []
    for x, dx in ((170, -26), (342, 26)):
        for t0 in (0, .5, 1.0, 1.5, 2.0, 2.5):
            p = K(*([(0, (x, 286), "hold")] if t0 else []), (t0, (x, 286), "into"), (t0 + .495, (x + dx, 470), "hold"), (3, (x + dx, 470)))
            s = K(*([(0, 0, "hold")] if t0 else []), (t0, 0, "out"), (t0 + .16, 100), (t0 + .4, 100, "lin"), (t0 + .495, 0, "hold"), (3, 0)); fall.append(G(S(dr, stroke(INK, 14), fill(INK)), S(dr, fill("#8FE3FF")), S(ell(-6, 14, 5, 8), fill("#FFFFFF")), p=p, s=s))
    brow = lambda d: S(svg(d), stroke(INK, 13))
    e = lambda x: G(S(ell(x, 276, 17, 20), fill(INK)), S(ell(x + 5, 269, 6), fill("#FFFFFF")), S(ell(x - 5, 284, 4), fill("#FFFFFF", 80)))
    mo = K((0, svg("M212,366 C230,334 282,334 300,366")), (.25, svg("M208,362 C230,338 282,338 304,362")), (.5, svg("M212,366 C230,334 282,334 300,366")), (.75, svg("M208,362 C230,338 282,338 304,362")), (1, svg("M212,366 C230,334 282,334 300,366")), (2, svg("M212,366 C230,334 282,334 300,366")), (2.5, svg("M208,362 C230,338 282,338 304,362")), (3, svg("M212,366 C230,334 282,334 300,366")))
    return [G(G(dia(), brow("M156,238 C172,232 196,216 208,202"), brow("M356,238 C340,232 316,216 304,202"), e(188), e(324), S(mo, stroke(INK, 14)), at=(256, 454), s=94), at=(256, 454), r=K((0, -4), (.75, 4), (1.5, -4), (2.25, 4), (3, -4)), s=K((0, (100, 100)), (.25, (103, 96)), (.5, (100, 100)), (.75, (103, 96)), (1, (100, 100)), (2.5, (100, 100)), (2.75, (103, 96)), (3, (100, 100)))), *fall]

@emo("diamond_angry", 2.4)
def _():
    T = 2.4; red = K((0, 100), (.9, 100), (1.25, 62), (1.6, 100), (T, 100)); pf = []
    for x, sg, t0 in ((98, -1, .55), (414, 1, .55), (98, -1, 1.05), (414, 1, 1.05), (98, -1, 1.55), (414, 1, 1.55)):
        cl = G(*[S(ell(a, b, r), stroke(INK, 18), fill(INK)) for a, b, r in ((0, 0, 36), (sg * 32, -14, 27), (sg * 8, -34, 28))], *[S(ell(a, b, r), fill("#FFFFFF")) for a, b, r in ((0, 0, 36), (sg * 32, -14, 27), (sg * 8, -34, 28))])
        pf.append(G(cl, p=K((0, (x, 128), "hold"), (t0, (x + sg * -8, 128), "out"), (t0 + .5, (x + sg * 20, 84), "hold"), (T, (x, 128))), s=K((0, 0, "hold"), (t0, 20, "out"), (t0 + .26, 100, "io"), (t0 + .5, 0, "hold"), (T, 0))))
    sh_ = K(*[(i * T / 24, ((9 if i % 2 else -9) * math.sin(math.pi * i / 24), 0), "io") for i in range(25)])
    return [*pf, G(dia(red), S(svg("M146,206 L226,246"), stroke(INK, 17)), S(svg("M366,206 L286,246"), stroke(INK, 17)), eye(194, 276), eye(318, 276), S(K((0, svg("M206,362 C230,332 282,332 306,362")), (1.2, svg("M200,358 C226,336 286,336 312,358")), (T, svg("M206,362 C230,332 282,332 306,362"))), stroke(INK, 14)), at=(256, 454), p=sh_, s=K((0, 92), (.6, 95), (1.8, 95), (T, 92)))]


# ── Мешок и кейс
@emo("moneybag", 2.4)
def _():
    T = 2.4
    bag = svg("M192,168 C120,212 70,300 74,376 C78,446 146,466 256,466 C366,466 434,446 438,376 C442,300 392,212 320,168Z"); neck = svg("M176,72 C196,92 214,86 232,74 C250,64 264,64 282,74 C300,86 318,92 338,72 C346,104 330,140 318,168 L194,168 C182,140 168,104 176,72Z"); tie = rect(176, 150, 160, 38, 19)
    cn = lambda x, y1, rr, t0: G(S(ell(0, 0, rr + 9), fill(INK)), S(ell(0, 4, rr), fill("#C98700")), S(ell(0, 0, rr), fill("#FFD21A")), S(text("₽", rr * 1.25, 0, 1), fill("#B65C00")), p=K((0, (256, 130), "hold"), (t0, (256, 130), "out"), (t0 + .36, ((256 + x) / 2 + (x - 256) * .1, y1), "into"), (t0 + .78, (x, 250), "hold"), (T, (256, 130))), s=K((0, 0, "hold"), (t0, 60, "out"), (t0 + .12, 100, "hold"), (t0 + .6, 100, "lin"), (t0 + .78, 0, "hold"), (T, 0)), r=K((0, 0, "hold"), (t0, 0, "lin"), (t0 + .78, (x - 256) * .8, "hold"), (T, 0)))
    rb = text("₽", 214, 252, 330)
    bg = G(ink(neck), ink(bag, deep=8), body(neck, "g", 0, 8), S(svg("M214,96 L222,150 M256,84 L256,150 M300,96 L292,150"), stroke("#159447", 8)), body(bag, "g", 16, 9), S(svg("M112,330 C120,280 146,240 180,212"), stroke("#D6FFE4", 15, 85)), G(S(tie, stroke(INK, 18), fill(INK)), body(tie, "y", 8, 6)), S(rb, fill("#0F7A38"), p=(0, 9)), S(rb, fill("#FFFFFF")), shine(bag, 1.5, .5, end=T, power=.5))
    return [cn(108, 58, 38, .5), cn(404, 50, 40, .56), cn(250, 30, 36, .62), cn(62, 130, 30, .72), cn(446, 134, 32, .76),
            G(G(bg, at=(256, 466), s=100), at=(256, 466), s=K((0, (100, 100)), (.3, (109, 84), "out"), (.55, (95, 104)), (.85, (103, 96)), (1.1, (100, 100)), (T, (100, 100))), p=K((0, (0, 0)), (.32, (0, 0), "out"), (.55, (0, -6), "into"), (.82, (0, 0)), (T, (0, 0))))]

@emo("case", 3)
def _():
    T = 3; bot, topc = rect(48, 236, 404, 226, 24), rect(48, 158, 404, 92, 24); hd = svg("M176,158 L176,112 C176,90 188,78 210,78 L290,78 C312,78 324,90 324,112 L324,158")
    lk = rect(212, 212, 76, 66, 14); sil = rect(48, 158, 404, 304, 24)
    glow = S(ell(250, 352, 120), grad([(0, "#FFF6C0", .95), (.5, "#FFE96B", .5), (1, "#FFE96B", 0)], (250, 352), (370, 352), True), at=(250, 352), s=K((0, 70), (.75, 118), (1.5, 70), (2.25, 118), (3, 70)))
    g = G(S(hd, stroke(INK, 66)), S(hd, stroke(INK, 66), p=(10, 12)), ink(sil, deep=12), S(hd, stroke("#3A2A6B", 28)), S(hd, stroke("#7A63C9", 9), p=(-5, -5)), body(bot, "o", 16, 0), body(topc, ("#FFDDA8", "#FFA83A", "#D9750A"), 0, 8), S(rect(48, 242, 404, 13), fill(INK)), *[G(S(ell(x, y, 15), fill(INK)), S(ell(x, y, 8), fill("#FFE67A"))) for x, y in ((86, 200), (414, 200), (86, 424), (414, 424))],
          glow, G(mini(250, 356, 32), at=(250, 356), s=K((0, 100), (.75, 112), (1.5, 100), (2.25, 112), (3, 100))), G(S(lk, stroke(INK, 18), fill(INK)), body(lk, "s", 8, 6)), S(rect(240, 232, 20, 24, 8), fill(INK)), shine(sil, 1.55, .55, power=.55))
    return [G(g, at=(250, 462), r=K((0, -3), (.75, 4), (1.5, -4), (2.25, 4), (3, -3)), p=K((0, (0, 0)), (.38, (0, -10)), (.75, (0, 0)), (1.12, (0, -10)), (1.5, (0, 0)), (1.9, (0, -10)), (2.25, (0, 0)), (2.62, (0, -10)), (3, (0, 0)))), spark(410, 316, 44, .6, .6), spark(102, 330, 38, 1.2, .55), spark(376, 420, 34, 2.2, .55)]
