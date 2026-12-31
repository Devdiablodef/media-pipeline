"""Сериалы из Диска в Telegram-канал SHM без участия владельца (просьба от 27.12: «чтобы все автоматом постилось»).

Папка TikTok/Сериалы в канал/<Название сериала>/ — внутри серии с номером в имени. Час без изменений и номера подряд — пост выходит сам,
сразу всем сериалом, альбомами до 10 серий. Доложили следующие серии — они выйдут отдельным постом. Ролик с баннером WinDrop не выкладываем: в канале их быть не должно.
Что уже вышло — stats/serials.json; запись уходит в репозиторий ДО отправки: лучше не выложить, чем выложить дважды."""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import banner  # noqa: E402
import describe  # noqa: E402
import drive_cleanup  # noqa: E402
import gdrive  # noqa: E402
import gdrive_sync  # noqa: E402
import serial_post  # noqa: E402
import tg  # noqa: E402

FOLDER = "Сериалы в канал"
STATE = os.path.join(describe.ROOT, "stats", "serials.json")
QUIET = dt.timedelta(hours=1)
NUM = [re.compile(p, re.I) for p in (r"сери[яи]\s*№?\s*(\d{1,3})", r"(\d{1,3})\s*[-–—]?\s*(?:я\s+)?сери", r"\s[—–-]\s+(\d{1,3})\s+[—–-]\s", r"^\s*(\d{1,3})(?!\d)", r"(?<!\d)(\d{1,3})\s*\.\w+$")]


def number(name: str) -> int | None:
    return next((int(m[1]) for r in NUM if (m := r.search(name))), None)


def ep_title(name: str) -> str:
    """Название серии из «Сериал — 02 — Название.mp4», «02 Название.mp4», «Серия 2 - Название.mp4»; нет — пусто."""
    base = re.sub(r"\.\w+$", "", name).strip()
    m = re.search(r"(?:^|\s[—–-]\s+)(?:серия\s*)?\d{1,3}\s*[—–.:-]*\s+(.+)$", base, re.I)
    t = m[1].strip(" «»\"—–-") if m else ""
    return "" if re.match(r"сери", t, re.I) else t


def serials(files: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for f in files:
        p = (f.get("folder") or "").split("/")
        if len(p) == 2 and p[0] == FOLDER and gdrive_sync.VIDEO_EXT_RE.search(f["name"]):
            out.setdefault(p[1], []).append(f)
    return out


def plan(files: list[dict], done: int, now: dt.datetime) -> tuple[list[tuple[int, dict]], str]:
    """(серии к публикации, что мешает). Пусто и пусто — просто рано или нечего."""
    if not files or now - max(gdrive_sync._ts(f.get(k) or f["modified"]) for f in files for k in ("created", "modified")) < QUIET:  # noqa: SLF001
        return [], ""
    by: dict[int, dict] = {}
    for f in files:
        n = number(f["name"])
        if n is None:
            return [], f"не понял номер серии в имени «{f['name']}». Назови, например: 02 Название.mp4"
        if n in by:
            return [], f"два файла с номером {n}: «{by[n]['name']}» и «{f['name']}». Оставь один"
        by[n] = f
    new = sorted(n for n in by if n > done)
    if not new or (not done and len(by) < 2):
        return [], ""
    miss = [n for n in range(done + 1, new[-1] + 1) if n not in by]
    if miss:
        return [], f"не хватает серий: {', '.join(map(str, miss))}"
    return [(n, by[n]) for n in new], ""


def split(nums: list[int], k: int = serial_post.ALBUM) -> list[tuple[int, int]]:
    """Поровну по альбомам: 13 серий — 7 и 6, а не 10 и 3."""
    parts = -(-len(nums) // k)
    size, extra, out, i = len(nums) // parts, len(nums) % parts, [], 0
    for j in range(parts):
        n = size + (j < extra)
        out.append((nums[i], nums[i + n - 1]))
        i += n
    return out


def key(title: str) -> str:
    """«Там, за дверью» и «ТАМ ЗА ДВЕРЬЮ» — один сериал."""
    return gdrive.words(title).strip()


def save(state: dict, note: str):
    with open(STATE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    run = lambda *a: subprocess.run(["git", *a], cwd=describe.ROOT, check=False, capture_output=True).returncode      # noqa: E731
    run("config", "user.name", "farm-bot")
    run("config", "user.email", "farm-bot@users.noreply.github.com")
    run("add", STATE)
    run("commit", "-m", f"serials: {note}")
    for _ in range(4):
        if run("pull", "--rebase") == 0 and run("push") == 0:
            return
    raise RuntimeError("не смог записать, что уже вышло, поэтому ничего не выложил")


def teaser(video: str, title: str) -> tuple[str, object]:
    """Завязка для поста и кадр на обложку первой серии."""
    data, _ = describe.analyze(video, f"Первая серия сериала «{title}». description — завязка сериала для поста: две короткие интригующие фразы на «ты» или от третьего лица, без вопроса зрителю, без спойлера концовки, без «узнайте» и «сериал рассказывает». ")
    text = "" if data.get("llm_error") else str(data.get("description") or "").strip()
    return re.sub(r"\s*#\S+", "", text)[:300], data["cover_sec"]


def publish(title: str, eps: list[tuple[int, dict]], channel: str, chats: list[str], state: dict):
    first, have, text = eps[0][0] == 1, {}, ""
    with tempfile.TemporaryDirectory() as work:
        got = []
        for n, f in eps:
            v = gdrive_sync.download_drive_video(f["id"], os.path.join(work, f"{n}.mp4"))
            if banner.check(v)["banner"]:
                raise RuntimeError(f"в серии {n} вшит баннер WinDrop, в канал такие не выкладываем. Положи версию без него")
            got.append((n, f, v))
        for n, f, v in got:
            sec = describe.duration(v) * 0.35
            if n == 1:
                text, sec = teaser(v, title)
            t = ep_title(f["name"])
            w = t.split()
            k = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))), default=0) if len(t) > 14 else 0
            cover = describe.make_cover(describe.frame_at(v, sec), "|".join(x for x in (f"Серия {n}", " ".join(w[:k]), " ".join(w[k:])) if x), os.path.join(work, f"{n}.jpg"))
            have[str(n)] = serial_post.stage(chats[0], v, cover)
        s = {"title": title, "emoji": "🎬", "tiktok": "shm_project", "name": "SHM_PROJECT"}
        now_iso = dt.datetime.now(dt.timezone.utc).isoformat()
        for i, (a, b) in enumerate(split([n for n, _ in eps])):
            cur = dict(state.get(key(title)) or {})
            old, old_at = cur.get("done", 0), dict(cur.get("posted_at") or {})
            state[key(title)] = {**cur, "done": b, "told": "", "posted_at": {**old_at, **{str(n): now_iso for n in range(a, b + 1)}}}
            save(state, f"{title}, серии {a}–{b}")
            try:
                m = serial_post.send(channel, s, {"from": a, "to": b, "text": text if first and i == 0 else ""}, have)
            except RuntimeError as e:
                if "связь оборвалась" in str(e):
                    raise RuntimeError(f"связь с Telegram оборвалась на сериях {a}–{b}. Посмотри в канале: если поста нет, напиши Claude") from None
                state[key(title)]["done"] = old      # Telegram ответил отказом: пост точно не вышел
                state[key(title)]["posted_at"] = old_at
                save(state, f"{title}: серии {a}–{b} не вышли")
                raise
            print("пост", a, b, "сообщений:", len(m), flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    p = json.loads(ap.parse_args().payload)
    chats, channel = [x for x in str(p.get("chats") or "").split(",") if x], str(p.get("channel") or "")
    say = lambda t: [tg.call("sendMessage", chat_id=c, text=t) for c in chats]      # noqa: E731
    state = json.load(open(STATE, encoding="utf-8")) if os.path.exists(STATE) else {}
    all_ = serials(gdrive.list_videos())
    print("сериалов в папке:", len(all_))
    if not all_:      # папку создаёт первая загрузка; повторная с тем же именем ничего не делает
        print("подсказка:", gdrive.upload(os.path.join(describe.ROOT, "serials", "kak.jpg"), FOLDER, "Как пользоваться.jpg").get("folder"))
    for title, files in all_.items():
        eps, why = plan(files, (state.get(key(title)) or {}).get("done", 0), dt.datetime.now(dt.timezone.utc))
        if eps and p.get("dry"):
            print(title, "готово к публикации:", [n for n, _ in eps])
            continue
        if eps:
            try:
                publish(title, eps, channel, chats, state)
                say(f"✅ «{title}»: {'все серии' if eps[0][0] == 1 else 'новые серии'} с {eps[0][0]} по {eps[-1][0]} в канале.")
                continue
            except Exception as e:  # noqa: BLE001 — один сериал не мешает другим
                why = str(e)[:250]
        if why and (state.get(key(title)) or {}).get("told") != why:
            state[key(title)] = {**(state.get(key(title)) or {}), "told": why}
            save(state, f"{title}: вопрос")
            say(f"⚠️ Сериал «{title}» в канал пока не вышел: {why}.")
        print(title, "—", why or "рано или нечего")
    if not p.get("dry"):
        try:
            drive_cleanup.run()
        except Exception as ce:  # noqa: BLE001
            print("drive_cleanup warning:", ce)


if __name__ == "__main__":
    main()
