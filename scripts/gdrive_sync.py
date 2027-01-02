#!/usr/bin/env python3
"""Автосинхронизация серий с папки Google Диска → распознавание сериала/серии → тема «📝 Описание» в Telegram.

Поддерживает вложенные подпапки (например, «Вася/», «Туман/») и обычные файлы в корне папки.
Для работы на папке Google Диска должен быть включён доступ «Все, у кого есть ссылка» (Читатель).
Уже обработанные файлы запоминаются по их file_id в `gdrive_seen.json` в корне репозитория.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
import sys
import tempfile
import unicodedata

import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import botline  # noqa: E402
import describe  # noqa: E402
import drive_cleanup  # noqa: E402
import gdrive  # noqa: E402
import tg  # noqa: E402
import voice_stage  # noqa: E402

DEFAULT_FOLDER = ""
DEFAULT_FOLDER_ID = ""


def seen_key(fid: str) -> str:
    return fid if fid.startswith("h_") else "h_" + hashlib.sha256(fid.encode("utf-8")).hexdigest()[:24]
SEEN_FILE = os.path.join(describe.ROOT, "gdrive_seen.json")
VIDEO_EXT_RE = re.compile(r"\.(mp4|mov|m4v|webm|mkv)$", re.I)


# «Моя тень — злодей — 01 — По ту сторону стекла.mp4»: сериал, номер и название серии уже в имени файла
NAMED_RE = re.compile(r"^(.+?)\s+[—–-]\s+(\d{1,3})\s+[—–-]\s+(.+?)\.\w+$")


def named(fname: str) -> dict | None:
    m = NAMED_RE.match((fname or "").strip())
    if not m:
        return None
    n, w = int(m[2]), m[3].split()
    k = min(range(1, len(w)), key=lambda i: abs(len(" ".join(w[:i])) - len(" ".join(w[i:]))), default=0) if len(m[3]) > 14 else 0      # длинное название — две строки
    return {"cover": "|".join(x for x in (f"Серия {n}", " ".join(w[:k]), " ".join(w[k:])) if x), "title": f"{m[1]} — серия {n}, «{m[3]}»", "series": f"{m[1]} · Серия {n}"}


# «2027-01-02 svid_14 Свидетель — серия 14, «Четыре пуговицы».mp4»: новая серия, хотя имя похоже на наш готовый файл.
# Серии 1–13 уже вышли. Копии «с баннером», «(озвучено)» и т.п. сюда не подходят — это готовое.
EPISODE_RE = re.compile(r"^\d{4}-\d{2}-\d{2} svid_(\d+) (Свидетель) — серия (\d+), «([^»]+)»\.\w+$")
EPISODE_FROM = 14


def episode(fname: str) -> str:
    """Имя новой серии «Свидетеля» в виде «Свидетель — 14 — Четыре пуговицы.mp4» (его понимает named) или пустая строка."""
    m = EPISODE_RE.match(unicodedata.normalize("NFC", (fname or "").strip()))
    return f"{m[2]} — {int(m[3])} — {m[4]}.mp4" if m and int(m[1]) == int(m[3]) >= EPISODE_FROM else ""


def queued(acc: str, folder: str, fname: str) -> dict | None:
    """Серия из папки канала: название берём из имени файла и ставим в очередь автопубликации. None — обычный ролик.
    В основной аккаунт идёт всё подряд («Что если», «Туман»…), поэтому сам в очередь встаёт только «Свидетель» с 14-й серии."""
    if acc != "main":
        return {"named": named(fname)} if describe.accounts()[acc].get("folder") else None
    ep = episode(fname)
    own = named(ep or fname) if ep or os.path.basename((folder or "").rstrip("/")) == "Свидетель" else None
    n = re.search(r"^Свидетель — серия (\d+)", own["title"]) if own else None
    return {"named": own} if n and int(n[1]) >= EPISODE_FROM else None


def log(*a):
    print(*a, flush=True)


class FolderLockedError(RuntimeError):
    pass


def extract_folder_id(folder_ref: str) -> str:
    s = (folder_ref or "").strip()
    m = re.search(r"/folders/([a-zA-Z0-9_-]{15,})", s)
    if m:
        return m.group(1)
    m2 = re.search(r"[?&]id=([a-zA-Z0-9_-]{15,})", s)
    if m2:
        return m2.group(1)
    if re.fullmatch(r"[a-zA-Z0-9_-]{15,}", s):
        return s
    raise RuntimeError(f"Не удалось извлечь ID папки Google Диска из: {s}")


def check_folder_public(folder_id: str):
    url = f"https://drive.google.com/drive/folders/{folder_id}"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=False, timeout=25)
    loc = r.headers.get("location") or ""
    if r.status_code in (301, 302, 303, 307, 308) and ("ServiceLogin" in loc or "accounts.google.com" in loc):
        raise FolderLockedError(
            "Папка на Google Диске закрыта («Ограниченный доступ»). "
            "Открой папку на Диске → Поделиться → смени «Ограниченный доступ» на «Все, у кого есть ссылка» (Читатель) → Готово."
        )
    if r.status_code == 404:
        raise RuntimeError("Папка Google Диска не найдена (HTTP 404). Проверь ссылку.")


def _list_via_html(folder_id: str, prefix: str = "", depth: int = 0) -> list[dict]:
    """Запасной обход публичной страницы embeddedfolderview (включая подпапки до глубины 2)."""
    from bs4 import BeautifulSoup

    url = f"https://drive.google.com/embeddedfolderview?id={folder_id}#list"
    r = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
    if r.status_code != 200 or "ServiceLogin" in r.text:
        return []
    soup = BeautifulSoup(r.text, "html.parser")
    items: list[dict] = []
    seen_ids: set[str] = set()
    for a in soup.find_all("a", href=True):
        href = a["href"]
        name = (a.get_text() or "").strip()
        if not name:
            continue
        mf = re.search(r"/file/d/([a-zA-Z0-9_-]{15,})", href)
        if mf:
            fid = mf.group(1)
            if fid not in seen_ids and VIDEO_EXT_RE.search(name):
                seen_ids.add(fid)
                items.append({"id": fid, "name": name, "folder": prefix})
            continue
        md = re.search(r"/folders/([a-zA-Z0-9_-]{15,})", href)
        if md and depth < 2:
            sub_id = md.group(1)
            if sub_id != folder_id and sub_id not in seen_ids:
                seen_ids.add(sub_id)
                sub_prefix = f"{prefix}/{name}".strip("/")
                items.extend(_list_via_html(sub_id, sub_prefix, depth + 1))
    return items


def _list_via_webapp() -> list[dict] | None:
    """Список через наш Apps Script (scripts/gdrive_appscript.gs, ?action=list): с размером и датой изменения файла."""
    url = (os.environ.get("GDRIVE_WEBAPP_URL") or "").strip()
    if not url.startswith("https://"):
        return None
    try:
        r = requests.get(url, params={"action": "list"}, timeout=90)
        j = r.json()
    except Exception as e:  # noqa: BLE001
        log(f"webapp list warning: {e}")
        return None
    if not j.get("ok") or "files" not in j:
        log("webapp list warning: в ответе нет списка файлов (старая версия скрипта?)")
        return None
    return [{"id": f["id"], "name": f["name"], "folder": f.get("folder") or "", "size": f.get("size"),
             "modified": f.get("modified")} for f in j["files"] if VIDEO_EXT_RE.search(f.get("name") or "")]


def list_drive_videos(folder_id: str) -> list[dict]:
    def _nat_key(it: dict):
        key_str = f"{it['folder']}/{it['name']}".lower()
        return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", key_str)]

    via_app = _list_via_webapp() if (not folder_id or folder_id == DEFAULT_FOLDER_ID) else None
    if via_app is not None:
        return sorted(via_app, key=_nat_key)
    if not folder_id:
        raise RuntimeError("Задай секрет GDRIVE_WEBAPP_URL или GDRIVE_FOLDER в GitHub Secrets.")
    check_folder_public(folder_id)
    found: dict[str, dict] = {}

    # 1. Основной обход через gdown (умеет рекурсивно читать публичные папки и подпапки без скачивания)
    try:
        import gdown

        url = f"https://drive.google.com/drive/folders/{folder_id}"
        try:
            files = gdown.download_folder(url=url, skip_download=True, quiet=True) or []
        except TypeError:
            files = gdown.download_folder(url=url, skip_download=True, quiet=True, remaining_ok=True) or []
        for f in files:
            fid = getattr(f, "id", None)
            rel_path = getattr(f, "path", None) or getattr(f, "local_path", None) or ""
            rel_path = str(rel_path).replace("\\", "/").lstrip("/")
            name = os.path.basename(rel_path)
            folder = os.path.dirname(rel_path)
            if fid and name and VIDEO_EXT_RE.search(name):
                found[fid] = {"id": fid, "name": name, "folder": folder}
    except Exception as e:  # noqa: BLE001
        log(f"gdown list warning: {e}")

    # 2. Добираем через embeddedfolderview на случай изменений верстки Google Диска
    try:
        for it in _list_via_html(folder_id):
            found.setdefault(it["id"], it)
    except Exception as e:  # noqa: BLE001
        log(f"html list warning: {e}")

    return sorted(found.values(), key=_nat_key)


def download_drive_video(file_id: str, dest: str) -> str:
    try:
        import gdown

        out = gdown.download(id=file_id, output=dest, quiet=True, fuzzy=True)
        if out and os.path.exists(out) and describe._has_video(out):  # noqa: SLF001
            return out
    except Exception as e:  # noqa: BLE001
        log(f"gdown download warning ({seen_key(file_id)}): {e}")
    return describe.download_url(f"https://drive.google.com/file/d/{file_id}/view", dest)


def load_seen() -> dict:
    if os.path.exists(SEEN_FILE):
        try:
            return json.load(open(SEEN_FILE, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            return {}
    return {}


def save_seen(seen: dict):
    with open(SEEN_FILE, "w", encoding="utf-8") as fh:
        json.dump(seen, fh, ensure_ascii=False, indent=2)


def _ts(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00"))


def replaced(v: dict, entry: dict) -> bool:
    """Файл с тем же id заменили на Диске (новая версия): дата изменения новее и размер другой.
    Для старых записей без даты — изменён позже, чем был разобран."""
    if not v.get("modified"):
        return False
    mod = _ts(v["modified"])
    if entry.get("modified"):
        if mod <= _ts(entry["modified"]) + timedelta(seconds=5):
            return False
        return entry.get("size") is None or v.get("size") != entry.get("size")
    pa = entry.get("processed_at")
    return bool(pa) and mod > _ts(pa) + timedelta(minutes=2)


def warn_daily(chat: str, thread, text: str):
    """Сбой плановой проверки: пишем в группу раз в день (запуск в 12 часов МСК), а не каждый час."""
    if chat and datetime.now(timezone.utc).hour == 9:
        try:
            tg.send_text(chat, thread, text)
        except Exception as e:  # noqa: BLE001
            log(f"не смог сообщить о сбое Диска: {e}")


def sync_folder(folder_ref: str, max_items: int = 3, payload_json: str = ""):
    p = json.loads(payload_json) if payload_json else {}
    chat = (str(p.get("chat_id") or os.environ.get("TG_CHAT_ID") or "")).strip()
    out_thread = (os.environ.get("TG_TOPIC_DESC") or "").strip() or p.get("thread_id")
    ack = p.get("ack_id")
    manual = bool(p) and not p.get("auto")  # auto — плановая проверка по таймеру воркера, без лишних сообщений

    raw_ref = (folder_ref or os.environ.get("GDRIVE_FOLDER") or DEFAULT_FOLDER).strip()
    try:
        env_fid = extract_folder_id(os.environ["GDRIVE_FOLDER"]) if (os.environ.get("GDRIVE_FOLDER") or "").strip() else ""
        if env_fid:
            globals()["DEFAULT_FOLDER_ID"] = env_fid
        folder_id = extract_folder_id(raw_ref) if raw_ref else ""
        videos = list_drive_videos(folder_id)
    except FolderLockedError as le:
        log(str(le))
        if chat and ack:
            tg.edit_text(chat, ack, f"🔒 {tg.esc(str(le))}")
        elif chat and manual:
            tg.send_text(chat, out_thread, f"🔒 {tg.esc(str(le))}")
        else:
            warn_daily(chat, out_thread, f"🔒 Серии с Диска не приходят. {tg.esc(str(le))}")
        return
    except Exception as e:
        if chat and ack:
            tg.edit_text(chat, ack, f"❌ Ошибка проверки Google Диска: {tg.esc(str(e)[:260])}")
        elif not manual:
            warn_daily(chat, out_thread, f"❌ Серии с Диска не приходят: {tg.esc(str(e)[:260])}")
        raise

    seen = load_seen()
    # Наши готовые файлы («ГГГГ-ММ-ДД …», их кладут ферма и озвучка) не разбираем повторно — иначе петля.
    # Новая серия «Свидетеля» — исключение; но если такая серия уже разобрана (файл лежит второй раз с другой датой), не берём.
    known = {episode(e.get("name")): k for k, e in seen.items() if episode(e.get("name"))}
    fresh = lambda v: bool(episode(v["name"])) and known.get(episode(v["name"]), seen_key(v["id"])) == seen_key(v["id"])  # noqa: E731
    ours = [v for v in videos if gdrive.is_output_folder(v.get("folder")) or (gdrive.is_output(v["name"]) and not fresh(v))]
    videos = [v for v in videos if v not in ours]
    query = str(p.get("recheck") or "").strip().casefold()
    pending, changed_meta = [], False
    for v in videos:
        e = seen.get(seen_key(v["id"])) or seen.get(v["id"])
        if e is None:
            pending.append(v)
        elif replaced(v, e):
            pending.append({**v, "replaced": True})
        elif query and (query in v["name"].casefold() or query in (v.get("folder") or "").casefold()):
            pending.append({**v, "forced": True})
        elif v.get("modified") and (e.get("modified") != v["modified"] or e.get("size") != v.get("size")):
            e["modified"], e["size"] = v["modified"], v.get("size")  # запоминаем дату/размер без повторной отправки
            changed_meta = True
    if changed_meta:
        save_seen(seen)
    n_new = sum(1 for v in pending if not v.get("replaced") and not v.get("forced"))
    n_rep = sum(1 for v in pending if v.get("replaced"))
    log(f"Google Диск: исходников={len(videos)}, новых={n_new}, заменённых={n_rep}, по запросу={len(pending) - n_new - n_rep}, "
        f"готовых (пропущено)={len(ours)}")

    if not pending:
        if chat and ack:
            extra = f" по запросу «{tg.esc(query)}» ничего не нашёл," if query else ""
            tg.edit_text(
                chat, ack,
                f"📂 На Google Диске нет новых и заменённых серий —{extra} всего видео в папке: {len(videos)}, ранее разобрано: {len(seen)}.",
            )
        try:
            drive_cleanup.run()
        except Exception as ce:  # noqa: BLE001
            log(f"drive_cleanup warning: {ce}")
        return

    batch = pending[: max(1, max_items)]
    if chat and ack:
        tg.edit_text(
            chat, ack,
            f"⏳ На Google Диске: новых <b>{n_new}</b>, заменённых <b>{n_rep}</b>"
            + (f", по запросу <b>{len(pending) - n_new - n_rep}</b>" if query else "")
            + f". Разбираю сейчас: <b>{len(batch)}</b>…",
        )

    done_links: list[str] = []
    for item in batch:
        fid, fname, ffolder = item["id"], item["name"], item["folder"]
        rel_label = f"{ffolder}/{fname}".strip("/")
        file_url = f"https://drive.google.com/file/d/{fid}/view"
        work = tempfile.mkdtemp(prefix="gdrive-")
        try:
            log(f"Скачиваю {rel_label} ({seen_key(fid)})…")
            local_video = download_drive_video(fid, os.path.join(work, "in.mp4"))
            hint = f"Файл с Google Диска: {rel_label}"
            if ffolder:
                hint = f"Папка сериала: {ffolder} | Имя файла: {fname}"
            # Папка 8BitStories (или «8 бит» в имени) — аккаунт 8BitAnim, «Дожить до утра» — аккаунт про выживание, остальное — основной
            acc = describe.account_key("", f"{ffolder} {fname}")
            data, frame = describe.analyze(local_video, describe.HINTS.get(acc, "") + hint, acc)
            line = queued(acc, ffolder, fname)
            own = (line or {}).get("named")
            if own:                                              # в папке канала имя файла точнее, чем догадка нейронки
                data["series"] = own["series"]
            cover = describe.make_cover(frame, own["cover"] if own else str(data.get("title") or ""), os.path.join(work, "cover.jpg"))

            title_clean = own["title"] if own else str(data.get("title") or fname).replace("|", " ").strip()
            head = [f"🎬 <b>{tg.esc(title_clean)}</b>"]
            if item.get("replaced"):
                head.insert(0, "🔁 <b>Новая версия</b> — файл заменён на Диске")
            elif item.get("forced"):
                head.insert(0, "🔁 <b>Перепроверено</b> по команде /recheck")
            if data.get("series"):
                head.append(f"📺 <b>Рубрика / Серия:</b> {tg.esc(data['series'])}")
            if acc != "main":
                head.append(f"👤 Аккаунт: {tg.esc(describe.accounts()[acc]['name'])}")
            head.append(f'📁 <b>Google Диск:</b> <a href="{tg.esc(file_url)}">{tg.esc(rel_label)}</a>')
            if data.get("who"):
                head.append(f"👥 {tg.esc(data['who'])}")
            if data.get("about"):
                head.append(f"📖 {tg.esc(data['about'])}")
            head.append(
                "🎙 <b>В TikTok:</b> поставь 👍 — появятся кнопки публикации (если озвучка уже есть), или ответь голосовым для говорящей обложки"
            )

            sent = describe.send_album(chat, out_thread, local_video, cover, head, data["tiktok_text"])
            try:
                voice_stage.save_staged(
                    sent.get("_all_ids") or [sent["message_id"]],
                    f"gd_{seen_key(fid)[:14]}",
                    local_video,
                    cover,
                    data["tiktok_text"],
                    title_clean,
                    caption_msg_id=sent["message_id"],
                    sent_caption=sent.get("_sent_caption") or "",
                    account=acc,
                )
                if line:                                         # папка канала — его запас: ролик встаёт в очередь автопубликации
                    log("очередь автопубликации:", botline.send("queue", acc=acc, id=f"gd_{seen_key(fid)[:14]}", mid=sent["message_id"], title=own["title"] if acc == "main" else re.sub(VIDEO_EXT_RE, "", fname)))
            except Exception as se:  # noqa: BLE001
                log(f"voice_stage warning: {se}")

            sk = seen_key(fid)
            seen.pop(fid, None)
            seen[sk] = {
                "name": fname,
                "folder": ffolder,
                "series": data.get("series") or "",
                "title": title_clean,
                "tg_msg_id": sent.get("message_id"),
                "processed_at": datetime.now(timezone.utc).isoformat(),
                "modified": item.get("modified"),
                "size": item.get("size"),
                "versions": int(((seen.get(sk) or seen.get(fid)) or {}).get("versions") or 1) + (1 if (sk in seen or fid in seen) else 0),
            }
            save_seen(seen)
            done_links.append(f'<a href="{tg.msg_link(chat, out_thread, sent["message_id"])}">{tg.esc(rel_label)}</a>')
        except Exception as e:  # noqa: BLE001
            log(f"Ошибка на файле {rel_label}: {e}")
            if chat:
                tg.send_text(chat, out_thread, f"⚠️ Не удалось разобрать файл с Диска <code>{tg.esc(rel_label)}</code>: {tg.esc(str(e)[:220])}")

    if chat and ack:
        rest = len(pending) - len(batch)
        tail = f"\nОсталось в очереди на Диске: {rest} (отправь /drive ещё раз или дождитесь автопроверки)." if rest > 0 else ""
        tg.edit_text(chat, ack, f"✅ Разобрано с Google Диска ({len(done_links)}): {', '.join(done_links)}{tail}")
    try:
        drive_cleanup.run()
    except Exception as ce:  # noqa: BLE001
        log(f"drive_cleanup warning: {ce}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--folder", default="")
    ap.add_argument("--max", type=int, default=3)
    ap.add_argument("--payload", default="")
    a = ap.parse_args()
    sync_folder(a.folder, a.max, a.payload)


if __name__ == "__main__":
    main()
