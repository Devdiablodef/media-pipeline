"""Наборы WinDrop в Телеграм: эмодзи (assets/emoji) и большие стикеры (assets/stickers).
python3 scripts/emoji_upload.py check emoji|stickers   — отдать все файлы Телеграму на проверку, набор не создаётся
python3 scripts/emoji_upload.py create emoji|stickers  — создать набор владельцу; у эмодзи ещё записать id в config/windrop-emoji.json
Телеграм берёт около 10 файлов за 5 минут, поэтому загруженное запоминается в ids.json рядом с файлами (ключ — отпечаток файла).
"""
import hashlib, json, os, re, sys, time
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]; CONF = ROOT / "config/windrop-emoji.json"
SETS = {"emoji": (ROOT / "assets/emoji", "custom_emoji", "WinDrop", "emoji"), "stickers": (ROOT / "assets/stickers", "regular", "WinDropStickers", "stickers")}  # папка, вид, начало имени, вид в ссылке
IDS = None  # свой файл памяти для тестов
OWNER = re.search(r'OWNER_ID\s*=\s*"?(\d+)', (ROOT / "bot/wrangler.toml").read_text("utf-8")).group(1)


def call(method, files=None, **data):
    url = f"https://api.telegram.org/bot{os.environ['TG_BOT_TOKEN'].strip()}/{method}"
    for _ in range(6):
        try:
            r = requests.post(url, data=data, files=files, timeout=90).json()
        except requests.RequestException as e:  # в тексте ошибки адрес с токеном — наружу только имя
            print("сеть:", type(e).__name__, flush=True); time.sleep(5); continue
        if r.get("error_code") == 429:
            wait = r["parameters"]["retry_after"] + 1; print("Телеграм просит подождать", wait, "с", flush=True)
            if wait > 900: return r
            time.sleep(wait); continue
        return r
    return {"ok": False, "description": "не ответил"}


def upload(d, ids_file, it):
    """id файла у Телеграма: из памяти или новой загрузкой."""
    b = (d / it["file"]).read_bytes(); key = hashlib.sha256(b).hexdigest()[:16]; ids = json.loads(ids_file.read_text("utf-8")) if ids_file.exists() else {}
    if key in ids: return ids[key]
    r = call("uploadStickerFile", files={"sticker": (it["file"], b, "application/x-tgsticker")}, user_id=OWNER, sticker_format="animated")
    print(it["file"], "принят" if r.get("ok") else r.get("description"), flush=True)
    if not r.get("ok"): return None
    ids[key] = r["result"]["file_id"]; ids_file.write_text(json.dumps(ids, indent=0) + "\n", "utf-8"); return ids[key]


def sticker(it, file_id):
    return {"sticker": file_id, "format": "animated", "emoji_list": [it["emoji"]], "keywords": it["keywords"]}


def main(mode, what="emoji", title="WinDrop"):
    d, kind, slug, link = SETS[what]; items = json.loads((d / "set.json").read_text("utf-8")); got = [(it, upload(d, IDS or d / "ids.json", it)) for it in items]; ready = [sticker(it, f) for it, f in got if f]; bad = len(items) - len(ready)
    print(f"Телеграм принял {len(ready)} из {len(items)}")
    if bad: sys.exit(1)
    if mode == "check": return
    name = f"{slug}_by_{call('getMe')['result']['username']}"
    old = call("getStickerSet", name=name); n = len(old["result"]["stickers"]) if old.get("ok") else 0  # прерванный запуск продолжаем с того же места
    if not n:
        r = call("createNewStickerSet", user_id=OWNER, name=name, title=title, sticker_type=kind, stickers=json.dumps(ready[:50]))
        if not r.get("ok"): sys.exit(f"createNewStickerSet: {r.get('description')}")
        n = len(ready[:50])
    for it, st in zip(items[n:], ready[n:]):
        r = call("addStickerToSet", user_id=OWNER, name=name, sticker=json.dumps(st))
        if not r.get("ok"): sys.exit(f"addStickerToSet {it['file']}: {r.get('description')}")
    for _ in range(10):  # набор обновляется не сразу
        got = call("getStickerSet", name=name)["result"]["stickers"]
        if len(got) == len(items): break
        time.sleep(3)
    if len(got) != len(items): sys.exit(f"в наборе {len(got)} из {len(items)}")
    if what == "emoji": CONF.write_text(json.dumps({it["name"]: s["custom_emoji_id"] for it, s in zip(items, got)}, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"готово: https://t.me/add{link}/{name}")


if __name__ == "__main__":
    main(*sys.argv[1:])
