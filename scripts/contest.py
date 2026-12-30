#!/usr/bin/env python3
"""«🎟 Розыгрыши»: проверка роликов участников и таблица билетов. Запускает bot/contest.js через воркфлоу contest.

check — новые ссылки: открытая страница ролика и канала, сам ролик (баннер, копии, чужая реклама в кадре);
table — освежить просмотры у всех заявок и собрать итоговую таблицу.
Заявки лежат в хранилище бота, не в репозитории: он публичный. По той же причине ники и ссылки не печатаем в журнал.

Билет = ролик, прошедший все пункты; с одного автора один билет в день. «bad» — билета нет, «ask» — решает владелец («да 12» / «нет 12»).
Проверка без чата:  contest.py --links "https://www.tiktok.com/@ник/video/123 …" [--cfg '{"tag": "windrop", …}']"""
import argparse
import base64
import concurrent.futures as cf
import datetime as dt
import glob
import hashlib
import io
import json
import os
import re
import statistics as st
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contest_banner as cb  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MSK = dt.timezone(dt.timedelta(hours=3))
UA = {"user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/131 Safari/537.36"}
LINK = re.compile(r"tiktok\.com/@([\w.]+)/(video|photo)/(\d+)")
fmt = lambda n: f"{n:,}".replace(",", " ")  # noqa: E731


def norm(s: str) -> str:
    """Хештег без регистра: #забегWinDrop = #ЗАБЕГWINDROP = #забегwindrop."""
    return (s or "").strip().lstrip("#").casefold().replace("ё", "е")


# ---------- страница ролика ----------
def _struct(d: str) -> tuple[dict | None, str]:
    for name in sorted(glob.glob(d + "/*.dump")):
        m = re.search(r'id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>', open(name, encoding="utf-8", errors="replace").read(), re.S)
        det = (json.loads(m[1]).get("__DEFAULT_SCOPE__", {}).get("webapp.video-detail") or {}) if m else {}
        it = (det.get("itemInfo") or {}).get("itemStruct")
        if it:
            return it, ""
        if det.get("statusCode"):
            return None, "ролик удалён, скрыт или закрыт"
    return None, ""


def fetch(user: str, vid: str, d: str, video: bool) -> tuple[dict | None, str, str]:
    """(данные страницы, почему недоступен, файл ролика). Пустая причина без данных — TikTok не ответил."""
    it, why = None, ""
    for i in range(3):
        try:
            subprocess.run([sys.executable, "-m", "yt_dlp", "-q", "--no-warnings", "--write-pages", *([] if video else ["--skip-download"]),
                            "-f", "b[height<=1300][vcodec^=h264]/b[height<=1300]/b", "--max-filesize", "150M", "-o", "v.%(ext)s", f"https://www.tiktok.com/@{user}/video/{vid}"],
                           cwd=d, capture_output=True, timeout=120)
        except subprocess.TimeoutExpired:
            pass
        got, w = _struct(d)
        it, why = got or it, w or why
        path = next(iter(glob.glob(d + "/v.*")), "")
        if why or (it and (path or not video)):
            return it, "" if it else why, path
        time.sleep(3 * (i + 1))
    return it, why, ""


def resolve(url: str) -> tuple[str, str, str] | None:
    """(ник, вид, номер) из любой ссылки TikTok, короткие vm./vt. раскрываем."""
    for _ in range(4):
        m = LINK.search(url)
        if m:
            return m[1], m[2], m[3]
        try:
            r = requests.get(url, headers=UA, timeout=20, allow_redirects=False)
        except requests.RequestException:
            return None
        nxt = requests.compat.urljoin(url, r.headers.get("location") or "")
        if not r.headers.get("location") or not re.search(r"^https://([\w-]+\.)*tiktok\.com/", nxt):
            return None
        url = nxt
    return None


def facts(it: dict) -> dict:
    """То, что меняется со временем: просмотры, реакции, подпись."""
    s, a = it.get("statsV2") or it.get("stats") or {}, it.get("author") or {}
    n = lambda k: int(s.get(k) or 0)  # noqa: E731
    tags = [x.get("hashtagName") or "" for x in it.get("textExtra") or []] + re.findall(r"#([\w.]+)", it.get("desc") or "")
    return {"user": a.get("uniqueId") or "", "t": int(it.get("createTime") or 0), "v": n("playCount"), "like": n("diggCount"), "com": n("commentCount"),
            "sh": n("shareCount") + n("repostCount"), "save": n("collectCount"), "fol": int((it.get("authorStats") or {}).get("followerCount") or 0),
            "tags": sorted({norm(t) for t in tags if t})[:40], "gone": ""}


# ---------- канал: чужая реклама и обычные просмотры ----------
_B = json.load(open(os.path.join(ROOT, "config", "contest-brands.json"), encoding="utf-8"))


def brand_in(text: str) -> str:
    """Название чужого проекта в тексте или ''. Короткие обычные слова (whole) — только отдельным словом."""
    low = (text or "").casefold()
    flat = re.sub(r"[\s._\-|•]+", "", low)
    words = set(re.findall(r"\w+", low))
    return next((b for b in _B["brands"] if (b in words if b in _B["whole"] else b in flat)), "")


def channel(user: str) -> dict:
    from tg_stats import public_videos
    try:
        r = subprocess.run([sys.executable, "-m", "yt_dlp", "--flat-playlist", "-j", "--no-warnings", "--playlist-end", "30", f"https://www.tiktok.com/@{user}"],
                           capture_output=True, text=True, timeout=120)
        raw = [json.loads(x) for x in r.stdout.splitlines()]
        vids = public_videos(user) if not raw else [{"id": str(d["id"]), "video_description": d.get("description") or d.get("title") or "", "create_time": d.get("timestamp") or 0,
                                                     "view_count": d.get("view_count"), "cover": ((d.get("thumbnails") or [{}])[-1]).get("url")} for d in raw]
    except Exception:  # noqa: BLE001
        return {"ok": False, "ads": [], "vids": []}
    ads = []
    for v in vids:
        b = brand_in(v["video_description"])
        if b:
            ads.append(f"{b} в подписи ролика от {dt.datetime.fromtimestamp(v['create_time'], MSK):%d.%m}")
    return {"ok": True, "ads": ads[:3], "vids": vids}


# ---------- накрутка ----------
def fake(r: dict) -> list[str]:
    """Признаки накрутки по открытым цифрам. Доказательство видно только в статистике автора, поэтому это повод попросить запись экрана."""
    v, out = r["v"], []
    if v < 500:
        return out
    act = r["like"] + r["com"] + r["sh"] + r["save"]
    if r["like"] / v < .003:
        out.append(f"лайков {r['like']} на {fmt(v)} просмотров")
    elif act / v < .006:
        out.append(f"всего {act} реакций на {fmt(v)} просмотров")
    if r["like"] / v > .45:
        out.append(f"лайков {round(r['like'] / v * 100)}% от просмотров, обычно до 20%")
    if v >= 10000 and r["com"] == 0 and r.get("cs") != 1:
        out.append(f"{fmt(v)} просмотров и ни одного комментария")
    if r.get("med") and v > 20 * r["med"] and v > 5000 and act / v < .02:
        out.append(f"в {round(v / r['med'])} раз больше обычного для канала при слабых реакциях")
    return out


# ---------- копии ----------
_K = np.arange(1, 9)


def _hash(g) -> int:
    d = cv2.dct(cv2.resize(g, (32, 32), interpolation=cv2.INTER_AREA).astype(np.float32))[1:9, 1:9].flatten()
    return int("".join("1" if x else "0" for x in d > np.median(d)), 2)


def prints(path: str, skip: list) -> tuple[str, str]:
    """Отпечатки кадров раз в две секунды и те же кадры зеркально. Баннер пропускаем: он у всех одинаковый."""
    raw = cb._run("ffmpeg", "-v", "error", "-i", path, "-vf", "fps=1/2,scale=144:256", "-frames:v", 90, "-f", "rawvideo", "-pix_fmt", "gray", "-")
    a, b = [], []
    for n, g in enumerate(np.frombuffer(raw[:len(raw) // 36864 * 36864], np.uint8).reshape(-1, 256, 144)):
        if any(q["from"] - 1 < n * 2 + 1 < q["to"] + 1 for q in skip):
            continue
        g = g[26:230, 7:137]                                    # края чаще всего и меняют: рамка, плашки, полоски
        if g.std() > 14:
            a.append(f"{_hash(g):016x}")
            b.append(f"{_hash(cv2.flip(g, 1)):016x}")
    return "".join(a), "".join(b)


def _bits(h: str) -> np.ndarray:
    return np.unpackbits(np.frombuffer(bytes.fromhex(h), np.uint8).reshape(-1, 8), axis=1) if h else np.zeros((0, 64), np.uint8)


def same(a: dict, b: dict) -> float:
    """Доля кадров a, которые есть в b (прямо или зеркально)."""
    x, best = _bits(a.get("ph", "")), 0.0
    for key in ("ph", "phm"):
        y = _bits(b.get(key, ""))
        if len(x) < 5 or len(y) < 5:
            continue
        near = (np.count_nonzero(x[:, None] != y[None], axis=2).min(1) <= 8)
        best = max(best, float(near.mean()))
    return best


# ---------- картинка: чужие логотипы и ники ----------
ASK = """Тебе дают кадры из одного TikTok-ролика или обложки роликов одного канала. Найди РЕКЛАМУ сторонних сервисов: сайты с кейсами и скинами, казино, ставки, магазины аккаунтов, VPN, боты, промокоды. И водяные знаки с чужим ником (@имя).
НЕ считай рекламой: WinDrop (это наш проект), TikTok, Telegram, YouTube, Twitch, Kick, CapCut, Steam, Counter-Strike, Dota, Roblox, названия фильмов и сериалов, субтитры, интерфейс игры.
Пиши только то, что реально прочитал на картинке. Не уверен — не пиши.
Верни строго JSON: {"ads": ["название"], "nicks": ["@имя"]}. Ничего нет — пустые списки."""
OURS = re.compile(r"windrop|виндроп|tiktok|telegram|youtube|twitch|kick|capcut|steam|counter|cs ?2|cs:?go|dota|roblox|netflix", re.I)


def look(images: list) -> dict | None:
    """Ответ нейронки Cloudflare или None, если она не ответила."""
    tok, acc = ((os.environ.get(k) or "").strip() for k in ("CLOUDFLARE_API_TOKEN", "CLOUDFLARE_ACCOUNT_ID"))
    if not (tok and acc and images):
        return None
    tiles = [cv2.resize(im, (270, 480), interpolation=cv2.INTER_AREA) for im in images[:8]]
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 4)
    sheet = np.vstack([np.hstack(tiles[k:k + 4]) for k in range(0, len(tiles), 4)])
    jpg = base64.b64encode(cv2.imencode(".jpg", sheet, [cv2.IMWRITE_JPEG_QUALITY, 84])[1].tobytes()).decode()
    for model in ("@cf/meta/llama-4-scout-17b-16e-instruct", "@cf/mistralai/mistral-small-3.1-24b-instruct"):
        try:
            r = requests.post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/v1/chat/completions", timeout=90, headers={"Authorization": f"Bearer {tok}"},
                              json={"model": model, "temperature": 0, "max_tokens": 300, "messages": [{"role": "system", "content": ASK}, {"role": "user", "content": [
                                  {"type": "text", "text": "Кадры:"}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + jpg}}]}]})
            raw = r.json()["choices"][0]["message"]["content"]
            j = json.loads(re.search(r"\{.*\}", raw if isinstance(raw, str) else json.dumps(raw), re.S)[0])
            clean = lambda k: [str(x)[:40] for x in j.get(k) or [] if str(x).strip() and not OURS.search(str(x))][:3]  # noqa: E731
            return {"ads": clean("ads"), "nicks": [x for x in clean("nicks") if x.startswith("@")]}
        except Exception as e:  # noqa: BLE001
            print("нейронка:", type(e).__name__, flush=True)
    return None


def shots(path: str, dur: float, skip: list) -> list:
    out = []
    for k in range(8):
        t = dur * (k + .5) / 8
        for q in skip:
            if q["from"] - .5 < t < q["to"] + .5:
                t = min(dur - .3, q["to"] + 1)
        raw = cb._run("ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", 1, "-vf", "scale=540:960", "-f", "rawvideo", "-pix_fmt", "bgr24", "-")
        if len(raw) >= 540 * 960 * 3:
            out.append(np.frombuffer(raw[:540 * 960 * 3], np.uint8).reshape(960, 540, 3))
    return out


def covers(vids: list, vid: str) -> list:
    out = []
    for v in [v for v in vids if v["id"] != vid and v.get("cover")][:8]:
        try:
            im = cv2.imdecode(np.frombuffer(requests.get(v["cover"], headers=UA, timeout=15).content, np.uint8), cv2.IMREAD_COLOR)
        except requests.RequestException:
            continue
        if im is not None:
            out.append(im)
    return out


# ---------- одна заявка ----------
def examine(link: dict, chans: dict) -> dict:
    """Полная проверка ссылки. Поле issues — то, что со временем не меняется: баннер, реклама, чужое."""
    got = resolve(link["url"])
    rec = {"url": link["url"][:200], "nick": link.get("nick") or "", "issues": [], "notes": [], "at": int(time.time())}
    if not got:
        return {**rec, "id": hashlib.md5(link["url"].encode()).hexdigest()[:12], "user": "", "gone": "ссылка не открывается"}
    user, kind, vid = got
    rec.update(id=vid, user=user, url=f"https://www.tiktok.com/@{user}/{kind}/{vid}")
    if kind == "photo":
        return {**rec, "gone": "это фото, а не видео"}
    with tempfile.TemporaryDirectory() as d:
        it, why, path = fetch(user, vid, d, True)
        if not it:
            return {**rec, "gone": why or "TikTok не ответил, кинь ссылку ещё раз", "retry": not why}
        rec.update(facts(it))
        user = rec["user"] = rec["user"] or user
        rec["cs"] = it.get("itemCommentStatus")
        iss, notes = rec["issues"], rec["notes"]
        # канал
        lock, box = chans.setdefault(user, (__import__("threading").Lock(), {}))
        with lock:
            if not box:
                box.update(channel(user))
                box["eye"] = look(covers(box["vids"], vid)) if box["ok"] else None
        usual = [v["view_count"] for v in box["vids"] if v["id"] != vid and v.get("view_count")]
        rec["med"] = int(st.median(usual)) if len(usual) >= 5 else 0
        b = brand_in((it.get("author") or {}).get("signature"))
        if b:
            iss.append(["bad", "ads", f"реклама {b} в описании профиля"])
        if box["ads"]:
            iss.append(["bad", "ads", "чужая реклама на канале: " + "; ".join(box["ads"])])
        if box["eye"] and box["eye"]["ads"]:
            iss.append(["ask", "ads", "на обложках канала похоже на рекламу: " + ", ".join(box["eye"]["ads"])])
        if not box["ok"]:
            iss.append(["ask", "ads", "канал не открылся, чужую рекламу не проверил"])
        # дуэт, склейка, чужой звук
        for k, name in (("duetInfo", "дуэт"), ("stitchInfo", "склейка с чужим роликом")):
            if str(((it.get(k) or {}) if isinstance(it.get(k), dict) else {}).get(k.replace("Info", "FromId")) or "0") not in ("0", ""):
                iss.append(["ask", "copy", name])
        mu = it.get("music") or {}
        if mu.get("original") and mu.get("authorName") and mu["authorName"] != (it.get("author") or {}).get("nickname"):
            notes.append(f"звук взят у «{str(mu['authorName'])[:30]}»")
        if not path:
            iss.append(["ask", "banner", "ролик не скачался, баннер не проверил"])
            return rec
        # сам ролик
        try:
            bn = cb.find(path)
            rec["bn"] = [{k: q.get(k) for k in ("key", "sec", "area", "sound", "part", "speed")} | {"at": round(q["from"], 1)} for q in bn["items"] if q["sec"]][:3]
            rec["dur"] = bn["dur"]
            iss += [[lvl, "banner", text] for lvl, text in cb.rules(bn)]
            skip = [q for q in bn["items"] if q["sec"]]
        except Exception as e:  # noqa: BLE001
            print("баннер:", type(e).__name__, str(e)[:120], flush=True)
            iss.append(["ask", "banner", "не смог разобрать видео, посмотри баннер сам"])
            return rec
        rec["ph"], rec["phm"] = prints(path, skip)
        eye = look(shots(path, bn["dur"], skip))
        rec["eye"] = int(eye is not None)
        if eye and eye["ads"]:
            iss.append(["ask", "ads", "в ролике похоже на рекламу: " + ", ".join(eye["ads"])])
        alien = [n for n in (eye or {}).get("nicks", []) if norm(n.lstrip("@")) not in (norm(user), norm(rec["nick"].lstrip("@")))]
        if alien:
            iss.append(["ask", "copy", "в кадре чужой ник " + ", ".join(alien)])
    return rec


# ---------- решение ----------
def day(t: int) -> str:
    return dt.datetime.fromtimestamp(t, MSK).strftime("%d.%m")


def judge(recs: list, cfg: dict) -> list:
    """Каждой заявке: st (ok / ask / bad), why — причины, ticket — номер билета. Заявки не меняем, возвращаем новые."""
    out = []
    for r in sorted(recs, key=lambda r: (r.get("t") or 0, r["n"])):
        r = {**r, "ticket": 0}
        iss = [list(x) for x in r.get("issues") or []]
        if r.get("gone"):
            iss = [["bad", "gone", r["gone"]]]
        else:
            if norm(cfg["tag"]) not in r["tags"]:
                iss.append(["bad", "tag", f"нет хештега #{cfg['tag']}"])
            if r["t"] < cfg["from"]:
                iss.append(["bad", "date", f"вышел {day(r['t'])}, до начала розыгрыша"])
            elif r["t"] > cfg["to"]:
                iss.append(["bad", "date", "вышел после окончания приёма"])
            if r["v"] < cfg["min"]:
                iss.append(["bad", "views", f"просмотров {fmt(r['v'])}, нужно {fmt(cfg['min'])}"])
            iss += [["ask", "fake", "похоже на накрутку: " + x] for x in fake(r)]
            for o in out:                                                          # раньше вышедшие
                if o.get("gone") or o["id"] == r["id"]:
                    continue
                k = same(r, o)
                if k >= .5:
                    mine = o["user"] == r["user"]
                    iss.append(["bad" if mine else "ask", "copy", f"{round(k * 100)}% кадров как в заявке {o['n']}" + (", ролик залит повторно" if mine else f" (@{o['user']}), та вышла раньше")])
                    break
        r["iss"] = iss
        r["st"] = "bad" if any(x[0] == "bad" for x in iss) else "ask" if iss else "ok"
        r["why"] = [x[2] for x in sorted(iss, key=lambda x: x[0] != "bad")]
        if r.get("man") == 1:
            r["st"], r["why"] = "ok", ["зачёл владелец"]
        elif r.get("man") == 0:
            r["st"], r["why"] = "bad", ["снял владелец"]
        out.append(r)
    taken, no = {}, 0
    who = lambda r: norm((r.get("nick") or "").lstrip("@")) or norm(r["user"])  # noqa: E731
    link = {norm(r["user"]): who(r) for r in out if r.get("nick")}                  # ник в Telegram дали хотя бы раз — он и есть человек
    for r in sorted(out, key=lambda r: (r["st"] != "ok", r.get("t") or 0)):
        if r["st"] != "ok":
            continue
        key = (link.get(norm(r["user"]), who(r)), day(r["t"]) if r.get("t") else r["id"])
        if key in taken:
            r["st"], r["why"] = "bad", [f"второй ролик за {key[1]}, билет уже дала заявка {taken[key]}"]
        else:
            taken[key] = r["n"]
            no += 1
            r["ticket"] = no
    return out


# ---------- ответ ----------
def esc(s) -> str:
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def row(r: dict) -> str:
    icon = {"ok": "✅", "ask": "🟡", "bad": "❌"}[r["st"]]
    head = f'{icon} <b>{r["n"]}</b> · <a href="{esc(r["url"])}">{"@" + esc(r["user"]) if r["user"] else "ссылка"}</a>'
    if r.get("t"):
        head += f" · {day(r['t'])} · {fmt(r['v'])} просм."
    return head + "".join(f"\n    — {esc(w)}" for w in r["why"])


def totals(rs: list) -> str:
    n = {k: sum(r["st"] == k for r in rs) for k in ("ok", "ask", "bad")}
    people = len({norm(r["user"]) for r in rs if r["ticket"]})
    return f"🎟 Билетов: <b>{n['ok']}</b> (авторов: {people}) · 🟡 решить тебе: {n['ask']} · ❌ не прошли: {n['bad']}"


def texts(head: str, rows: list, tail: str) -> list:
    out, cur = [], head
    for x in rows + [tail]:
        if len(cur) + len(x) > 3600:
            out.append(cur)
            cur = ""
        cur += ("\n\n" if cur else "") + x
    return out + [cur]


def sheet(rs: list, cfg: dict) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    wb = Workbook()
    hot, red, yel = (PatternFill("solid", fgColor=c) for c in ("C6EFCE", "FFC7CE", "FFEB9C"))

    def fill(ws, head, rows, widths):
        ws.append(head)
        for c in ws[1]:
            c.font, c.fill = Font(bold=True, color="FFFFFF"), PatternFill("solid", fgColor="7A2BF5")
        for x in rows:
            ws.append([("'" + v if isinstance(v, str) and v[:1] in "=+-" else v) for v in x])
        for k, w in enumerate(widths):
            ws.column_dimensions["ABCDEFGHIJKLMNOP"[k]].width = w
        for line in ws.iter_rows(min_row=2):
            for c in line:
                c.alignment = Alignment(vertical="top", wrap_text=True)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
    ws = wb.active
    ws.title = "Билеты"
    fill(ws, ["Билет", "TikTok", "Telegram", "Дата", "Просмотры", "Ссылка"],
         [[r["ticket"], "@" + r["user"], r.get("nick") or "", day(r["t"]) if r.get("t") else "", r.get("v") or 0, r["url"]] for r in sorted(rs, key=lambda r: r["ticket"]) if r["ticket"]],
         [8, 24, 20, 9, 12, 62])
    ws = wb.create_sheet("Все заявки")
    kinds = [("tag", "Хештег"), ("date", "Дата"), ("views", "Просмотры"), ("banner", "Баннер"), ("fake", "Накрутка"), ("copy", "Чужое видео"), ("ads", "Чужая реклама")]
    rows = []
    for r in sorted(rs, key=lambda r: r["n"]):
        cell = lambda k: "—" if r.get("gone") else "; ".join(x[2] for x in r["iss"] if x[1] == k) or "ок"  # noqa: E731, B023
        rows.append([r["n"], {"ok": "билет", "ask": "решить", "bad": "нет"}[r["st"]], r["ticket"] or "", "@" + r["user"] if r["user"] else "", r.get("nick") or "", day(r["t"]) if r.get("t") else "", r.get("v") or 0,
                     *[cell(k) for k, _ in kinds], "; ".join(r["why"] if r["st"] != "ok" or r.get("man") == 1 else []) + ("" if not r.get("notes") else " · " + "; ".join(r["notes"])), r["url"]])
    fill(ws, ["Заявка", "Итог", "Билет", "TikTok", "Telegram", "Вышел", "Просм.", *[n for _, n in kinds], "Почему", "Ссылка"], rows, [8, 9, 7, 20, 16, 8, 10, 22, 22, 22, 34, 34, 34, 34, 44, 50])
    for line in ws.iter_rows(min_row=2):
        line[1].fill = {"билет": hot, "решить": yel, "нет": red}[line[1].value]
        for c in line[7:14]:
            if c.value not in ("ок", "—"):
                c.fill = yel if line[1].value == "решить" else red
    b = io.BytesIO()
    wb.save(b)
    return b.getvalue()


# ---------- бот ----------
def bot(body: dict) -> dict:
    """Хранилище заявок в боте (bot/contest.js, POST /contest)."""
    import tg
    secret = hashlib.sha256((os.environ["TG_BOT_TOKEN"].strip() + ":webhook").encode()).hexdigest()[:48]           # как в deploy-bot.yml
    url = tg.call("getWebhookInfo")["url"].rstrip("/") + "/contest"
    for i in range(4):
        try:
            r = requests.post(url, json=body, headers={"X-Telegram-Bot-Api-Secret-Token": secret}, timeout=40)
            if r.ok:
                return r.json()
            print("бот:", r.status_code, flush=True)
        except requests.RequestException as e:
            print("бот:", type(e).__name__, flush=True)
        time.sleep(3 * (i + 1))
    raise RuntimeError("хранилище бота не ответило")


def refresh(r: dict) -> dict | None:
    if not re.fullmatch(r"\d+", r["id"]) or r.get("gone") == "это фото, а не видео" or r.get("retry"):
        return None
    with tempfile.TemporaryDirectory() as d:
        it, why, _ = fetch(r["user"], r["id"], d, False)
    if it:
        return {**r, **{k: v for k, v in facts(it).items() if k != "user"}}
    return {**r, "gone": why} if why else None


def answer(p: dict, head: str, show: list, rs: list, cfg: dict, ask_tail: bool = True):
    import tg
    asks = [r["n"] for r in rs if r["st"] == "ask"]
    tail = totals(rs)
    if asks and ask_tail:
        tail += f"\n\n🟡 Посмотри и реши сам: «да {asks[0]}» — билет дать, «нет {asks[0]}» — не давать. Можно пачкой: «да {' '.join(map(str, asks[:3]))}»."
    blind = [r["n"] for r in show if r["st"] == "ok" and r.get("eye") == 0]
    if blind:
        tail += "\n\n⚠️ Логотипы в кадре не проверил, нейронка не ответила: заявки " + ", ".join(map(str, blind[:30])) + ". Глянь их сам."
    parts = texts(head, [row(r) for r in show], tail)
    for k, t in enumerate(parts):
        if k == 0 and p.get("ack_id"):
            tg.edit_text(p["chat_id"], p["ack_id"], t)
        else:
            tg.send_text(p["chat_id"], None, t)
    name = re.sub(r"\W+", "_", cfg["tag"])[:40]
    tg.call("sendDocument", chat_id=p["chat_id"], files={"document": (f"{name}_{dt.datetime.now(MSK):%d.%m_%H-%M}.xlsx", io.BytesIO(sheet(rs, cfg)))},
            caption="Лист «Билеты» — для розыгрыша, «Все заявки» — что не так у каждой.")


def run(p: dict):
    import tg
    cfg = p["cfg"]
    try:
        if p["act"] == "table":
            old = bot({"act": "all", "cid": cfg["cid"]})["all"]
            with cf.ThreadPoolExecutor(6) as ex:
                new = list(ex.map(refresh, old))
            fresh = [x for x in new if x]
            rs = judge(bot({"act": "add", "cid": cfg["cid"], "items": fresh})["all"] if fresh else old, cfg)
            miss = sum(x is None and not o.get("gone") for x, o in zip(new, old))
            print(f"таблица: заявок {len(old)}, обновил {len(fresh)}, без ответа {miss}", flush=True)
            head = f"📋 <b>#{esc(cfg['tag'])}</b>, на {dt.datetime.now(MSK):%d.%m %H:%M} МСК" + (f"\n⚠️ У {miss} роликов TikTok не ответил, там прошлые цифры." if miss else "")
            return answer(p, head, [r for r in rs if r["st"] == "ask"], rs, cfg)
        links, chans = p["links"], {}
        with cf.ThreadPoolExecutor(3) as ex:
            got = list(ex.map(lambda x: safe(x, chans), links))
        ids = {r["id"] for r in got}
        print(f"проверил {len(got)}", flush=True)
        rs = judge(bot({"act": "add", "cid": cfg["cid"], "items": got})["all"], cfg)
        show = [r for r in sorted(rs, key=lambda r: r["n"]) if r["id"] in ids]
        answer(p, f"🎟 <b>#{esc(cfg['tag'])}</b>: проверил {len(show)}", show, rs, cfg)
    except Exception as e:  # noqa: BLE001
        print("ошибка:", type(e).__name__, flush=True)
        tg.edit_text(p["chat_id"], p["ack_id"], "❌ Проверка сорвалась. Кинь ссылки ещё раз, уже проверенные не потеряются.") if p.get("ack_id") else None
        raise


def safe(link: dict, chans: dict) -> dict:
    try:
        return examine(link, chans)
    except Exception as e:  # noqa: BLE001
        print("ролик:", type(e).__name__, str(e)[:100], flush=True)
        m = LINK.search(link["url"])
        return {"id": m[3] if m else hashlib.md5(link["url"].encode()).hexdigest()[:12], "user": m[1] if m else "", "url": link["url"][:200], "nick": link.get("nick") or "",
                "issues": [], "notes": [], "gone": "не смог проверить, кинь ссылку ещё раз", "retry": True}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--event", help="файл события GitHub: задание не попадает в журнал")
    ap.add_argument("--links", default="")
    ap.add_argument("--cfg", default="{}")
    ap.add_argument("--xlsx", default="")
    a = ap.parse_args()
    if a.event:
        return run(json.load(open(a.event, encoding="utf-8"))["client_payload"])
    cfg = {"tag": "windrop", "from": 0, "to": 4102444800, "min": 1000, "cid": "test", **json.loads(a.cfg)}
    chans = {}
    with cf.ThreadPoolExecutor(2) as ex:
        got = list(ex.map(lambda u: safe({"url": u}, chans), a.links.split()))
    rs = judge([{**r, "n": k} for k, r in enumerate(got, 1)], cfg)
    print("\n\n".join(texts("Проверка", [row(r) + (f"\n    ({'; '.join(r['notes'])})" if r["notes"] else "") for r in rs], totals(rs))))
    if a.xlsx:
        open(a.xlsx, "wb").write(sheet(rs, cfg))


if __name__ == "__main__":
    main()
