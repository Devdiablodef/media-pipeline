"""«🔁 Заменить аккаунт» из бота: отключить старый аккаунт TikTok в Zernio, дать ссылку для входа, найти новый и записать его в настройки.

swap — удалить старый (если он ещё там) и прислать ссылку; повторять безопасно. find — найти подключённый новый.
Ссылку для входа и ключи в журнал не пишем: он публичный."""
import base64
import json
import os
import re
import time

import requests

import botline
import tg
from tt_accounts import ZERNIO_KEYS, accounts, rest_until, tag_of, zernio_base

CONFIG, SWAPPED = "config/tiktok-accounts.json", "bot/swapped.js"


class Stop(RuntimeError):
    """Понятная человеку причина. safe — из Zernio ничего не удаляли, канал можно вернуть как был."""
    def __init__(self, text, safe=False):
        super().__init__(text)
        self.safe = safe


def keyboard(acc: str, url: str = "") -> dict:
    return {"inline_keyboard": ([[{"text": "🔗 Подключить новый TikTok", "url": url}]] if url else [])
            + [[{"text": "✅ Подключил", "callback_data": f"au:rp3:{acc}"}], [{"text": "🔗 Новая ссылка", "callback_data": f"au:rp4:{acc}"}]]}


def sorry(p: dict, why: str):
    tg.edit_text(p["chat_id"], p["ack_id"], f"❌ {tg.esc(why)}. Попробуй ещё раз.", reply_markup=keyboard(p["account"]))


def api(key: str, method: str, path: str, **kw):
    return requests.request(method, zernio_base() + path, headers={"Authorization": f"Bearer {key}"}, timeout=30, **kw)


def why(r) -> str:
    """Отказ Zernio словами."""
    try:
        j = r.json()
    except ValueError:
        j = {}
    code = str(j.get("code") or "")
    if r.status_code == 402:
        return "Zernio просит оплату для этого ключа"
    if "limit" in code:
        return "Zernio говорит, что лимит аккаунтов занят. Место старого аккаунта может освободиться примерно через час, тогда нажми «Новая ссылка»"
    if r.status_code in (401, 403):
        return "ключ Zernio не подходит или ему не хватает прав"
    return f"Zernio ответил {r.status_code} {code}".strip()


def listed(key: str) -> list[dict]:
    r = api(key, "GET", "/accounts")
    if not r.ok:
        raise Stop(why(r), True)
    raw = r.json()
    rows = raw if isinstance(raw, list) else raw.get("accounts") or raw.get("data") or []
    return [{"id": str(x.get("_id") or x.get("id") or ""), "user": str(x.get("username") or "").lstrip("@"), "profile": x.get("profileId"), "on": x.get("isActive") is not False}
            for x in rows if str(x.get("platform") or "").lower() == "tiktok"]


def pid(v) -> str:
    return str((v.get("_id") or v.get("id")) if isinstance(v, dict) else v or "")


def swap(p: dict, a: dict, key: str):
    rows = listed(key)
    old = next((x for x in rows if x["id"] == p["old"]), None)
    if old and old["user"].lower() != a["username"].lower():
        raise Stop(f"в Zernio под этим номером @{old['user']}, а не @{a['username']}. Ничего не удалял", True)
    profile = pid(old["profile"]) if old else ""
    if not profile:                                             # старый уже удалён (повторное нажатие): берём профиль ключа
        r = api(key, "GET", "/profiles")
        if not r.ok:
            raise Stop(why(r), bool(old))
        raw = r.json()
        ps = raw if isinstance(raw, list) else raw.get("profiles") or raw.get("data") or []
        profile = pid(next((x for x in ps if x.get("isDefault")), ps[0])) if ps else ""
    if not profile:
        raise Stop("не нашёл в Zernio профиль, в который подключать", bool(old))
    if old and old["on"]:
        r = api(key, "DELETE", f"/accounts/{old['id']}")
        if not r.ok and r.status_code != 404:
            raise Stop(why(r) + f". @{a['username']} не удалён", True)
        print("старый аккаунт удалён из Zernio:", r.status_code)
    r = api(key, "GET", "/connect/tiktok", params={"profileId": profile})
    if not r.ok:
        raise Stop(f"@{a['username']} из Zernio удалён, но ссылку для нового получить не вышло: {why(r)}")
    url = str(r.json().get("authUrl") or "")
    if not url.startswith("https://"):
        raise Stop("Zernio не прислал ссылку для входа")
    tg.edit_text(p["chat_id"], p["ack_id"],
                 f"✅ <b>{tg.esc(a['name'])}</b>: @{tg.esc(a['username'])} удалён из Zernio.\n\n<b>Подключи новый аккаунт:</b>\n"
                 "1. В браузере открой tiktok.com. Выйди из старого аккаунта и войди в новый. Иначе подключится старый.\n"
                 "2. В том же браузере открой ссылку с кнопки ниже и разреши доступ.\n3. Вернись сюда и нажми «Подключил».", reply_markup=keyboard(p["account"], url))


def put(path: str, change, note: str):
    """Файл в репозитории: читаем свежий, меняем, пишем. Занят другим запуском — ещё раз."""
    url = f"https://api.github.com/repos/{os.environ['GITHUB_REPOSITORY']}/contents/{path}"
    hdr = {"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    for i in range(4):
        r = requests.get(url, headers=hdr, params={"ref": "main"}, timeout=30)
        r.raise_for_status()
        text = base64.b64decode(r.json()["content"]).decode()
        new = change(text)
        if new == text:
            return
        w = requests.put(url, headers=hdr, timeout=30, json={"message": note, "branch": "main", "sha": r.json()["sha"], "content": base64.b64encode(new.encode()).decode()})
        if w.ok:
            return
        time.sleep(2 * (i + 1))
    raise Stop(f"новый аккаунт нашёл, но GitHub не дал записать настройки ({w.status_code})")


def replaced(cfg: dict, acc: str, new_id: str, user: str) -> dict:
    """Настройки канала под новый аккаунт: id, ник, хештеги. Отлёжку, снятую со старого, новому не передаём."""
    a = cfg[acc]
    was = a["username"]
    if a.get("id") != new_id:
        a["tags"] = ["#" + user if t.lower() == "#" + was.lower() else t for t in a.get("tags") or []]
        a["old"] = list(dict.fromkeys([*(a.get("old") or []), was]))
        a.update(id=new_id, username=user)
        a.pop("rested", None)
    return cfg


def find(p: dict, a: dict, key: str):
    acc, rows = p["account"], [x for x in listed(key) if x["on"]]
    busy = {v.get("id") for k, v in accounts().items() if k != acc}
    fresh = [x for x in rows if x["id"] not in busy and x["id"] != p["old"] and re.fullmatch(r"[0-9a-f]{24}", x["id"])]
    if len(fresh) > 1:                                         # в Zernio есть и посторонние: наш подключён после начала замены
        fresh = [x for x in fresh if int(x["id"][:8], 16) >= int(p.get("since") or 0) - 60]
    if len(fresh) > 1:
        raise Stop("в Zernio несколько новых аккаунтов: " + ", ".join("@" + x["user"] for x in fresh) + ". Удали там лишние")
    if not fresh and any(x["id"] == p["old"] for x in rows):
        if botline.send("swap", acc=acc, id=p["old"], user=a["username"], tag=tag_of(a)) != "ok":
            raise Stop("бот не ответил")
        return tg.edit_text(p["chat_id"], p["ack_id"], f"ℹ️ <b>{tg.esc(a['name'])}</b>: подключён прежний @{tg.esc(a['username'])}, всё осталось как было. Чтобы поставить новый, выйди из старого на tiktok.com и начни замену заново.")
    if not fresh:
        raise Stop("нового аккаунта в Zernio пока нет. Открой ссылку, разреши доступ и нажми «Подключил»")
    new = fresh[0]
    if not re.fullmatch(r"[\w.]{2,24}", new["user"]):
        raise Stop("Zernio не показал ник нового аккаунта. Подожди минуту")
    cfg = {}

    def config(text):
        cfg.update(replaced(json.loads(text), acc, new["id"], new["user"]))
        return json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"

    def js(text):
        m = re.search(r"export const SWAPPED = (\{.*\});", text, re.S)
        now = {**json.loads(m[1]), acc: {"id": new["id"], "user": new["user"], "tag": tag_of(cfg[acc])}}
        return text[:m.start(1)] + json.dumps(now, ensure_ascii=False, indent=2) + text[m.end(1):]
    put(CONFIG, config, f"config: {a['name']} теперь @{new['user']} [skip ci]")
    put(SWAPPED, js, f"bot: {a['name']} теперь @{new['user']} [skip ci]")
    if botline.send("swap", acc=acc, id=new["id"], user=new["user"], tag=tag_of(cfg[acc])) != "ok":
        raise Stop("настройки записал, но бот не ответил")
    t = rest_until(new["id"], cfg[acc])
    tg.edit_text(p["chat_id"], p["ack_id"], f"✅ <b>{tg.esc(a['name'])}</b> теперь @{tg.esc(new['user'])}.\n\n🛌 Отлёжка до {time.strftime('%d.%m, %H:%M', time.gmtime(t + 3 * 3600))} МСК. Потом серии пойдут по прежнему расписанию, если канал и автопубликация включены.")


def run(p: dict):
    acc = str(p.get("account") or "")
    a = accounts().get(acc)
    if not a or not re.fullmatch(r"[0-9a-f]{24}", str(p.get("old") or "")):
        raise SystemExit("непонятное задание")
    name = a.get("key") or ZERNIO_KEYS[0]
    key = (os.environ.get(name) or "").strip()
    try:
        if not key:
            raise Stop(f"в GitHub нет секрета {name}", True)
        (find if p["zernio"] == "find" else swap)(p, a, key)
    except Stop as e:
        print("не вышло:", e)
        if e.safe and p["zernio"] == "swap":
            botline.send("swapfail", acc=acc)
            return tg.edit_text(p["chat_id"], p["ack_id"], f"❌ {tg.esc(a['name'])}: {tg.esc(str(e))}.")
        sorry(p, f"{a['name']}: {e}")
    except Exception as e:  # noqa: BLE001 — в тексте ошибки может быть ссылка, поэтому только тип
        print("сбой:", type(e).__name__)
        sorry(p, f"{a['name']}: сбой связи ({type(e).__name__})")
