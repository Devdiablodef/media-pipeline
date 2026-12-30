"""Десять новых эмодзи по теме WinDrop."""
import math
from lot import *
from old import gem, mini, GEM, star5, plaque, beat, ARW
E = {}
def emo(name, dur):
    def w(f): E[name] = build(name, dur, *f()); return f
    return w
line = lambda *p: poly(*p, closed=False)
def B(p, c, bev=10, hi=6, w=20, rnd=0, vol=.34): return G(S(p, stroke(INK, w + rnd), fill(INK)), S(p, stroke(INK, w + rnd), fill(INK), p=(0, bev)) if bev else None, body(p, c, bev, hi, rnd, vol))


# 1. Слот: барабаны крутятся и встают на три кристалла
@emo("slot", 3)
def _():
    T = 3; bd = rect(52, 66, 356, 376, 54); xs = (128, 230, 332)
    sev = lambda: G(S(text("7", 96, 0, 0), stroke(INK, 14), fill(INK)), S(text("7", 96, 0, 0), fill("#FF3B3B"))); gm = lambda: mini(0, 0, 18.5); cn = lambda: G(S(ell(0, 0, 36), fill(INK)), S(ell(0, 0, 29), fill("#FFD21A")), S(text("₽", 40, 0, 1), fill("#B65C00")))
    reels = []
    H = 112; mk = (gm, sev, cn)
    for i, x in enumerate(xs):
        t0, t1 = .3, 1.35 + i * .3; D = H * 9
        def off(t):  # разгон, вращение, мягкая остановка с отскоком
            if t <= t0: return 0
            if t >= t1 + .18: return D
            if t >= t1: u = (t - t1) / .18; return D + 16 * math.sin(math.pi * u)
            u = (t - t0) / (t1 - t0); return D * (2.2 * u * u if u < .25 else .1375 + (u - .25) * 1.15 if u < .85 else 1 - (1 - .8275) * ((1 - u) / .15) ** 1.0)
        ts = [f / 60 for f in range(0, 181, 2)]
        for k in range(10):  # каждый символ виден, только пока проходит через окно
            y = [246 + off(t) - H * k for t in ts]; vis = [abs(v - 246) < 128 for v in y]; ks, op, was = [], [], None
            for m, (t, v, o) in enumerate(zip(ts, y, vis)):
                near = o or (m and vis[m - 1]) or (m + 1 < len(ts) and vis[m + 1])
                if near and not (ks and ks[-1][1][1] == v and m + 1 < len(ts) and y[m + 1] == v): ks.append((t, (x, v), "lin"))
                if o != was: op.append((t, 100 if o else 0, "hold")); was = o
            if not ks: continue
            if ks[0][0] > 0: ks.insert(0, (0, ks[0][1], "hold"))
            if ks[-1][0] < T: ks[-1] = (ks[-1][0], ks[-1][1], "hold"); ks.append((T, ks[-1][1]))
            op.append((T, op[-1][1])) if op[-1][0] < T else None
            if len(op) == 1: op.append((T, op[0][1]))
            reels.append(G(mk[k % 3](), p=K(*ks), o=K(*op)))
    # корпус с окном: барабаны прячутся за ним
    win = rect(82, 178, 296, 136, 24); hole = [[c, [[p, o, i] for p, i, o in reversed(q)]] for c, q in win]; big = rect(-900, -1400, 2300, 3200)
    lever = G(S(line((424, 262), (456, 262), (456, 176)), stroke(INK, 58)), S(line((424, 262), (456, 262), (456, 176)), stroke("#8189AD", 22)), G(S(ell(456, 158, 40), fill(INK)), body(ell(456, 158, 29), "r", 7, 6)), at=(440, 262), r=0, s=K((0, (100, 100)), (.12, (100, 100), "into"), (.32, (100, -40), "out"), (.75, (100, 100)), (T, (100, 100))))
    flash = K((0, 0, "hold"), (2.05, 0, "out"), (2.15, 100), (2.3, 20), (2.42, 100), (2.7, 0, "hold"), (T, 0)); bulb = lambda x, k: S(ell(x, 116, 13), stroke(INK, 9), fill("#FFF6C0"), o=K(*[(j * .25, 100 if (j + k) % 2 else 35, "hold") for j in range(12)], (T, 100 if k % 2 else 35)))
    return [lever, ink(bd, deep=16), S(rect(60, 150, 340, 200), fill("#FFFFFF")), S(rect(82, 178, 296, 136), grad([(0, "#B9A8E8", 1), (.3, "#FFFFFF", 1), (.7, "#FFFFFF", 1), (1, "#B9A8E8", 1)], (0, 178), (0, 314))), S(win, fill("#FFD60A", flash)), *reels, *[S(line((x, 170), (x, 322)), stroke(INK, 10)) for x in (179, 281)],
            S(bd + hole, fill("#5417C4"), p=(0, 0)), S(bd + hole, grad([(0, "#A86BFF", 1), (.4, "#8B45FF", 1), (1, "#6A26E0", 1)], (0, 66), (0, 442))), S(svg("M106,69 L354,69"), stroke("#D9C2FF", 8)), S(win, stroke(INK, 15)), B(rect(96, 356, 268, 50, 18), "y", 7, 5, 18), S(text("WIN", 40, 230, 382), fill(INK)), *[bulb(x, i) for i, x in enumerate((106, 168, 230, 292, 354))],
            spark(400, 90, 54, 2.1, .7), spark(58, 330, 46, 2.2, .6), spark(230, 246, 40, 2.35, .55)]


# 2. Нож-керамбит с градиентом «фейд»
@emo("knife", 2.8)
def _():
    T = 2.8; bl = svg("M214,196 C300,170 392,96 420,24 C452,130 412,262 292,306 C262,316 236,306 222,286Z"); hn = svg("M222,190 L282,302 C240,340 206,378 176,410 L108,346 C150,300 184,248 222,190Z"); rg = ell(116, 402, 50)
    f = G(ink(bl), ink(hn), S(rg, stroke(INK, 78)), S(rg, stroke(INK, 78), p=OFF), S(rg, stroke("#5417C4", 38), p=(0, 5)), S(rg, stroke("#8B45FF", 36)), S(bl, fill("#7A1FB0")), S(bl, grad([(0, "#FFD60A", 1), (.34, "#FF8A1F", 1), (.62, "#FF3D8E", 1), (1, "#8B45FF", 1)], (232, 300), (424, 40))), S(svg("M236,268 C330,240 402,170 424,64 C440,152 392,254 288,288 C262,296 244,288 236,268Z"), fill("#FFFFFF", 34)), S(hn, fill("#5417C4")), S(hn, grad([(0, "#A86BFF", 1), (1, "#6A26E0", 1)], (150, 250), (220, 380)), p=(-3, -5)),
          *[S(ell(x, y, 11), fill(INK)) for x, y in ((218, 262), (178, 318))], G(S(line((206, 204), (286, 300)), stroke(INK, 44)), S(line((206, 204), (286, 300)), stroke("#C3C9E0", 22))), shine(bl, 1.55, .5, x=(200, 440), w=120, power=.9, end=T))
    return [G(G(f, at=(256, 240), s=90), at=(250, 250), r=K((0, 0), (.25, 14, "io"), (1.05, -366, "io"), (1.25, -356), (1.4, -360), (T, -360)), s=K((0, 100), (.25, 100, "out"), (.62, 88), (1.05, 100), (T, 100))), spark(428, 68, 58, 1.8, .7, end=T), spark(300, 116, 40, 2.05, .6, end=T)]


# 3. Золотой билет розыгрыша
def coupon(x, y, w, h, r=30, n_=1):
    X, Y, m = x + w, y + h, y + h / 2; c = 20
    return svg(f"M{x + c},{y} L{X - c},{y} Q{X},{y} {X},{y + c} L{X},{m - r} C{X - r * 1.32},{m - r} {X - r * 1.32},{m + r} {X},{m + r} L{X},{Y - c} Q{X},{Y} {X - c},{Y} L{x + c},{Y} Q{x},{Y} {x},{Y - c} L{x},{m + r} C{x + r * 1.32},{m + r} {x + r * 1.32},{m - r} {x},{m - r} L{x},{y + c} Q{x},{y} {x + c},{y}Z")
@emo("ticket", 3)
def _():
    T = 3; t = coupon(40, 146, 420, 216, 34); inn = coupon(62, 168, 376, 168, 40)
    dash = [S(rect(334, 176 + i * 34, 11, 19, 5), fill("#B07400")) for i in range(5)]
    f = G(ink(t, deep=18), body(t, "y", 20, 8), S(inn, stroke("#C98700", 6)), *dash, G(gem(), p=(204, 250), a=(256, 264), s=33), *[S(star5(390, y, 19), stroke("#B07400", 5), fill("#FFFFFF")) for y in (212, 254, 296)], shine(t, 1.2, .6, power=.9))
    return [G(G(f, at=(250, 254), s=93), at=(250, 254), r=K((0, -12), (.6, -4), (1.2, -14), (2.1, -8), (3, -12)), s=K((0, (100, 100)), (1.9, (100, 100), "into"), (2.1, (6, 104), "out"), (2.3, (100, 100)), (3, (100, 100))), p=K((0, (0, 0)), (.75, (0, -12)), (1.5, (0, 0)), (2.1, (0, -22)), (2.5, (0, 0)), (3, (0, 0)))), spark(430, 110, 54, 1.45, .65), spark(74, 392, 42, 2.3, .6), spark(84, 130, 36, .4, .55)]


# 4. Кубок с кристаллом
@emo("trophy", 2.8)
def _():
    T = 2.8; cup = svg("M138,72 L362,72 C366,190 340,268 280,296 L220,296 C160,268 134,190 138,72Z"); han = svg("M140,108 C72,96 58,136 72,176 C86,214 128,234 168,238"); hr = move(han, sx=-1, sy=1, about=(250, 0)); stem = poly((226, 290), (274, 290), (286, 366), (214, 366)); base = rect(150, 360, 200, 40, 14); foot = rect(122, 400, 256, 56, 16); rim = rect(122, 52, 256, 40, 18)
    cf = []
    for i, (x, y, c, r) in enumerate(((60, 60, "#FF3D8E", 30), (440, 70, "#3AD4FF", -20), (100, 20, "#2FD96B", 60), (400, 16, "#FFFFFF", 10), (30, 150, "#8B45FF", -40), (470, 160, "#FF8A1F", 45))):
        t = .55 + i * .03; cf.append(S(rect(-15, -8, 30, 17, 4), stroke(INK, 9), fill(c), p=K((0, (250, 120), "hold"), (t, (250, 120), "out"), (t + .5, (x, y), "into"), (t + 1.3, (x + (x - 250) * .1, y + 210), "hold"), (T, (250, 120))), r=K((0, r, "lin"), (T, r + 720)), o=K((0, 0, "hold"), (t, 100, "hold"), (t + .95, 100, "lin"), (t + 1.3, 0, "hold"), (T, 0))))
    g = G(*[G(S(q, stroke(INK, 66)), S(q, stroke(INK, 66), p=OFF)) for q in (han, hr)], *[G(S(q, stroke("#C98700", 27), p=(0, 6)), S(q, stroke("#FFD21A", 27))) for q in (han, hr)], *[ink(q, deep=8) for q in (stem, cup, base, foot, rim)], body(stem, "gold", 0, 0), S(rect(222, 292, 56, 14), fill("#A86E00")), body(cup, "y", 0, 0), S(svg("M300,76 L362,76 C366,190 340,268 280,296 L262,296 C300,236 308,160 300,76Z"), fill("#E0A800", 80)), S(svg("M166,112 C166,176 176,220 196,250"), stroke("#FFFFFF", 15, 85)), B(rim, "y", 8, 7, 16), G(mini(250, 184, 27), at=(250, 184), s=K((0, 100), (.3, 100), (.55, 116), (.85, 100), (T, 100))), B(base, "gold", 0, 6, 16), B(foot, "v", 10, 6, 16), S(rect(196, 420, 108, 17, 8), fill("#FFD60A")), shine(cup, 1.45, .5, end=T))
    return [*cf, G(g, at=(250, 466), s=K((0, (96, 96)), (.3, (103, 86), "out"), (.55, (91, 103)), (.88, (101, 91), "out"), (1.08, (96, 96)), (T, (96, 96))), p=K((0, (0, 0)), (.32, (0, 0), "out"), (.56, (0, -22), "into"), (.84, (0, 0)), (T, (0, 0)))), spark(392, 236, 46, 1.6, .6, end=T), spark(92, 300, 38, 2.0, .6, end=T)]


# 5. Бомба (игра «Мины»)
@emo("bomb", 2.4)
def _():
    T = 2.4; b = ell(226, 304, 154); cap = move(rect(-46, -34, 92, 66, 14), 330, 174, rot=40); fu = svg("M348,152 C366,112 402,98 424,118"); fl = []
    for i in range(3): fl.append(S(spikes(0, 0, 62 - i * 17, 27 - i * 7, 8), fill(("#FF4A1F", "#FFC21A", "#FFFFFF")[i]), r=K(*[(j * .15, j * 47 * (1 if i % 2 else -1), "hold") for j in range(16)], (T, 0)), s=K(*[(j * .15, 100 + 16 * math.sin(j * 2.2 + i), "hold") for j in range(16)], (T, 100 + 16 * math.sin(i)))))
    sp = G(S(spikes(0, 0, 62, 27, 8), stroke(INK, 30), fill(INK), r=K(*[(j * .15, j * -47, "hold") for j in range(16)], (T, 0))), *fl, p=(432, 116))
    fly = [S(ell(0, 0, 8), stroke(INK, 7), fill("#FFD60A"), p=K((0, (432, 116), "hold"), (t, (432, 116), "out"), (t + .42, (x, y), "hold"), (T, (432, 116))), o=K((0, 0, "hold"), (t, 100, "hold"), (t + .3, 100, "lin"), (t + .42, 0, "hold"), (T, 0))) for t, x, y in ((.1, 486, 40), (.5, 368, 34), (.9, 494, 176), (1.3, 480, 60), (1.7, 384, 26), (1.95, 498, 140))]
    g = G(ink(b, deep=6), S(fu, stroke(INK, 52)), S(fu, stroke("#E8D9B0", 19)), B(cap, "s", 0, 7, 30), S(b, fill("#17102E")), S(ell(222, 298, 148), grad([(0, "#6A52B8", 1), (.5, "#3A2A78", 1), (1, "#231850", 1)], (170, 236), (330, 236), True)), S(svg("M112,276 C120,222 156,188 200,180"), stroke("#FFFFFF", 21, 90)), S(ell(110, 312, 10), fill("#FFFFFF", 90)), S(b, fill("#FF2F3F", K((0, 0), (1.2, 0), (1.35, 45), (1.5, 0), (1.7, 55), (1.85, 0), (2.02, 62), (2.2, 0), (T, 0)))))
    puls = K((0, 100), (.4, 97), (.8, 101), (1.2, 98, "out"), (1.36, 107), (1.5, 99, "out"), (1.7, 109), (1.85, 99, "out"), (2.02, 111), (2.22, 99), (T, 100)); shk = K((0, 0), (1.2, 0), *[(1.26 + i * .08, 4 if i % 2 else -4) for i in range(11)], (2.2, 0), (T, 0))
    return [G(G(g, sp, *fly, at=(226, 440), s=89), at=(226, 440), s=puls, r=shk, p=(12, 6))]


# 6. Ролик, который приносит деньги
@emo("payout", 3)
def _():
    T = 3; ph = rect(136, 34, 236, 426, 46); sc_ = rect(154, 52, 200, 390, 30); pl = poly((222, 178), (222, 290), (316, 234)); hr = svg("M0,17 C-31,-4 -23,-27 -8,-24 C-3,-23 0,-19 0,-16 C0,-19 3,-23 8,-24 C23,-27 31,-4 0,17Z")
    rays = G(*[S(pie(254, 247, 420, a, a + 18), fill("#46E6FF")) for a in range(0, 360, 36)], at=(254, 247), r=K((0, 0, "lin"), (T, 36)))
    cn = lambda x, y, r, t, sp_=0: G(S(ell(0, 0, r + 11), fill(INK)), S(ell(3, 8, r + 9), fill(INK)), S(ell(0, 5, r), fill("#C98700")), S(ell(0, 0, r), fill("#FFF08A")), S(ell(0, 3, r - 2), fill("#FFD21A")), S(text("₽", r * 1.3, 0, 2), fill("#B65C00")), p=K((0, (x, y)), (t, (x, y), "into"), (t + .28, (254, 234), "hold"), (t + .3, (254, 234), "out"), (t + .72, (x + (x - 254) * .1, y - 26), "io"), (t + 1.0, (x, y)), (T, (x, y))), s=K((0, 100), (t, 100, "into"), (t + .28, 0, "hold"), (t + .3, 20, "out"), (t + .66, 112), (t + 1.0, 100), (T, 100)), r=K((0, 0), (t + .3, 0, "out"), (t + 1.0, 360, "hold"), (T, 360)))
    # лучи — внутри экрана: рисуем экран поверх корпуса, корпус рамкой закрывает края
    hole = [[c, [[p, o, i] for p, i, o in reversed(q)]] for c, q in sc_]
    fly = [G(S(hr, stroke(INK, 13), fill(INK)), S(hr, fill("#FF2F6E")), p=K((0, (326, 330), "hold"), (t, (326, 330), "out"), (t + .9, (326 + dx, 100), "hold"), (T, (326, 330))), s=K((0, 0, "hold"), (t, 40, "out"), (t + .2, 125), (t + .7, 110, "lin"), (t + .9, 0, "hold"), (T, 0))) for t, dx in ((.15, -10), (.75, 10), (1.35, -6), (1.95, 8))]
    beat_ = K((0, 100), (.3, 88, "back"), (.55, 118), (.85, 100), (1.5, 100), (1.75, 90, "back"), (2.0, 112), (2.3, 100), (T, 100))
    return [ink(ph, deep=8), S(sc_, fill("#0FB4F2")), G(*[S(poly((254, 247), (254 + 190 * math.sin(math.radians(a)), 247 - 190 * math.cos(math.radians(a))), (254 + 190 * math.sin(math.radians(a + 18)), 247 - 190 * math.cos(math.radians(a + 18)))), fill("#46E6FF")) for a in range(0, 360, 36)], at=(254, 247), s=(52, 100), o=70), S(ph + hole, fill("#2B2147")), S(ph + hole, stroke("#6B5AA8", 5)), S(sc_, stroke(INK, 7)), S(rect(222, 66, 64, 17, 8), fill(INK)),
            *fly, G(S(pl, stroke(INK, 62), fill(INK), p=(3, 7)), S(pl, stroke("#FFFFFF", 26), fill("#FFFFFF")), at=(254, 234), s=beat_), cn(78, 158, 47, .3), cn(428, 130, 42, .38), cn(98, 372, 52, .46), cn(420, 372, 56, .54), cn(442, 254, 32, .62), spark(60, 70, 40, 1.4, .6), spark(456, 46, 36, 2.1, .55)]


# 7. Прямой эфир
@emo("live", 2)
def _():
    T = 2; pl = rect(36, 168, 436, 184, 54); tx = text("LIVE", 108, 306, 254); wv = []
    for t in (0, 1): wv.append(S(pl, stroke("#FF3B3B", K((0, 26, "lin"), (.8, 0, "hold"), (T, 26)) if t == 0 else K((0, 0, "hold"), (1, 26, "lin"), (1.8, 0, "hold"), (T, 0))), at=(254, 260), p=(6, 12), s=K((0, (100, 100), "out"), (.8, (107, 138), "hold"), (T, (100, 100))) if t == 0 else K((0, (100, 100), "hold"), (1, (100, 100), "out"), (1.8, (107, 138), "hold"), (T, (100, 100)))))
    dot = K((0, 100), (.18, 128, "out"), (.5, 88), (.8, 100), (1, 100), (1.18, 128, "out"), (1.5, 88), (1.8, 100), (T, 100))
    return [*wv, G(ink(pl, deep=18), body(pl, "r", 22, 9), S(rect(56, 188, 396, 134, 38), stroke("#FFFFFF", 5, 45)), G(S(ell(114, 254, 37), fill("#8E0A18"), p=(0, 6)), S(ell(114, 254, 37), fill("#FFFFFF")), S(ell(114, 254, 20), fill("#FF3B3B")), at=(114, 254), s=dot), S(tx, fill("#8E0A18"), p=(0, 9)), S(tx, fill("#FFFFFF")), at=(254, 260), s=K((0, 95), (.18, 98), (.6, 95), (1, 95), (1.18, 98), (1.6, 95), (T, 95)))]


# 8. Плашка ЗАНОС в огне
@emo("zanos", 2)
def _():
    T = 2
    # языки пламени: (основание, вершина, высота) — плавные, без иголок
    BASE = ((54, 160), (136, 244), (212, 330), (298, 408), (372, 456))
    def fl(q, y=338):
        d = f"M{BASE[0][0]},{y}"
        for (x0, x1), (h, dx) in zip(BASE, q):
            xm = (x0 + x1) / 2 + dx; w = x1 - x0
            d += f" L{x0},{y - 24} C{x0 - w * .12:.0f},{y - 24 - h * .5:.0f} {xm - w * .06:.0f},{y - 24 - h * .55:.0f} {xm:.0f},{y - 24 - h:.0f} C{xm + w * .1:.0f},{y - 24 - h * .62:.0f} {x1 + w * .14:.0f},{y - 24 - h * .5:.0f} {x1},{y - 24}"
        return svg(d + f" L{BASE[-1][1]},{y} L{BASE[-1][1]},{y + 40} L{BASE[0][0]},{y + 40}Z")
    A, B_ = [(128, 10), (196, -14), (252, 12), (190, 16), (134, -8)], [(154, -8), (172, 12), (226, -14), (216, -8), (112, 10)]
    mk = lambda k, _=0: K(*[(i * T / 4, fl([(h * k, d) for h, d in (B_ if i % 2 else A)])) for i in range(5)])
    f1, f2 = mk(1), mk(.6); tx = text("ЗАНОС", 103, 252, 342, italic=True); pl = rect(30, 262, 448, 172, 46)
    return [G(S(f1, stroke(INK, 36), fill(INK)), S(f1, stroke(INK, 36), fill(INK), p=(10, 6)), S(f1, grad([(0, "#FF9A1F", 1), (1, "#FF2F2F", 1)], (0, 60), (0, 300))), S(f2, fill("#FFD60A")), p=(-2, 4)),
            G(ink(pl, deep=20), body(pl, "v", 24, 8), S(rect(47, 279, 414, 134, 32), stroke("#FFFFFF", 6, 45)), S(tx, stroke(INK, 26), fill(INK)), S(tx, stroke(INK, 26), fill(INK), p=(4, 10)), S(tx, fill("#CF9F00"), p=(0, 8)), S(tx, fill("#FFD60A")), shine(pl, 1.1, .5, end=T, power=.6), at=(254, 348), s=beat(T, 5), r=K((0, -3), (T / 2, 3), (T, -3)))]


# 9. NEW
@emo("new", 3)
def _():
    st = spikes(256, 256, 236, 182, 14); a = 360 / 14 * 2; r = K((0, 0, "lin"), (3, a)); lay = lambda q, *f: S(st, *f, at=(256, 256), r=r, p=q); tx = text("NEW", 158, 252, 250)
    return [G(*[lay(q, stroke(INK, 34), fill(INK)) for q in ((0, 0), (6, 14), (12, 30))], *[lay((0, y), fill(C["p"][2])) for y in (16, 8)], lay((0, 0), fill(C["p"][0])), lay((0, 7), fill("#FF3D8E")), S(ell(256, 256, 158), stroke("#FFFFFF", 6, 35)), at=(256, 256), s=95),
            G(S(tx, stroke(INK, 36), fill(INK)), S(tx, stroke(INK, 36), fill(INK), p=(5, 13)), S(tx, fill("#BFC0D6"), p=(0, 10)), S(tx, fill("#FFFFFF")), at=(252, 256), s=K((0, 100), (.25, 88, "back"), (.6, 114), (.95, 100), (1.5, 100), (1.75, 88, "back"), (2.1, 114), (2.45, 100), (3, 100)), r=K((0, -8), (1.5, -3), (3, -8))), spark(430, 92, 54, .4, .6), spark(80, 408, 46, 1.95, .6)]


# 10. Промокод: купон с линией отреза, код проявляется
@emo("promo", 3)
def _():
    T = 3; t = coupon(30, 150, 440, 210, 32); tx = text("ПРОМО", 78, 280, 218); dash = [S(rect(100, 172 + i * 36, 10, 21, 5), fill("#FFFFFF", 85)) for i in range(5)]; fld = rect(150, 266, 260, 60, 18); st = []
    for i in range(5):
        t0 = .55 + i * .22; st.append(S(star5(188 + i * 47, 298, 18), fill("#FF3D8E"), at=(188 + i * 47, 298), s=K((0, 100), (.25, 100, "into"), (.42, 0, "hold"), (t0, 0, "back"), (t0 + .26, 100), (T, 100))))
    g = G(ink(t, deep=18), body(t, "p", 20, 8), *dash, S(tx, fill("#A3104E"), p=(0, 8)), S(tx, fill("#FFFFFF")), S(fld, fill("#A3104E"), p=(0, 6)), S(fld, fill("#FFFFFF")), *st, shine(t, 1.75, .6, power=.75))
    return [G(G(g, at=(250, 254), s=95), at=(250, 254), r=K((0, -7), (.75, 3), (1.5, -7), (2.25, 3), (3, -7)), s=K((0, 100), (1.66, 100, "out"), (1.82, 106), (2.1, 100), (3, 100))), spark(436, 122, 52, 1.8, .6), spark(66, 392, 42, 2.1, .6)]
