"""Герой больших стикеров: алмаз из набора эмодзи, но с руками, ногами и мимикой. Координаты — как у эмодзи-алмаза (0–512), в кадр ставится уменьшенным."""
import math
from lot import *
from old import GEM, dia, star5

EY = 254
BLUE, REDC = ("#7FE3FF", "#1E9CEB", "#0D68B4"), ("#FF9C94", "#E8404F", "#A0182C")
SHD = "#C9BFF0"
line = lambda *p: poly(*p, closed=False)


def bend(a, b, q=0):
    """Конечность: дуга из a в b с прогибом q."""
    dx, dy = b[0] - a[0], b[1] - a[1]; L = math.hypot(dx, dy) or 1; ex, ey = (a[0] + b[0]) / 2 - dy / L * q * 2, (a[1] + b[1]) / 2 + dx / L * q * 2
    return [[False, [[tuple(a), (0, 0), ((ex - a[0]) * 2 / 3, (ey - a[1]) * 2 / 3)], [tuple(b), ((ex - b[0]) * 2 / 3, (ey - b[1]) * 2 / 3), (0, 0)]]]]


def limb(path, c=BLUE, w=36): return G(S(path, stroke(INK, w + 30)), S(path, stroke(c[2], w)), S(path, stroke(c[1], w - 7), p=(-3, -3)), S(path, stroke(c[0], 7, 75), p=(-9, -7)))


# ── Перчатки: запястье в нуле, пальцы вверх
def _glove(base, fingers=(), lines=(), fw=28, top=(), o=30):
    lay = lambda c, d: [S(base, stroke(c, d) if d else stroke(c, .1), fill(c)), *[S(f, stroke(c, fw + d)) for f in fingers]]
    cuff = rect(-31, -16, 62, 28, 14)
    return G(*lay(INK, o), S(cuff, stroke(INK, o), fill(INK)), S(cuff, fill(SHD)), S(rect(-31, -16, 58, 22, 11), fill("#FFFFFF")), *lay(SHD, 0), G(*lay("#FFFFFF", 0), p=(-3, -4)), *[S(l, stroke("#8E7FD0", 6)) for l in lines],
             *[G(S(f, stroke("#8E7FD0", fw + 8)), S(f, stroke("#FFFFFF", fw - 4))) for f in top])
HANDS = dict(
    open=lambda o: _glove(svg("M-24,-8 C-44,-28 -42,-60 -30,-72 L30,-72 C42,-60 42,-28 24,-8Z"), [line((-21, -66), (-37, -116)), line((0, -70), (-1, -130)), line((21, -66), (36, -115)), svg("M22,-26 C42,-32 56,-44 66,-62")], o=o),
    fist=lambda o: _glove(svg("M-26,-6 C-44,-16 -50,-44 -44,-62 C-38,-82 -14,-88 6,-88 C30,-88 48,-76 50,-54 C52,-32 42,-14 26,-6Z"), lines=[line((-14, -84), (-13, -62)), line((8, -86), (8, -62)), line((29, -80), (28, -60))], top=[svg("M-32,-30 C-18,-26 -2,-28 10,-36")], fw=26, o=o),
    up=lambda o: _glove(svg("M-34,-8 C-42,-30 -42,-62 -30,-74 L30,-74 C46,-74 50,-62 46,-52 C52,-44 50,-32 44,-30 C46,-18 40,-6 28,-6Z"), [svg("M-20,-62 C-24,-84 -16,-100 -14,-124")], [line((8, -52), (42, -52)), line((8, -30), (40, -30))], fw=32, o=o),
    point=lambda o: _glove(svg("M-26,-6 C-48,-22 -50,-62 -28,-76 C-4,-86 30,-84 42,-68 C54,-48 46,-18 26,-6Z"), [line((-20, -66), (-22, -134))], [line((8, -82), (9, -62)), line((27, -78), (27, -60))], top=[svg("M-30,-34 C-12,-24 6,-26 18,-40")], fw=29, o=o))


def hand(kind, flip=False, k=1.0): return G(HANDS[kind](30 / k), s=(-100 * k if flip else 100 * k, 100 * k))


def shoe(sg, c="v"):
    up, sole = svg("M-30,-14 C-28,-38 18,-38 28,-16 C60,-12 80,4 76,26 L-34,26 C-40,12 -36,-2 -30,-14Z"), rect(-40, 18, 122, 24, 12)
    return G(S(up, stroke(INK, 30), fill(INK)), S(sole, stroke(INK, 30), fill(INK)), body(up, c, 0, 6), S(svg("M18,-8 C34,-12 40,0 38,16"), stroke("#FFFFFF", 9, 85)), S(sole, fill(SHD)), S(rect(-40, 18, 118, 17, 8), fill("#FFFFFF")), s=(sg * 100, 100))


# ── Лицо
def eye(x, y=EY, look=None, s=None): return G(G(S(ell(x, y, 24, 30), fill(INK)), S(ell(x + 8, y - 11, 9), fill("#FFFFFF")), S(ell(x - 7, y + 13, 5), fill("#FFFFFF", 80)), p=look or (0, 0)), at=(x, y), s=s or 100)
def eyes(blink=None, look=None, d=66): return [eye(256 - d, look=look, s=blink), eye(256 + d, look=look, s=blink)]
def happy(d=68, y=EY, up=1): return [S(svg(f"M{x - 29},{y + 12 * up} C{x - 20},{y - 24 * up} {x + 20},{y - 24 * up} {x + 29},{y + 12 * up}"), stroke(INK, 16)) for x in (256 - d, 256 + d)]
def wide(d=66, y=EY, r=44, s=None, pup=None): return [G(S(ell(x, y, r), stroke(INK, 26), fill(INK)), S(ell(x, y, r), fill("#FFFFFF")), S(ell(x, y, 14), fill(INK), p=pup or (0, 0)), at=(x, y), s=s or 100) for x in (256 - d, 256 + d)]
def brows(a, y=204, d=66, w=16, L=30): return [S(line((256 - d - L, y - a), (256 - d + L, y + a)), stroke(INK, w)), S(line((256 + d + L, y - a), (256 + d - L, y + a)), stroke(INK, w))]
blush = lambda y=304, o=60: [S(ell(x, y, 23, 13), fill("#FF6FAA", o)) for x in (148, 364)]
def smile(y=318, w=46, h=30): return S(svg(f"M{256 - w},{y} C{256 - w * .5},{y + h} {256 + w * .5},{y + h} {256 + w},{y}"), stroke(INK, 15))
def grin(y=300, w=54, h=76, s=None):  # открытый рот: зубы, язык
    m = svg(f"M{256 - w},{y} C{256 - w * .5},{y + 12} {256 + w * .5},{y + 12} {256 + w},{y} C{256 + w},{y + h * .7} {256 + w * .6},{y + h} 256,{y + h} C{256 - w * .6},{y + h} {256 - w},{y + h * .7} {256 - w},{y}Z")
    t = svg(f"M{256 - w * .56},{y + h * .74} C{256 - w * .36},{y + h * .42} {256 + w * .36},{y + h * .42} {256 + w * .56},{y + h * .74} C{256 + w * .36},{y + h * .99} {256 - w * .36},{y + h * .99} {256 - w * .56},{y + h * .74}Z")
    z = svg(f"M{256 - w * .84},{y + 6} C{256 - w * .4},{y + 13} {256 + w * .4},{y + 13} {256 + w * .84},{y + 6} L{256 + w * .76},{y + 24} C{256 + w * .36},{y + 31} {256 - w * .36},{y + 31} {256 - w * .76},{y + 24}Z")
    return G(S(m, stroke(INK, 14), fill("#7A0E2E")), S(t, fill("#FF5C8A")), S(z, fill("#FFFFFF")), at=(256, y), s=s or 100)


def winks(T, *ts):
    k = [(0, (100, 100), "hold")]
    for t in ts: k += [(t, (100, 100), "io"), (t + .07, (100, 8), "io"), (t + .17, (100, 100), "hold")]
    return K(*k, (T, (100, 100)))


SHO = {-1: (100, 262), 1: (412, 262)}
def arm(sg, keys, kind="fist", c=BLUE, k=1.0, flip=None, hold=None, w=36):
    """keys: [(сек, (x, y) кисти, прогиб, поворот кисти, плавность)] — рука и кисть идут вместе. Возвращает (рука, кисть)."""
    flip = (sg < 0) if flip is None else flip; e = lambda q: q[4:5]
    if len(keys) == 1: (_, h, b, r), = [keys[0][:4]]; path, p, rot = bend(SHO[sg], h, b), h, r
    else: path, p, rot = K(*[(q[0], bend(SHO[sg], q[1], q[2]), *e(q)) for q in keys]), K(*[(q[0], q[1], *e(q)) for q in keys]), K(*[(q[0], q[3], *e(q)) for q in keys])
    return limb(path, c, w), G(*(hold or ()), hand(kind, flip, k), p=p, r=rot)


def hero(T, face, L=None, R=None, bob=None, tilt=0, sq=100, red=None, feet=None, x=256, y=388, s=62, back=(), front=(), over=(), c=BLUE, jump=None, turn=0, shoes="v", stand=True):
    """L, R — (arm(…), кисть перед телом?). back/front — что рисовать за телом и перед ним (в координатах героя), over — поверх рук."""
    bob = bob or K((0, (0, 0)), (T / 2, (0, 9)), (T, (0, 0))); legs = []
    for sg in (-1, 1) if stand else ():
        hip, ank = (256 + sg * 40, 396), (256 + sg * 64, 508)
        legs.append(G(limb(K(*[(k[0], bend((hip[0] + k[1][0], hip[1] + k[1][1]), ank, -sg * (5 + max(0, k[1][1]) * .7)), *k[2:]) for k in bob]), c, 32), G(shoe(sg, shoes), p=ank, r=(feet or {}).get(sg, 0))))
    A = [q for q in (L, R) if q]
    up = G(*back, *[a[0] for a, _ in A], *[a[1] for a, f in A if not f], dia(red), *face, *front, *[a[1] for a, f in A if f], *over, at=(256, 454), p=bob, r=tilt, s=sq)
    return G(G(*legs, up, at=(256, 546), p=jump or (0, 0), r=turn), a=(256, 546), p=(x, y), s=s)


# ── Подпись: буквы по очереди подпрыгивают
def cap(s, c, T, size=112, t0=.25, amp=15, maxw=452, bev=16, step=.05, x=251, w=15, rot=0, sheen=None, colors=None):
    bot = 508 - 6 - w - bev  # низ букв: контур и тень кончаются у края холста
    def mk(z): gl = [g for g in text(s, z, x, 0, italic=True, track=-z * .012, each=True) if g]; d = bot - bounds(sum(gl, []))[3]; return [move(g, 0, d) for g in gl]
    gl = mk(size); b = bounds(sum(gl, [])); k = maxw / (b[2] - b[0]); gl = mk(size * k) if k < 1 else gl; b = bounds(sum(gl, [])); y = (b[1] + b[3]) / 2; inks, faces = [], []
    for i, g in enumerate(gl):
        t = t0 + step * i; hp = K((0, (0, 0)), (t, (0, 0), "out"), (t + .15, (0, -amp), "into"), (t + .31, (0, 0), "out"), (t + .39, (0, -amp * .2)), (t + .47, (0, 0)), (T, (0, 0))) if amp else (0, 0)
        inks.append(G(ink(g, w, (7, 6), bev), p=hp)); faces.append(G(body(g, colors[i] if colors else c, bev, 6), shine(g, sheen, .6, x=(b[0], b[2]), y=y, power=.75, end=T) if sheen else None, p=hp))
    return G(*inks, *faces, at=(x, y), r=rot)


def rays(cx, cy, r, k=12, c="#FFD60A", o=100, T=3, turn=1, fade=True, s=None):
    a = 360 / k; f = grad([(0, c, 1), (.55, c, .9), (1, c, 0)], (cx, cy), (cx, cy - r), True) if fade else fill(c)
    return G(*[S(pie(cx, cy, r, a * i, a * i + a * .5), f) for i in range(k)], at=(cx, cy), r=K((0, 0, "lin"), (T, a * turn)), o=o, s=s or 100)


def coin(r=30, sym="₽"): return G(S(ell(0, 0, r), stroke(INK, r * .62), fill(INK)), S(ell(0, 0, r), stroke(INK, r * .62), fill(INK), p=(3, 6)), S(ell(0, r * .12, r), fill("#C98700")), S(ell(0, 0, r), fill("#FFF08A")), S(ell(0, r * .08, r * .95), fill("#FFD21A")), S(ell(0, r * .02, r * .72), stroke("#E0A200", r * .1)), S(text(sym, r * 1.12, 0, r * .03), fill("#B65C00")))


def bill(w=112, h=62, sym="₽"):
    r = rect(-w / 2, -h / 2, w, h, 9); i = rect(-w / 2 + 9, -h / 2 + 9, w - 18, h - 18, 5)
    return G(S(r, stroke(INK, 20), fill(INK)), S(r, stroke(INK, 20), fill(INK), p=(3, 6)), S(r, fill("#1C9A4C"), p=(0, 4)), S(r, fill("#4BE286")), S(i, stroke("#1FA855", 5)), S(ell(0, 0, h * .29), fill("#1FA855")), S(text(sym, h * .42, 0, 0), fill("#D9FFE6")))


def heart(r=40, c="p"): h = move(svg("M0,34 C-30,14 -44,-4 -42,-20 C-40,-36 -20,-42 -8,-30 C-4,-26 -2,-23 0,-19 C2,-23 4,-26 8,-30 C20,-42 40,-36 42,-20 C44,-4 30,14 0,34Z"), sx=r / 40); return h
def hrt(r=40, c="p", w=13, bev=7): h = heart(r); return G(ink(h, w, (4, 4), bev), body(h, c, bev, 4), S(move(svg("M-29,-16 C-28,-26 -20,-31 -13,-29"), sx=r / 40), stroke("#FFFFFF", 6 * r / 40, 90)))


def node(js, **t): return G(js["layers"][0]["shapes"][0], **t)  # готовый эмодзи как часть сцены
def fly(kid, T, keys, spin=0, sc=None):
    """Полёт с появлением: keys [(сек, (x, y), плавность)…]; до и после предмета не видно."""
    a, b = keys[0][0], keys[-1][0]; p = K(*([(0, keys[0][1], "hold")] if a > 0 else []), *[(q[0], q[1], *(q[2:3] or ("io",))) for q in keys[:-1]], (b, keys[-1][1], "hold"), *([(T, keys[-1][1])] if b < T else []))
    s = K(*([(0, 0, "hold")] if a > 0 else []), (a, 0, "out"), (a + .12, sc or 100, "hold"), (b - .14, sc or 100, "into"), (b, 0, "hold"), *([(T, 0)] if b < T else []))
    return G(kid, p=p, s=s, r=K(*([(0, 0, "hold")] if a > 0 else []), (a, 0, "lin"), (b, spin, "hold"), *([(T, spin)] if b < T else [])) if spin else 0)


def flow(kid, T, f, t0, dur, n=8):
    """Частица по кругу: f(u) → (x, y, размер %, поворот), u от 0 до 1. Через конец петли переходит гладко."""
    t0, dur = round((t0 % T) * 60) / 60, round(dur * 60) / 60; ks = []
    def seg(ta, ua, tb, ub):
        m = max(1, round(n * (ub - ua)))
        for i in range(m + 1): ks.append((ta + (tb - ta) * i / m, f(ua + (ub - ua) * i / m), "lin"))
    x, y, _, r = f(0); hid = (x, y, 0, r)
    if t0 + dur <= T + 1e-6:
        if t0 > .01: ks.append((0, hid, "hold"))
        seg(t0, 0, t0 + dur, 1); ks[-1] = (*ks[-1][:2], "hold")
        if t0 + dur < T - .01: ks.append((T, hid, "lin"))
    else:
        k = (T - t0) / dur; seg(0, k, t0 + dur - T, 1); ks[-1] = (*ks[-1][:2], "hold"); seg(t0, 0, T, k)
    out = []
    for t, v, e in ks:  # один ключ на кадр
        if out and round(out[-1][0] * 60) == round(t * 60): out[-1] = (out[-1][0], v, e)
        else: out.append((t, v, e))
    return G(kid, p=K(*[(t, v[:2], e) for t, v, e in out]), s=K(*[(t, v[2], e) for t, v, e in out]), r=K(*[(t, v[3], e) for t, v, e in out]))
pop = lambda u, a=.14, b=.2: min(1, u / a, (1 - u) / b) * 100  # появиться и исчезнуть


def flames(xs, y, T, A, B, c=("#FF9A1F", "#FF2F2F"), inner="#FFD60A", w=36, deep=40):
    """Языки пламени: xs — основания [(x0, x1)…], A и B — два состояния [(высота, наклон)…]."""
    def fl(q, k):
        d = f"M{xs[0][0]},{y + deep}"
        for (x0, x1), (h, dx) in zip(xs, q):
            h *= k; xm = (x0 + x1) / 2 + dx * k; v = x1 - x0; d += f" L{x0},{y} C{x0 - v * .12:.0f},{y - h * .5:.0f} {xm - v * .06:.0f},{y - h * .55:.0f} {xm:.0f},{y - h:.0f} C{xm + v * .1:.0f},{y - h * .62:.0f} {x1 + v * .14:.0f},{y - h * .5:.0f} {x1},{y}"
        return svg(d + f" L{xs[-1][1]},{y + deep}Z")
    m = max(2, round(T / .5) // 2 * 2); mk = lambda k: K(*[(i * T / m, fl(B if i % 2 else A, k)) for i in range(m + 1)]); f1, f2 = mk(1), mk(.58); top = y - max(h for h, _ in (*A, *B))
    return G(S(f1, stroke(INK, w), fill(INK)), S(f1, stroke(INK, w), fill(INK), p=(8, 6)), S(f1, grad([(0, c[0], 1), (1, c[1], 1)], (0, top), (0, y))), S(f2, fill(inner)))


def cloud(c="w", k=1.0, w=26, big=False):
    p = [ell(-54, 6, 36), ell(-10, -20, 48), ell(44, -4, 40), rect(-88, 0, 170, 42, 21)] if not big else [ell(-118, 8, 34), ell(-66, -12, 46), ell(4, -26, 54), ell(72, -10, 46), ell(122, 10, 32), rect(-150, 0, 302, 44, 22)]; l, m, d = C[c] if isinstance(c, str) else c
    return G(*[S(q, stroke(INK, w), fill(INK)) for q in p], *[S(q, stroke(INK, w), fill(INK), p=(5, 9)) for q in p], *[S(q, fill(d)) for q in p], *[S(q, fill(m), p=(0, -7)) for q in p], *[S(q, fill(l), p=(-6, -12)) for q in ((ell(-14, -20, 30), ell(-58, 4, 20)) if not big else (ell(-2, -26, 34), ell(-70, -12, 27), ell(66, -10, 26)))], s=100 * k)


def drop(r=16, c=("#CFF6FF", "#3AD4FF")): d = move(svg("M0,-26 C13,-4 20,6 20,17 A20,20 0 0 1 -20,17 C-20,6 -13,-4 0,-26Z"), sx=r / 20); return G(S(d, stroke(INK, 13), fill(INK)), S(d, fill(c[1])), S(ell(-r * .3, r * .7, r * .22, r * .38), fill("#FFFFFF", 90)))


# ── Предметы
def phone(w=226, h=356, scr=("#0FB4F2",), r=44, kids=(), bez=17):
    """Телефон с экраном; kids рисуются на экране, вылезающее закрывает корпус."""
    b, sc = rect(-w / 2, -h / 2, w, h, r), rect(-w / 2 + bez, -h / 2 + bez, w - 2 * bez, h - 2 * bez, r - bez + 4); hole = [[c, [[p, o, i] for p, i, o in reversed(q)]] for c, q in sc]
    return G(ink(b, 17, (9, 10), 10), S(b, fill("#1B1236"), p=(0, 9)), S(sc, fill(scr[0]) if len(scr) == 1 else grad([(0, scr[0], 1), (1, scr[1], 1)], (0, -h / 2), (0, h / 2))), *kids, S(b + hole, grad([(0, "#5A4794", 1), (.3, "#33265E", 1), (1, "#241A47", 1)], (0, -h / 2), (0, h / 2))), S(sc, stroke(INK, 6)), S(rect(-34, -h / 2 + bez + 9, 68, 16, 8), fill(INK)))


def hourglass(T, run=.68):
    """Песочные часы с переворотом; тень всегда снизу справа."""
    g = svg("M-66,-108 L66,-108 C66,-40 26,-24 17,0 C26,24 66,40 66,108 L-66,108 C-66,40 -26,24 -17,0 C-26,-24 -66,-40 -66,-108Z"); cp = lambda y: rect(-88, y - 18, 176, 36, 16); t1 = T * run
    top = svg("M-52,-96 L52,-96 C48,-46 14,-28 5,-4 L-5,-4 C-14,-28 -48,-46 -52,-96Z"); bot = move(top, rot=180)
    r = K((0, 0), (t1 + .1, 0, "io"), (t1 + .72, 180), (T, 180)); s = K((0, 100), (t1 + .08, 100, "out"), (t1 + .4, 86), (t1 + .76, 105), (T, 100)); turn = lambda q, *k: G(G(*k, at=(0, 0), r=r, s=s), p=q)
    sil = lambda c, w: [S(g, stroke(c, w), fill(c)), S(cp(-116), stroke(c, w), fill(c)), S(cp(116), stroke(c, w), fill(c))]
    return G(turn((0, 0), *sil(INK, 34)), turn((12, 20), *sil(INK, 34)), turn((0, 10), S(cp(-116), fill("#5417C4")), S(cp(116), fill("#5417C4"))),
             turn((0, 0), S(g, fill("#BDEBFF")), S(top, fill("#FFD60A"), at=(0, -3), s=K((0, (100, 100)), (.1, (100, 100), "lin"), (t1, (40, 0), "hold"), (T, (40, 0)))), S(line((0, -8), (0, 92)), trim(K((0, 0), (t1 - .14, 0, "lin"), (t1, 100, "hold"), (T, 100)), K((0, 0, "lin"), (.14, 100, "hold"), (T, 100))), stroke("#FFC414", 10)),
                  S(bot, fill("#FFD60A"), at=(0, 98), s=K((0, (62, 0)), (.14, (62, 0), "lin"), (t1, (100, 100), "hold"), (T, (100, 100)))), S(svg("M-46,-92 C-44,-62 -30,-44 -20,-34"), stroke("#FFFFFF", 11, 85)), S(svg("M46,92 C44,62 30,44 20,34"), stroke("#FFFFFF", 11, 85)), S(g, stroke(INK, 9))),
             turn((0, 0), *[S(cp(y), fill("#C49BFF")) for y in (-116, 116)]), turn((0, 3), *[S(cp(y), fill("#8B45FF"), at=(0, y), s=(100, 86)) for y in (-116, 116)]))


def confetti(T, n, x0, x1, y0, y1, seed=3, r=13):
    import random; q = random.Random(seed); out = []
    for i in range(n):
        x, sw, ph, a = q.uniform(x0, x1), q.uniform(10, 26), q.uniform(0, 6.28), q.uniform(200, 520) * q.choice((-1, 1)); c = ("#FF3D8E", "#3AD4FF", "#2FD96B", "#FFD60A", "#FFFFFF", "#8B45FF")[i % 6]
        k = S(rect(-r, -r * .55, 2 * r, 1.1 * r, 4), stroke(INK, 11), fill(c)) if i % 3 else S(ell(0, 0, r * .7), stroke(INK, 11), fill(c)); out.append(flow(k, T, lambda u, x=x, sw=sw, ph=ph, a=a: (x + sw * math.sin(ph + 7 * u), y0 + (y1 - y0) * u, pop(u, .1, .15), a * u), T * i / n, T * q.uniform(.62, .8)))
    return out


def stars_eyes(T, d=66, r=46):
    sz, tr = K(*[(i * T / 4, 112 if i % 2 else 96) for i in range(5)]), K((0, 0, "lin"), (T, 72)); st = star5(0, 0, r)
    return [S(st, *f, p=(x, EY - 2 + dy), s=sz, r=tr) for x in (256 - d, 256 + d) for f, dy in (((stroke(INK, 26), fill(INK)), 0), ((fill("#C98700"),), 6), ((fill("#FFE000"),), 0))]


def fan(k=1.0, n=3, a=26): return [G(G(bill(124, 68), p=(0, -96), r=90), r=(i - (n - 1) / 2) * a, s=100 * k) for i in range(n)]
