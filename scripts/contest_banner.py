"""Баннер WinDrop в чужом ролике: какой, когда, какого размера, где стоит, есть ли его звук и не ускорен ли он.

Сначала ищем звук баннера (взаимная корреляция с выравниванием спектра: совпадение даёт острый пик даже под музыкой), потом сверяем картинку
с кадром баннера на тех же секундах. Звук не нашёлся — ищем по картинке по всему ролику.
Правила: t.me/WinDrop_Partners/8.   python3 scripts/contest_banner.py video.mp4
"""
import concurrent.futures as cf
import functools
import glob
import json
import os
import subprocess
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_B = os.path.join(ROOT, "public/brands")
SR, W = 8000, 540
MIN_SEC, MAX_SPEED, MIN_AREA, OFF = 5.5, 1.5, .22, .08          # по правилам 25 % кадра; баннер на 92 % ширины даёт 24,7 %, поэтому с запасом на округление
HEARD = 7.0                                     # ускоренный баннер по звуку: настоящие от 9,6, случайные до 5,4
PEAK = 9.0                                      # пик корреляции в сигмах: случайные совпадения на наших роликах не выше 6–7


def files() -> dict:
    """Все баннеры WinDrop, подходит любой (решение владельца 27.12): пять официальных one…five, три варианта от 19.12 site1…site3, «Дропс» 2D и 3D.
    Новый баннер: python3 scripts/key2alpha.py баннер.mp4 public/brands/windrop-contest/banner_имя.webm — и он участвует в проверке."""
    out = {}
    for p in sorted(glob.glob(_B + "/windrop/banner_*.webm") + glob.glob(_B + "/windrop-contest/banner_*.webm")):
        out[os.path.basename(p)[7:-5]] = p
    out.update({"drops_2d": _B + "/windrop-drops/drops_2d.webm", "drops_3d": _B + "/windrop-drops/drops_3d.webm"})
    return {k: p for k, p in out.items() if os.path.exists(p)}


def _run(*a) -> bytes:
    return subprocess.run([str(x) for x in a], capture_output=True, check=True).stdout


def info(path: str) -> dict:
    d = json.loads(_run("ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path))
    v = next(s for s in d["streams"] if s["codec_type"] == "video")
    return {"w": int(v["width"]), "h": int(v["height"]), "dur": float(d["format"]["duration"]), "audio": any(s["codec_type"] == "audio" for s in d["streams"])}


def sound(path: str) -> np.ndarray:
    return np.frombuffer(_run("ffmpeg", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", SR, "-f", "f32le", "-"), "<f4").astype(np.float64)


@functools.lru_cache(maxsize=None)
def ref_sound(key: str) -> np.ndarray:
    return sound(files()[key])


@functools.lru_cache(maxsize=512)
def ref_frame(key: str, t10: int):
    """Кадр баннера на t10/10 секунды: точки, описания, полный размер (ширина кадра баннера = 497 px)."""
    v = key.startswith("drops")
    w, h = (W, 960) if v else (497, 258)
    raw = _run("ffmpeg", "-v", "error", "-c:v", "libvpx-vp9", "-ss", t10 / 10, "-i", files()[key], "-frames:v", 1, "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgba", "-")
    if len(raw) < w * h * 4:
        return None
    f = np.frombuffer(raw[:w * h * 4], np.uint8).reshape(h, w, 4)
    a = f[..., 3]
    g = cv2.cvtColor((f[..., :3] * (a[..., None] / 255.0)).astype(np.uint8), cv2.COLOR_RGB2GRAY)
    kp, des = ORB().detectAndCompute(g, (a > 128).astype(np.uint8) * 255)
    return (np.float32([k.pt for k in kp]), des, w, h) if des is not None and len(kp) > 30 else None


def _thin(r, n=450):
    k = np.linspace(0, len(r[0]) - 1, min(n, len(r[0]))).astype(int)
    return r[0][k], r[1][k], r[2], r[3]


def ORB():
    return cv2.ORB_create(nfeatures=1500, fastThreshold=10)


def frames(path: str, ts: list, i: dict) -> list:
    """Серые кадры шириной W на указанных секундах."""
    h = int(round(i["h"] * W / i["w"] / 2) * 2)
    out = []
    for t in ts:
        raw = _run("ffmpeg", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", path, "-frames:v", 1, "-vf", f"scale={W}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-")
        out.append(np.frombuffer(raw[:W * h], np.uint8).reshape(h, W) if len(raw) >= W * h else None)
    return out


def feats(g):
    kp, des = ORB().detectAndCompute(g, None)
    return (np.float32([k.pt for k in kp]), des) if des is not None and len(kp) > 10 else None


def place(ft, ref):
    """Где на кадре стоит баннер: (совпадений, масштаб, центр x, центр y) или None."""
    if ft is None or ref is None:
        return None
    pts, des = ft
    rp, rd, w, h = ref
    good = [p[0] for p in cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(rd, des, k=2) if len(p) == 2 and p[0].distance < .75 * p[1].distance]
    if len(good) < 14:
        return None
    m, ok = cv2.estimateAffinePartial2D(rp[[g.queryIdx for g in good]], pts[[g.trainIdx for g in good]], method=cv2.RANSAC, ransacReprojThreshold=4)
    if m is None or ok.sum() < 14:
        return None
    s = float(np.hypot(m[0, 0], m[1, 0]))
    c = m @ np.array([w / 2, h / 2, 1])
    return (int(ok.sum()), s, float(c[0]), float(c[1])) if .15 < s < 3 else None


def peaks(x: np.ndarray, r: np.ndarray) -> list:
    """Где в x звучит r: [(сила в сигмах, секунда)], до двух мест."""
    n = 1 << int(np.ceil(np.log2(len(x) + len(r))))
    X, R = np.fft.rfft(x, n), np.fft.rfft(r, n)
    f = np.fft.rfftfreq(n, 1 / SR)
    P = X * np.conj(R)
    P /= np.abs(P) ** .9 + 1e-9
    P[(f < 200) | (f > 3600)] = 0
    c = np.abs(np.fft.irfft(P, n))
    c = np.concatenate([c[-len(r):], c[:len(x)]])          # сдвиг от −len(r) до len(x)
    sd, out = np.sqrt(np.mean(c ** 2)), []
    for _ in range(2):
        k = int(np.argmax(c))
        out.append((float(c[k] / sd), (k - len(r)) / SR))
        c[max(0, k - 3 * SR):k + 3 * SR] = 0
    return out


def by_sound(x: np.ndarray) -> list:
    """[(ключ, начало, конец звучания, сила)] — баннеры, которые слышно. Музыка у баннеров общая, поэтому на одном месте берём самый сильный."""
    hits = []
    for key in files():
        r = ref_sound(key)
        for z, t0 in peaks(x, r):
            if z < PEAK:
                continue
            heard = []
            for a in np.arange(0, len(r) / SR - 1, 1.0):    # по секунде: сколько баннера реально звучит
                i = int((t0 + a) * SR)
                if i < 0 or i + SR > len(x):
                    continue
                zz = peaks(x[max(0, i - SR // 2):i + SR + SR // 2], r[int(a * SR):int((a + 1) * SR)])[0]
                if abs(max(0, i - SR // 2) / SR + zz[1] - (t0 + a)) < .05:
                    heard.append(a)
            if heard:
                hits.append((key, t0, t0 + min(heard), t0 + max(heard) + 1, z))
    out = []
    for h in sorted(hits, key=lambda h: -h[4]):
        if all(abs(h[1] - o[1]) > 3 for o in out):
            out.append(h)
    return sorted(out, key=lambda h: h[1])


def measure(path: str, i: dict, key: str, t0: float, step: float = .4, k: float = 1.0) -> dict | None:
    """Картинка баннера, если его нулевая секунда — t0: сколько видно, размер, центр."""
    d = len(ref_sound(key)) / SR
    taus = [t for t in np.arange(.2, d - .1, step) if 0 <= t0 + t / k < i["dur"] - .05]
    seen = []
    for tau, g in zip(taus, frames(path, [t0 + t / k for t in taus], i)):
        p = place(feats(g), ref_frame(key, int(round(tau * 10)))) if g is not None else None
        if p:
            seen.append((t0 + tau / k, *p))
    if len(seen) < 2:
        return None
    s, cx, cy = (float(np.median([q[z] for q in seen])) for z in (2, 3, 4))
    _, _, w, h = next(ref_frame(key, int(round(t * 10))) for t in taus if ref_frame(key, int(round(t * 10))))
    H = i["h"] * W / i["w"]
    return {"from": seen[0][0], "to": seen[-1][0], "sec": round(min(d, (seen[-1][0] - seen[0][0]) * k + 2 * step) / k, 1), "part": round(min(d, (seen[-1][0] - seen[0][0]) * k + 2 * step), 1), "speed": round(k, 2), "area": round(s * s * w * h / (W * H), 3),
            "dx": round(cx / W - .5, 3), "dy": round(cy / H - .5, 3), "n": len(seen)}


def fit(M: np.ndarray, ts: np.ndarray, taus: np.ndarray) -> tuple:
    """Скорость и начало баннера: ищем прямую «секунда баннера = (секунда ролика − t0) · k», вдоль которой кадры похожи больше всего.
    M[кадр, секунда баннера] — сила сходства. На неподвижных местах подходит много секунд сразу, поэтому решают все кадры вместе."""
    N = M / np.maximum(M.max(1, keepdims=True), 1)
    N[M.max(1) < 14] = 0
    N = np.where(N > 0, N - .45, 0)                                 # слабое сходство — довод против
    step, top = taus[1] - taus[0], (-1.0, 1.0, 0.0)
    for k in np.arange(.8, 2.51, .025):
        for t0 in np.arange(ts[0] - 3, ts[-1], .1):
            j = np.round(((ts - t0) * k - taus[0]) / step).astype(int)
            ok = (j >= 0) & (j < len(taus))
            v = float(N[np.nonzero(ok)[0], j[ok]].sum()) - .15 * abs(k - 1)
            if v > top[0]:
                top = (v, float(k), float(t0))
    return top


def bands(x: np.ndarray) -> np.ndarray:
    """Громкость по 36 полосам каждые 16 мс без общего уровня: такой рисунок переживает и музыку поверх, и ускорение."""
    n, hop = 512, 128
    if len(x) < n * 4:
        return np.zeros((36, 1))
    F = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    P = np.abs(np.fft.rfft(F, axis=1)) ** 2
    e = np.unique(np.geomspace(150, 3700, 60) / SR * n // 1).astype(int)
    e = e[np.linspace(0, len(e) - 1, 37).astype(int)] if len(e) >= 37 else np.linspace(10, 236, 37).astype(int)
    B = np.log(np.stack([P[:, a:max(a + 1, b)].sum(1) for a, b in zip(e, e[1:])]) + 1e-7)
    ker = np.ones(61) / 61
    return np.stack([np.clip(r - np.convolve(np.pad(r, 30, "edge"), ker, "valid"), -4, 4) for r in B])


@functools.lru_cache(maxsize=None)
def ref_bands(key: str, k: float, pitch: bool) -> np.ndarray:
    """Баннер, ускоренный в k раз: голос прежний (сжимаем рисунок по времени) или с писком (сжимаем сам звук)."""
    r = ref_sound(key)
    if pitch:
        return bands(np.interp(np.arange(0, len(r), k), np.arange(len(r)), r))
    B = bands(r)
    at = np.arange(0, B.shape[1] - 1, k)
    return np.stack([np.interp(at, np.arange(B.shape[1]), row) for row in B])


def fast_sound(x: np.ndarray) -> dict | None:
    """Ускоренный баннер по звуку: {"key", "k", "t0", "z"} или None. Скорость ищем от 1 до 2,2 грубо, потом уточняем."""
    V = bands(x)
    n = 1 << int(np.ceil(np.log2(V.shape[1] + 450)))
    F = np.fft.rfft(V, n)

    def probe(a):
        key, k, pitch = a
        R = ref_bands(key, k, pitch)
        c = np.fft.irfft((F * np.conj(np.fft.rfft(R, n))).sum(0), n)
        c = np.concatenate([c[-R.shape[1] // 2:], c[:V.shape[1]]])
        j = int(np.argmax(c))
        far = np.delete(c, np.arange(max(0, j - 60), min(len(c), j + 61)))
        return float((c[j] - far.mean()) / (far.std() + 1e-9)), key, k, pitch, (j - (R.shape[1] + 1) // 2) * 128 / SR
    with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        top = max(ex.map(probe, [(key, round(float(k), 3), p) for key in files() for k in np.arange(1, 2.21, .025) for p in (False, True)]))
        top = max(ex.map(probe, [(top[1], round(float(k), 4), top[3]) for k in np.arange(top[2] - .025, top[2] + .026, .005)]))
    return {"key": top[1], "k": top[2], "t0": top[4], "z": top[0]} if top[0] >= HEARD else None


def by_eye(path: str, i: dict) -> list:
    """Поиск по картинке, когда звука нет или он изменён: что и где видно."""
    refs = [(k, t, _thin(ref_frame(k, t))) for k in files() for t in range(2, 68, 6) if ref_frame(k, t)]
    h = int(round(i["h"] * W / i["w"] / 2) * 2)
    raw = _run("ffmpeg", "-v", "error", "-i", path, "-vf", f"fps=1.25,scale={W}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-")
    shots = np.frombuffer(raw[:len(raw) // (W * h) * W * h], np.uint8).reshape(-1, h, W)

    def look(n):
        kp, des = cv2.ORB_create(nfeatures=900, fastThreshold=12).detectAndCompute(shots[n], None)
        ft = (np.float32([k.pt for k in kp]), des) if des is not None and len(kp) > 10 else None
        return (n * .8 + .4, *max(((place(ft, r) or (0,))[0], k, tau / 10) for k, tau, r in refs))
    with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        pts = [p for p in ex.map(look, range(len(shots))) if p[1] >= 18]
    runs = []
    for p in pts:
        if runs and p[0] - runs[-1][-1][0] < 2.5:
            runs[-1].append(p)
        else:
            runs.append([p])
    out = []
    for r in runs:
        key = max({p[2] for p in r}, key=lambda k: sum(p[1] for p in r if p[2] == k))
        at = [t for t in range(1, 68, 2) if ref_frame(key, t)]
        near = [_thin(ref_frame(key, t)) for t in at]
        ts = np.arange(max(0, r[0][0] - 2.4), min(i["dur"] - .05, r[-1][0] + 2.4), .2)

        def score(g):
            ft = feats(g) if g is not None else None
            return [place(ft, n) for n in near]
        with cf.ThreadPoolExecutor(os.cpu_count() or 2) as ex:
            got = list(ex.map(score, frames(path, list(ts), i)))
        M = np.array([[q[0] if q else 0 for q in row] for row in got], float)
        taus = np.array(at) / 10
        if len(ts) < 3 or (M.max(1) >= 14).sum() < 3 or len(taus) < 8:
            continue
        full = np.arange(taus[0], taus[-1] + .05, .2)
        idx = np.abs(taus[None] - full[:, None]).argmin(1)
        _, k, t0 = fit(M[:, idx], ts, full)
        seen = []
        for n, t in enumerate(ts):
            tau = (t - t0) * k
            js = [j for j in range(len(at)) if abs(taus[j] - tau) <= .45 and got[n][j]]
            if js:
                seen.append((t, *max(got[n][j] for j in js)))
        if len(seen) < 3:
            continue
        s, cx, cy = (float(np.median([q[z] for q in seen])) for z in (2, 3, 4))
        _, _, w, h = near[0]
        k = 1.0 if abs(k - 1) < .06 else round(k, 2)
        sec = seen[-1][0] - seen[0][0] + .3
        m = {"from": float(seen[0][0]), "to": float(seen[-1][0]), "sec": round(sec, 1), "part": round(min(6.8, sec * k), 1), "speed": k, "area": round(s * s * w * h / (W * i["h"] * W / i["w"]), 3),
             "dx": round(cx / W - .5, 3), "dy": round(cy * i["w"] / (W * i["h"]) - .5, 3), "n": len(seen)}
        more = [q for q in (measure(path, i, key, t0, .3, k), measure(path, i, key, float(seen[-1][0]) - 6.4, .3)) if q] + [m]
        out.append({"key": key, "t0": round(t0, 2), "sound": 0, "z": 0, **max(more, key=lambda q: q["part"])})
    return out


def find(path: str) -> dict:
    """{"dur", "items": [{key, t0, sec, area, dx, dy, sound}]}"""
    i = info(path)
    items = []
    for key, t0, a, b, z in by_sound(sound(path)) if i["audio"] else []:
        m = measure(path, i, key, t0)
        if m is None and not key.startswith("drops"):                # картинка у некоторых баннеров общая, а звук разный: пробуем соседние
            m = next((x for k in files() if not k.startswith("drops") and k != key for x in [measure(path, i, k, t0, .8)] if x), None)
        items.append({"key": key, "t0": round(t0, 2), "sound": round(b - a, 1), "z": round(z, 1), **(m or {"sec": 0, "area": 0, "dx": 0, "dy": 0, "from": a, "to": b})})
    if i["audio"] and not any(q["sec"] >= 1 and q["sound"] >= 2.5 for q in items):       # на обычной скорости не нашёлся: может, ускорен
        f = fast_sound(sound(path))
        twins = [k for k in files() if k.startswith("drops")] if f and f["key"].startswith("drops") else [f["key"]] if f else []      # у «Дропс» 2D и 3D один звук
        m = max(({**q, "key": k} for k in twins for q in [measure(path, i, k, f["t0"], .4, f["k"])] if q), key=lambda q: q["n"], default=None)
        if m and m["n"] >= 3:
            items = [{"t0": round(f["t0"], 2), "sound": m["sec"], "z": round(f["z"], 1), **m}]
    if not any(q["sec"] >= 1 and q["sound"] >= 1.5 for q in items):       # звук вырезан или тонет в музыке
        for m in by_eye(path, i):
            near = [q for q in items if q["sec"] and m["from"] - 3 < q["from"] < m["to"] + 3]
            items = [q for q in items if q["sec"] and q not in near] + [m]
    return {"dur": round(i["dur"], 1), "items": sorted(items, key=lambda q: q["t0"])}


def rules(r: dict) -> list[tuple[str, str]]:
    """Нарушения: [("bad" | "ask", текст)]. Пусто — баннер стоит по правилам."""
    seen = [q for q in r["items"] if q["sec"] > 0]
    if not seen:
        return [("bad", "слышно баннер, но на экране его не видно" if r["items"] else "баннера нет или он без звука")]
    out, dur = [], r["dur"]
    q = max(seen, key=lambda q: (q["sec"], q["sound"]))
    k = q.get("speed") or 1
    if q["sound"] < 1.5:
        out.append(("bad", "звука баннера не слышно"))
    if k > MAX_SPEED + .06:
        out.append(("bad", f"баннер ускорен в {k:g} раза, можно до {MAX_SPEED:g}"))
    if q.get("part", q["sec"]) < MIN_SEC - .2:                       # ускорять можно, резать нельзя: считаем, сколько самого баннера показали
        out.append(("bad", f"баннер обрезан: показано {q.get('part', q['sec']):g} с, нужно от {MIN_SEC:g}"))
    if q["area"] < MIN_AREA:
        out.append(("bad", f"баннер мелкий: {round(q['area'] * 100)}% кадра, нужно 25%"))
    if abs(q["dx"]) > OFF or abs(q["dy"]) > OFF:
        side = [n for on, n in ((q["dy"] < -OFF, "выше"), (q["dy"] > OFF, "ниже"), (q["dx"] < -OFF, "левее"), (q["dx"] > OFF, "правее")) if on]
        out.append(("bad", f"баннер не по центру, {' и '.join(side)}"))
    mid = [(s["from"] + s["to"]) / 2 for s in seen]
    clock = lambda t: f"{int(t) // 60}:{int(t) % 60:02d}"  # noqa: E731
    if dur <= 121:
        if min(abs(m - dur / 2) for m in mid) > max(5, dur * .12):
            out.append(("bad", f"баннер на {clock(seen[0]['from'])}, а должен быть в середине, около {clock(dur / 2 - 3)}"))
    else:
        for want in (30, 90):
            if not any(abs(s["from"] - want) <= 10 or s["from"] <= want <= s["to"] for s in seen):
                out.append(("bad", f"нет баннера на {clock(want)}: ролик длиннее 2 минут, нужны два"))
    return out


if __name__ == "__main__":
    res = find(sys.argv[1])
    print(json.dumps({**res, "rules": rules(res)}, ensure_ascii=False))
