"""Сериал целиком постом в Telegram-канал: альбом серий с обложками и подпись (папка serials/<имя>).

Без канала — показывает пост в личке людям из chats и даёт кнопку «Выложить». С каналом — публикует: его выбрал владелец кнопкой (bot/serial.js).
Серии один раз загружаются в личку, оттуда берутся их file_id, сами сообщения сразу удаляются; номера хранятся в voice-staging, поэтому второй раз ничего не качаем."""
from __future__ import annotations
import argparse
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import describe  # noqa: E402
import farm_delete  # noqa: E402
import gdrive_sync  # noqa: E402
import tg  # noqa: E402
import voice_stage  # noqa: E402

ALBUM = 10      # больше Telegram в один альбом не берёт


def load(name: str) -> tuple[dict, str]:
    if not name.replace("_", "").isalnum():
        raise SystemExit("странное имя сериала")
    d = os.path.join(describe.ROOT, "serials", name)
    s = json.load(open(os.path.join(d, "post.json"), encoding="utf-8"))
    nums = [n for p in s["posts"] for n in range(p["from"], p["to"] + 1)]
    if nums != list(range(1, len(s["files"]) + 1)) or any(p["to"] - p["from"] >= ALBUM for p in s["posts"]):
        raise SystemExit("в постах не все серии подряд или в одном больше десяти")
    return s, d


def caption(s: dict, p: dict) -> str:
    nums = f"Серия {p['from']}" if p["from"] == p["to"] else f"Серии {p['from']}–{p['to']}"
    return (f"<b><i>«{tg.esc(s['title'].upper())}»</i></b> {s['emoji']}\n\n📖 <b>{nums}</b>\n\n" + (f"<i>{tg.esc(p['text'])}</i>\n" if p.get("text") else "") + "______________\n\n"
            f"Подписывайтесь, чтобы не пропустить новые серии!\n\n🎵 TikTok - <a href=\"https://www.tiktok.com/@{s['tiktok']}\"><b>{tg.esc(s['name'])}</b></a>")


def stage(chat, video: str, cover: str) -> dict:
    """Видео с обложкой → file_id. Идёт через личку: сообщение приходит без звука и сразу удаляется."""
    if os.path.getsize(video) > describe.TG_LIMIT:
        video = describe.telegram_copy(video)
    with open(video, "rb") as fv, open(cover, "rb") as fc:
        m = tg.call("sendVideo", files={"video": fv, "vcover": fc}, chat_id=chat, video="attach://video", cover="attach://vcover", supports_streaming=True,
                    width=1080, height=1920, duration=int(round(describe.duration(video))), disable_notification=True)
    tg.call("deleteMessage", chat_id=chat, message_id=m["message_id"])
    return {"video": m["video"]["file_id"], "cover": m["video"]["cover"][-1]["file_id"], "duration": m["video"]["duration"]}


def upload(name: str, s: dict, folder: str, chat) -> dict:
    """file_id каждой серии и её обложки."""
    key = f"serial_{name}.json"
    have = voice_stage.load_json(key) or {}
    for n, fid in s["files"].items():
        if (have.get(n) or {}).get("drive") == fid:
            continue
        real_fid = farm_delete.resolve_drive_id(fid)
        if not real_fid:
            raise RuntimeError(f"Серия {n} ({fid}) не найдена на Google Диске — проверь GDRIVE_WEBAPP_URL")
        with tempfile.TemporaryDirectory() as work:
            video = gdrive_sync.download_drive_video(real_fid, os.path.join(work, "in.mp4"))
            have[n] = {"drive": fid, **stage(chat, video, os.path.join(folder, f"{int(n):02d}.jpg"))}
        voice_stage.save_json(key, have)
        print("серия", n, "загружена", flush=True)
    return have


def send(chat, s: dict, p: dict, have: dict):
    media = [{"type": "video", "media": have[str(n)]["video"], "cover": have[str(n)]["cover"], "supports_streaming": True, "width": 1080, "height": 1920, "duration": have[str(n)]["duration"],
              **({"caption": caption(s, p), "parse_mode": "HTML"} if n == p["from"] else {})} for n in range(p["from"], p["to"] + 1)]
    if len(media) == 1:      # альбом бывает от двух
        x = media[0]
        return [tg.call("sendVideo", chat_id=chat, video=x["media"], cover=x["cover"], supports_streaming=True, caption=x["caption"], parse_mode="HTML")]
    return tg.call("sendMediaGroup", chat_id=chat, media=media)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--payload", required=True)
    p = json.loads(ap.parse_args().payload)
    chats, channel = [x for x in str(p.get("chats") or "").split(",") if x], str(p.get("channel") or "")
    s, folder = load(str(p["name"]))
    try:
        have = upload(p["name"], s, folder, chats[0])
        for post in s["posts"]:
            for c in [channel] if channel else chats:
                m = send(c, s, post, have)
                print("пост", post["from"], post["to"], "отправлен, сообщений:", len(m))
    except Exception as e:
        for c in chats:
            tg.call("sendMessage", chat_id=c, text=f"❌ «{s['title']}» {'в канал' if channel else 'на просмотр'} не ушёл: {str(e)[:200]}")
        raise
    for c in chats:
        if channel:
            tg.call("sendMessage", chat_id=c, text=f"✅ «{s['title']}»: все серии с 1 по {len(s['files'])} в канале.")
        else:
            tg.call("sendMessage", chat_id=c, text=f"👆 Так «{s['title']}» будет выглядеть в канале.", reply_markup={"inline_keyboard": [[{"text": "📺 Выложить в канал", "callback_data": f"sr:{p['name']}:{s.get('v', 1)}"}]]})


if __name__ == "__main__":
    main()
