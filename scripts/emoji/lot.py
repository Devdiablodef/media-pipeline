"""Мини-движок: рисует эмодзи Телеграма в векторе (TGS = Lottie, 512×512, 60 к/с, до 3 с, до 64 КБ)."""
import gzip, json, math
from pathlib import Path
from fontTools.pens.recordingPen import DecomposingRecordingPen, RecordingPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

HERE = Path(__file__).resolve().parent
EASE = dict(lin=(.25, .25, .75, .75), io=(.45, 0, .55, 1), out=(.15, .75, .35, 1), into=(.6, 0, .85, .3), back=(.34, 1.56, .64, 1), soft=(.3, 0, .2, 1))


def n(x):
    x = round(float(x), 1)
    return int(x) if x == int(x) else x


def col(c):
    return [round(int(c[i:i + 2], 16) / 255, 3) for i in (1, 3, 5)]


# ── Контуры: [[замкнут, [(точка, вход, выход), …]], …]
def _contours(rec):
    out, cur = [], None
    for op, a in rec:
        if op == "moveTo":
            cur = [False, [[a[0], (0, 0), (0, 0)]]]; out.append(cur)
        elif op == "lineTo":
            cur[1].append([a[0], (0, 0), (0, 0)])
        elif op == "curveTo":
            p0 = cur[1][-1]; c1, c2, p3 = a
            p0[2] = (c1[0] - p0[0][0], c1[1] - p0[0][1]); cur[1].append([p3, (c2[0] - p3[0], c2[1] - p3[1]), (0, 0)])
        elif op == "qCurveTo":
            pts = list(a)
            if pts[-1] is None:  # контур из одних управляющих точек
                q = pts[:-1]; st = ((q[-1][0] + q[0][0]) / 2, (q[-1][1] + q[0][1]) / 2); cur = [False, [[st, (0, 0), (0, 0)]]]; out.append(cur); pts = q + [st]
            for i, c in enumerate(pts[:-1]):
                e = pts[-1] if i == len(pts) - 2 else ((c[0] + pts[i + 1][0]) / 2, (c[1] + pts[i + 1][1]) / 2)
                p0 = cur[1][-1]; s = p0[0]
                p0[2] = ((c[0] - s[0]) * 2 / 3, (c[1] - s[1]) * 2 / 3); cur[1].append([e, ((c[0] - e[0]) * 2 / 3, (c[1] - e[1]) * 2 / 3), (0, 0)])
        elif op in ("closePath", "endPath"):
            cur[0] = op == "closePath"
            f, l = cur[1][0], cur[1][-1]
            if len(cur[1]) > 1 and math.dist(f[0], l[0]) < .05:
                f[1] = l[1]; cur[1].pop()
                if op == "endPath": cur[0] = True
    return out


def svg(d):
    pen = RecordingPen(); parse_path(d, pen); return _contours(pen.value)


def move(path, dx=0, dy=0, sx=1, sy=None, rot=0, about=(0, 0)):
    sy = sx if sy is None else sy; c, s = math.cos(math.radians(rot)), math.sin(math.radians(rot)); ax, ay = about
    f = lambda v: (v[0] * sx * c - v[1] * sy * s, v[0] * sx * s + v[1] * sy * c)
    return [[cl, [[(lambda q: (q[0] + ax + dx, q[1] + ay + dy))(f((p[0] - ax, p[1] - ay))), f(i), f(o)] for p, i, o in pts]] for cl, pts in path]


def poly(*pts, closed=True):
    return [[closed, [[tuple(p), (0, 0), (0, 0)] for p in pts]]]


def ell(cx, cy, rx, ry=None):
    ry = ry or rx; k = .5523
    return [[True, [[(cx, cy - ry), (-rx * k, 0), (rx * k, 0)], [(cx + rx, cy), (0, -ry * k), (0, ry * k)], [(cx, cy + ry), (rx * k, 0), (-rx * k, 0)], [(cx - rx, cy), (0, ry * k), (0, -ry * k)]]]]


def rect(x, y, w, h, r=0, k=.5523):
    if not r: return poly((x, y), (x + w, y), (x + w, y + h), (x, y + h))
    r = min(r, w / 2, h / 2); q = r * k; X, Y = x + w, y + h; z = (0, 0)
    return [[True, [[(x + r, y), (-q, 0), z], [(X - r, y), z, (q, 0)], [(X, y + r), (0, -q), z], [(X, Y - r), z, (0, q)], [(X - r, Y), (q, 0), z], [(x + r, Y), z, (-q, 0)], [(x, Y - r), (0, q), z], [(x, y + r), z, (0, -q)]]]]


def spikes(cx, cy, r1, r2, k, rot=-90):
    return poly(*[(cx + (r2 if i % 2 else r1) * math.cos(math.radians(rot) + math.pi * i / k), cy + (r2 if i % 2 else r1) * math.sin(math.radians(rot) + math.pi * i / k)) for i in range(2 * k)])


def pie(cx, cy, r, a0, a1):
    a0, a1 = math.radians(a0 - 90), math.radians(a1 - 90); m = max(1, math.ceil((a1 - a0) / (math.pi / 2) - 1e-6)); st = (a1 - a0) / m; h = r * 4 / 3 * math.tan(st / 4)
    pts = [[(cx, cy), (0, 0), (0, 0)]]
    for i in range(m + 1):
        a = a0 + st * i; c, s = math.cos(a), math.sin(a)
        pts.append([(cx + r * c, cy + r * s), (h * s, -h * c) if i else (0, 0), (-h * s, h * c) if i < m else (0, 0)])
    return [[True, pts]]


FONTS = {}


def text(s, size, cx=0, cy=0, italic=False, track=0, mode="box", each=False):
    """Строка шрифтом Rubik Black. cx, cy — центр по реальным границам букв. each — список букв отдельно."""
    glyphs, x = [], 0
    for ch in s:
        for f in (f"rubik-latin-900-{'italic' if italic else 'normal'}.woff2", f"rubik-cyrillic-900-{'italic' if italic else 'normal'}.woff2", "rubik-latin-ext-900-normal.woff2", "fira-ext.ttf"):
            if f not in FONTS: t = TTFont(HERE / f); FONTS[f] = t, t.getGlyphSet(), t.getBestCmap(), t["head"].unitsPerEm
            t, gs, cm, em = FONTS[f]
            if ord(ch) in cm: break
        else: raise KeyError(ch)
        pen = DecomposingRecordingPen(gs); g = gs[cm[ord(ch)]]; g.draw(pen); k = size / em
        glyphs.append(move(_contours(pen.value), x, 0, k, -k)); x += g.width * k + track
    x0, y0, x1, y1 = bounds(sum(glyphs, [])); dx, dy = cx - (x0 + x1) / 2, cy - (y0 + y1) / 2
    glyphs = [move(g, dx, dy) for g in glyphs]
    return glyphs if each else sum(glyphs, [])


def bounds(path):
    xs, ys = [], []
    for _, pts in path:
        for i, (p, a, o) in enumerate(pts):
            q = pts[(i + 1) % len(pts)]
            for u in (0, .25, .5, .75):
                c1, c2 = (p[0] + o[0], p[1] + o[1]), (q[0][0] + q[1][0], q[0][1] + q[1][1])
                for arr, k in ((xs, 0), (ys, 1)): arr.append((1 - u) ** 3 * p[k] + 3 * u * (1 - u) ** 2 * c1[k] + 3 * u * u * (1 - u) * c2[k] + u ** 3 * q[0][k])
    return min(xs), min(ys), max(xs), max(ys)


# ── Анимация: K((сек, значение, 'плавность'), …) — плавность действует до следующего ключа
class K(list):
    def __init__(self, *a): super().__init__(a)


def prop(v, wrap=False):
    if not isinstance(v, K):
        return {"a": 0, "k": [n(x) for x in v] if isinstance(v, (tuple, list)) else n(v)}
    out = []
    for j, key in enumerate(v):
        t, x = key[0], key[1]; x = [n(q) for q in x] if isinstance(x, (tuple, list)) else [n(x)]
        k = {"t": round(t * 60), "s": x}
        if j < len(v) - 1:
            e = key[2] if len(key) > 2 else "io"
            if e == "hold": k["h"] = 1
            else: a, b, c, d = EASE[e] if isinstance(e, str) else e; k["o"] = {"x": [a], "y": [b]}; k["i"] = {"x": [c], "y": [d]}
        out.append(k)
    return {"a": 1, "k": out}


def _ks(ct):
    cl, pts = ct
    return {"i": [[n(a) for a in p[1]] for p in pts], "o": [[n(a) for a in p[2]] for p in pts], "v": [[n(a) for a in p[0]] for p in pts], "c": cl}


def sh(path):
    if isinstance(path, K):  # превращение контура в контур: одинаковое число точек
        res = []
        for ci in range(len(path[0][1])):
            ks = []
            for j, key in enumerate(path):
                k = {"t": round(key[0] * 60), "s": [_ks(key[1][ci])]}
                if j < len(path) - 1: a, b, c, d = EASE[key[2] if len(key) > 2 else "io"]; k["o"] = {"x": a, "y": b}; k["i"] = {"x": c, "y": d}
                ks.append(k)
            res.append({"ty": "sh", "ks": {"a": 1, "k": ks}})
        return res
    return [{"ty": "sh", "ks": {"a": 0, "k": _ks(c)}} for c in path]


def fill(c, o=100): return {"ty": "fl", "c": {"a": 0, "k": col(c) + [1]}, "o": prop(o), "r": 1}
def stroke(c, w, o=100, cap=2): return {"ty": "st", "c": {"a": 0, "k": col(c) + [1]}, "o": prop(o), "w": prop(w), "lc": cap, "lj": 2}
def trim(s=0, e=100, o=0): return {"ty": "tm", "s": prop(s), "e": prop(e), "o": prop(o), "m": 1}
def oval(p, s): return {"ty": "el", "d": 1, "p": prop(p), "s": prop(s)}


def grad(stops, s, e, radial=False, o=100):
    """stops: [(место, цвет, непрозрачность 0..1)]"""
    k = [x for a, c, _ in stops for x in (a, *col(c))]
    if any(q < 1 for *_, q in stops): k += [x for a, _, q in stops for x in (a, q)]
    g = {"ty": "gf", "o": prop(o), "r": 1, "g": {"p": len(stops), "k": {"a": 0, "k": k}}, "s": prop(s), "e": prop(e), "t": 2 if radial else 1}
    if radial: g["h"] = prop(0); g["a"] = prop(0)
    return g


def _tr(p=(0, 0), a=(0, 0), s=100, r=0, o=100, at=None):
    if at is not None:  # точка вращения и масштаба
        a = at; p = K(*[(k[0], (k[1][0] + at[0], k[1][1] + at[1]), *k[2:]) for k in p]) if isinstance(p, K) else (p[0] + at[0], p[1] + at[1])
    if not isinstance(s, K): s = (s, s) if not isinstance(s, (tuple, list)) else s
    else: s = K(*[(k[0], (k[1], k[1]) if not isinstance(k[1], (tuple, list)) else k[1], *k[2:]) for k in s])
    return {"ty": "tr", "p": prop(p), "a": prop(a), "s": prop(s), "r": prop(r), "o": prop(o), "sk": prop(0), "sa": prop(0)}


def S(path, *style, **t):
    """Фигура: контур + заливки/обводки (первая — сверху)."""
    items = path if isinstance(path, list) and path and isinstance(path[0], dict) else [path] if isinstance(path, dict) else sh(path)
    return {"ty": "gr", "it": [*items, *style, _tr(**t)]}


def G(*kids, **t):
    """Группа, рисуется снизу вверх."""
    flat = []
    for k in kids:
        if isinstance(k, (list, tuple)): flat += k
        elif k: flat.append(k)
    return {"ty": "gr", "it": [*reversed(flat), _tr(**t)]}


def build(name, dur, *kids):
    op = round(dur * 60)
    lay = {"ddd": 0, "ind": 1, "ty": 4, "nm": "e", "sr": 1, "ks": {"o": prop(100), "r": prop(0), "p": prop((0, 0, 0)), "a": prop((0, 0, 0)), "s": prop((100, 100, 100))}, "ao": 0, "shapes": [G(*kids)], "ip": 0, "op": op, "st": 0, "bm": 0}
    return {"tgs": 1, "v": "5.5.2", "fr": 60, "ip": 0, "op": op, "w": 512, "h": 512, "nm": name, "ddd": 0, "assets": [], "layers": [lay]}


def pack(js):
    return gzip.compress(json.dumps(js, separators=(",", ":")).encode(), 9, mtime=0)


# ── Фирменный стиль: тёмный контур со сдвигом вправо-вниз, грань снизу, светлая кромка сверху
INK = "#140E26"
C = dict(y=("#FFF08A", "#FFD60A", "#CF9F00"), p=("#FF9CC8", "#FF3D8E", "#C41F66"), w=("#FFFFFF", "#FFFFFF", "#BFC0D6"), c=("#B9F3FF", "#3AD4FF", "#1596D6"), v=("#C49BFF", "#8B45FF", "#5417C4"),
         g=("#9CF7BC", "#2FD96B", "#159447"), o=("#FFC98A", "#FF8A1F", "#C75A05"), r=("#FF9A90", "#FF3B3B", "#B81220"), b=("#D49A63", "#A8662F", "#6E3B15"), k=("#5A4E86", "#2B2147", "#140E26"), s=("#F2F4FF", "#C3C9E0", "#8189AD"), gold=("#FFF3A6", "#FFC61A", "#C98700"))
W = 19; OFF = (13, 15)


def ink(path, w=W, off=OFF, deep=0, c=INK):
    st = (stroke(c, 2 * w), fill(c))
    return G(*[S(path, *st, p=q) for q in ((0, 0), (off[0] * .5, off[1] * .5 + deep * .5), (off[0], off[1] + deep), *(((0, deep),) if deep else ()))])


def mix(a, b, k):
    f = lambda c: [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(p + (q - p) * k):02X}" for p, q in zip(f(a), f(b)))


def body(path, c, bev=14, hi=6, rnd=0, vol=.34):
    """Грань снизу, светлая кромка сверху, мягкий переход по высоте (vol)."""
    l, m, d = C[c] if isinstance(c, str) else c
    st = lambda q: (stroke(q, rnd), fill(q)) if rnd else (fill(q),)
    main = st(m)
    if vol and not isinstance(path, K):
        _, y0, _, y1 = bounds(path); main = (*(() if not rnd else (stroke(m, rnd),)), grad([(0, mix(m, l, vol), 1), (.45, m, 1), (1, mix(m, d, vol * .55), 1)], (0, y0), (0, y1)))
    return G(*[S(path, *st(d), p=(0, y)) for y in ((bev, bev * .5) if bev else ())], *([S(path, *st(l))] if hi else []), S(path, *main, p=(0, hi)))


def shine(path, t0=1.4, dur=.55, x=(20, 492), w=150, power=.8, tilt=70, y=256, end=3.0):
    """Блик бежит по фигуре: движется градиент, поэтому маска не нужна."""
    a, b = x[0] - w, x[1] + w
    f = lambda k: K((0, (a - w / 2 + k, y - tilt * (1 if k else -1) * 0 - tilt / 2 + (tilt if k else 0)), "hold"), (t0, (a - w / 2 + k, y - tilt / 2 + (tilt if k else 0)), "io"), (t0 + dur, (b - w / 2 + k, y - tilt / 2 + (tilt if k else 0)), "hold"), (end, (b - w / 2 + k, y - tilt / 2 + (tilt if k else 0))))
    return S(path, grad([(0, "#FFFFFF", 0), (.35, "#FFFFFF", power * .55), (.5, "#FFFFFF", power), (.65, "#FFFFFF", power * .55), (1, "#FFFFFF", 0)], f(0), f(w)))


def sticker(path, c, bev=14, hi=6, rnd=0, w=W, off=OFF, sheen=None):
    return G(ink(path, w + rnd / 2, off, bev), body(path, c, bev, hi, rnd), shine(path, **sheen) if sheen is not None else None)


def spark(x, y, r, t0, dur=.6, c="#FFFFFF", end=3.0):
    q = r * .2; d = f"M0,{-r} Q{q},{-q} {r},0 Q{q},{q} 0,{r} Q{-q},{q} {-r},0 Q{-q},{-q} 0,{-r}Z"; p = svg(d); t1 = min(end, t0 + dur)
    sc = [(0, 0, "hold")] if t0 > 0 else []
    sc += [(t0, 0, "out"), (t0 + (t1 - t0) * .4, 100, "io"), (t1, 0, "hold")] + ([(end, 0)] if t1 < end else [])
    return G(S(p, stroke(INK, 16), fill(INK)), S(p, fill(c)), p=(x, y), s=K(*sc), r=K((0, 0, "hold"), (t0, -20, "io"), (t1, 40)) if t0 > 0 else K((0, -20, "io"), (t1, 40)))
