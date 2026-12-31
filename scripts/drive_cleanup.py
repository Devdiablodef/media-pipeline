#!/usr/bin/env python3
"""Автоочистка Google Диска и черновиков voice-staging через 2–3 дня после выхода серии на канал.

Что убирает (в корзину Google Диска — 30 дней можно вернуть, рабочие папки сразу чистые):
  1. Каналы TikTok (voice-staging msg_*.json с posted=True и index.json со status=posted):
     спустя DRIVE_KEEP_DAYS суток (по умолчанию 3 дня) после posted_at / postedAt убирает с Диска
     готовые рендеры («ГГГГ-ММ-ДД <id> …») и исходник серии (gd_*, drive_ids или совпадение по названию),
     а из релиза voice-staging удаляет тяжёлые .mp4 / .nosub.mp4 / .cover.jpg, оставляя msg_*.json.
     Серии, у которых есть хотя бы одна неопубликованная карточка или открытый вопрос bnq_*, не трогает.
  2. Telegram-канал SHM (папка Диска «Сериалы в канал/<Название>/» + stats/serials.json):
     серии с номером <= done спустя DRIVE_KEEP_DAYS суток после posted_at уходят в корзину Диска;
     новые невышедшие серии (номер > done) остаются на месте.

Для удаления на Диске нужен секрет GDRIVE_WEBAPP_URL (веб-приложение scripts/gdrive_appscript.gs).
В drive_cleaned.json хранятся только id серий и SHA-256 хеши h_... (без сырых file_id Google Диска).
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import farm_delete  # noqa: E402
import gdrive  # noqa: E402
import voice_stage  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX_FILE = os.path.join(ROOT, "index.json")
SERIALS_STATE = os.path.join(ROOT, "stats", "serials.json")
SERIAL_FOLDER = "Сериалы в канал"
CLEANED_ASSET = "drive_cleaned.json"
DEFAULT_KEEP_DAYS = 3.0
VIDEO_EXT_RE = re.compile(r"\.(mp4|mov|m4v|webm|mkv)$", re.I)
NUM_PATTERNS = [
    re.compile(p, re.I)
    for p in (
        r"сери[яи]\s*№?\s*(\d{1,3})",
        r"(\d{1,3})\s*[-–—]?\s*(?:я\s+)?сери",
        r"\s[—–-]\s+(\d{1,3})\s+[—–-]\s",
        r"^\s*(\d{1,3})(?!\d)",
        r"(?<!\d)(\d{1,3})\s*\.\w+$",
    )
]


def log(*a):
    print("[drive-cleanup]", *a, flush=True)


def hash_id(fid: str) -> str:
    return fid if fid.startswith("h_") else "h_" + hashlib.sha256(fid.encode("utf-8")).hexdigest()[:24]


def parse_ts(s: str | None) -> datetime | None:
    if not s:
        return None
    try:
        dt = datetime.fromisoformat(str(s).strip().replace("Z", "+00:00"))
        return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def ep_number(name: str) -> int | None:
    return next((int(m[1]) for r in NUM_PATTERNS if (m := r.search(name or ""))), None)


def serial_key(title: str) -> str:
    return gdrive.words(title).strip()


def keep_days_from_env(override: float | None = None) -> float:
    if override is not None:
        return max(0.5, float(override))
    raw = (os.environ.get("DRIVE_KEEP_DAYS") or "").strip()
    if raw:
        try:
            return max(0.5, float(raw))
        except ValueError:
            pass
    return DEFAULT_KEEP_DAYS


def _save_serials_state(state: dict):
    os.makedirs(os.path.dirname(SERIALS_STATE), exist_ok=True)
    with open(SERIALS_STATE, "w", encoding="utf-8") as fh:
        json.dump(state, fh, ensure_ascii=False, indent=1)
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    run_git = lambda *a: subprocess.run(["git", *a], cwd=ROOT, check=False, capture_output=True).returncode  # noqa: E731
    run_git("config", "user.name", "farm-bot")
    run_git("config", "user.email", "farm-bot@users.noreply.github.com")
    run_git("add", SERIALS_STATE)
    if run_git("diff", "--cached", "--quiet") == 0:
        return
    run_git("commit", "-m", "serials: mark posted_at for drive cleanup [skip ci]")
    for _ in range(3):
        if run_git("pull", "--rebase") == 0 and run_git("push") == 0:
            return


def run(keep_days: float | None = None, dry: bool = False, now: datetime | None = None) -> dict:
    days = keep_days_from_env(keep_days)
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=days)

    if not gdrive.enabled():
        log("пропуск: GDRIVE_WEBAPP_URL не задан (нужен URL Apps Script https://script.google.com/.../exec)")
        return {"ok": False, "skipped": "no_webapp", "trashed": 0, "staged_deleted": 0}

    all_videos = gdrive.list_videos()
    hash_to_fid = {hash_id(f["id"]): f["id"] for f in all_videos if f.get("id")}

    cleaned_raw = voice_stage.load_json(CLEANED_ASSET) or {}
    cleaned_items: dict[str, str] = dict(cleaned_raw.get("items") or {})
    cleaned_serials: dict[str, str] = dict(cleaned_raw.get("serial_files") or {})
    cleaned_changed = False

    # 1. Читаем карточки и открытые вопросы в voice-staging
    all_assets = voice_stage.assets()
    card_names = [n for n in all_assets if re.fullmatch(r"msg_\d+\.json", n)]
    ask_names = [n for n in all_assets if re.fullmatch(r"bnq_\d+\.json", n)]
    loaded: dict[str, dict] = {}
    if card_names or ask_names:
        names = [*card_names, *ask_names]
        with ThreadPoolExecutor(8) as ex:
            loaded = dict(zip(names, ex.map(voice_stage.read_json, [all_assets[n] for n in names])))

    open_reply_ids = {int(loaded[n].get("reply_to_id") or 0) for n in ask_names} - {0}
    cards_by_id: dict[str, list[dict]] = {}
    unposted_ids: set[str] = set()

    for n in card_names:
        m = loaded[n]
        iid = str(m.get("id") or "").strip()
        if not iid:
            continue
        cards_by_id.setdefault(iid, []).append(m)
        mids = {int(n[4:-5]), *(int(x) for x in (m.get("msg_ids") or []) if x)}
        if not m.get("posted") or (mids & open_reply_ids):
            unposted_ids.add(iid)

    candidates: dict[str, dict] = {}
    for iid, rows in cards_by_id.items():
        if iid in unposted_ids or iid in cleaned_items:
            continue
        pts = [parse_ts(r.get("posted_at") or r.get("saved_at")) for r in rows if r.get("posted")]
        pts = [t for t in pts if t is not None]
        if not pts or max(pts) > cutoff:
            continue
        title = next((str(r.get("title") or "") for r in rows if r.get("title")), "")
        d_ids = sorted({str(x) for r in rows for x in (r.get("drive_ids") or []) if x})
        media_assets = sorted(
            {str(r.get(k)) for r in rows for k in ("video_asset", "cover_asset", "nosub_asset") if r.get(k) in all_assets}
        )
        candidates[iid] = {"title": title, "drive_ids": d_ids, "media_assets": media_assets}

    if os.path.exists(INDEX_FILE):
        try:
            for row in json.load(open(INDEX_FILE, encoding="utf-8")):
                iid = str(row.get("id") or "").strip()
                if not iid or iid in unposted_ids or iid in cleaned_items or iid in candidates:
                    continue
                if row.get("status") != "posted":
                    continue
                pt = parse_ts(row.get("postedAt"))
                if pt and pt <= cutoff:
                    candidates[iid] = {"title": str(row.get("title") or ""), "drive_ids": [], "media_assets": []}
        except Exception as e:  # noqa: BLE001
            log(f"index.json warning: {e}")

    trashed_count = 0
    staged_deleted = 0

    for iid, info in sorted(candidates.items()):
        src_key = farm_delete.source_file_id(iid)
        src_fid = hash_to_fid.get(src_key, src_key if (src_key and not src_key.startswith("h_")) else "")
        try:
            hit = list(gdrive.trash(iid, src_fid, dry=dry))
            extra_ids = [hash_to_fid.get(x, x if not x.startswith("h_") else "") for x in info["drive_ids"]]
            extra_ids = [x for x in extra_ids if x]
            if not extra_ids and (re.search(r"_ep\d", iid) or not any(farm_delete.is_video(f) for f in hit)):
                extra_ids = [f["id"] for f in gdrive.by_title(iid, info["title"], all_videos)]
            have = {f.get("id") for f in hit}
            for fid in extra_ids:
                if fid not in have:
                    for tf in gdrive.trash(iid, fid, dry=dry):
                        if tf.get("id") not in have:
                            have.add(tf.get("id"))
                            hit.append(tf)
        except gdrive.OldScript:
            log("скрипт Google Диска старый (нет action=trash) — обнови scripts/gdrive_appscript.gs")
            return {"ok": False, "skipped": "old_script", "trashed": trashed_count, "staged_deleted": staged_deleted}
        except Exception as e:  # noqa: BLE001
            log(f"{iid}: ошибка удаления с Диска: {e}")
            continue

        ok_files = [f for f in hit if dry or f.get("trashed")]
        bad_files = [f for f in hit if f not in ok_files]
        trashed_count += len(ok_files)
        if ok_files:
            log(f"{'DRY ' if dry else ''}Диск → корзина ({iid}): {[f.get('name') for f in ok_files]}")

        if not dry:
            for aname in info["media_assets"]:
                try:
                    voice_stage.delete_asset(all_assets[aname])
                    staged_deleted += 1
                except Exception as ae:  # noqa: BLE001
                    log(f"{iid}: не удалил {aname} из voice-staging: {ae}")
            if not bad_files:
                cleaned_items[iid] = now.isoformat()
                cleaned_changed = True

    # 2. Очистка опубликованных серий в папке «Сериалы в канал/<Название>/»
    if os.path.exists(SERIALS_STATE):
        try:
            state = json.load(open(SERIALS_STATE, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            state = {}
        state_dirty = False
        by_serial: dict[str, list[dict]] = {}
        for f in all_videos:
            parts = (f.get("folder") or "").split("/")
            if len(parts) == 2 and parts[0] == SERIAL_FOLDER and VIDEO_EXT_RE.search(f.get("name") or ""):
                by_serial.setdefault(parts[1], []).append(f)

        for title, files in sorted(by_serial.items()):
            sk = serial_key(title)
            st = dict(state.get(sk) or {})
            done = int(st.get("done") or 0)
            if done <= 0:
                continue
            pat_map = dict(st.get("posted_at") or {})
            map_changed = False
            for f in files:
                n = ep_number(f.get("name") or "")
                if n is None or n > done:
                    continue
                fh = hash_id(f["id"])
                if fh in cleaned_serials:
                    continue
                ts = parse_ts(pat_map.get(str(n)))
                if ts is None:
                    pat_map[str(n)] = now.isoformat()
                    map_changed = True
                    continue
                if ts > cutoff:
                    continue
                try:
                    res = gdrive.trash("serial_auto", f["id"], dry=dry)
                    ok_s = [x for x in res if dry or x.get("trashed")]
                    trashed_count += len(ok_s)
                    if ok_s:
                        log(f"{'DRY ' if dry else ''}Сериалы в канал → корзина ({title}, серия {n}): {f.get('name')}")
                    if not dry and all(x.get("trashed") for x in res):
                        cleaned_serials[fh] = now.isoformat()
                        cleaned_changed = True
                except Exception as se:  # noqa: BLE001
                    log(f"{title} #{n}: ошибка удаления с Диска: {se}")
            if map_changed and not dry:
                st["posted_at"] = pat_map
                state[sk] = st
                state_dirty = True

        if state_dirty and not dry:
            _save_serials_state(state)

    if cleaned_changed and not dry:
        try:
            voice_stage.save_json(CLEANED_ASSET, {"items": cleaned_items, "serial_files": cleaned_serials})
        except Exception as ce:  # noqa: BLE001
            log(f"drive_cleaned.json warning: {ce}")

    log(f"итог ({'проверка' if dry else f'старше {days:g} дн.'}): файлов на Диске в корзину={trashed_count}, черновиков очищено={staged_deleted}")
    return {"ok": True, "dry": dry, "days": days, "trashed": trashed_count, "staged_deleted": staged_deleted}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=None, help="через сколько дней после публикации убирать с Диска (по умолчанию 3)")
    ap.add_argument("--dry", action="store_true", help="только показать, что будет удалено")
    a = ap.parse_args()
    res = run(keep_days=a.days, dry=a.dry)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
