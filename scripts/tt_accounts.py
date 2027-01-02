"""Аккаунты TikTok фермы (config/tiktok-accounts.json): чья серия, какие хештеги, каким ключом Zernio публиковать."""
import html
import json
import os
import re
import time

import requests

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def accounts() -> dict:
    cfg = json.load(open(os.path.join(ROOT, "config", "tiktok-accounts.json"), encoding="utf-8"))
    return {k: v for k, v in cfg.items() if isinstance(v, dict) and v.get("username")}      # без ника аккаунт ещё не подключён


def account_key(item_id: str = "", hint: str = "") -> str:
    """Какому аккаунту серия: id town_* → town, id bit8_* или «8 бит» в имени файла / подписи (hint) → bit8,
    id surv_*, «дожить до утра» или «лайфхак» → surv (когда он подключён), остальное → main."""
    s = item_id or ""
    if re.search(r"(^|[^a-z])town_", s, re.I):
        return "town"
    if re.search(r"(^|[^a-z0-9])bit8_", s, re.I) or re.search(r"(?<!\d)8[\s_-]*(бит(?!в)|bit)", f"{s} {hint}", re.I):
        return "bit8"
    if (re.search(r"(^|[^a-z0-9])surv_", s, re.I) or re.search(r"дожить до утра|лайфхак", f"{s} {hint}", re.I)) and "surv" in accounts():
        return "surv"
    if (re.search(r"(^|[^a-z0-9])shad_", s, re.I) or re.search(r"тень в кубе|моя тень\W+злодей", f"{s} {hint}", re.I)) and "shad" in accounts():
        return "shad"
    return "main"


REST = 48 * 3600
REST_NEW = 96 * 3600
NEW_FROM = 1798750800  # 01.01.2027 00:00 МСК: с этого момента подключённым аккаунтам отлёжка 4 дня


def rest_until(acc_id: str, a: dict) -> float:
    """До какого времени (unix) аккаунту нельзя публиковать: двое суток после подключения в Zernio (обязательное правило владельца, 27.12),
    для подключённых с 01.01.2027 — четверо суток.
    Первые 8 знаков id в Zernio — время подключения. Непонятный id — нельзя совсем. rested в config — владелец сам снял отлёжку."""
    if a.get("rested"):
        return 0
    if not re.fullmatch(r"[0-9a-f]{24}", acc_id or ""):
        return float("inf")
    t = int(acc_id[:8], 16)
    return t + (REST_NEW if t >= NEW_FROM else REST)


def check_rest(acc_id: str, a: dict):
    t = rest_until(acc_id, a)
    if time.time() < t:
        when = "время подключения неизвестно" if t == float("inf") else "откроется " + time.strftime("%d.%m в %H:%M МСК", time.gmtime(t + 3 * 3600))
        raise PermissionError(f"{a['name']} на отлёжке: после подключения публиковать пока нельзя, {when}.")


def account(item_id: str = "", acc: str | None = None) -> dict:
    """acc — ключ аккаунта, выбранный на панели; без него аккаунт определяется по id."""
    return accounts()[acc or account_key(item_id)]


def tag_of(a: dict) -> str:
    """Главный хештег аккаунта без решётки: #shm_project, #mogglox, #8BitStories."""
    return a.get("tag") or a["username"]


def retag(text: str, item_id: str = "", acc: str | None = None) -> str:
    """Подпись под свой аккаунт: хештег или упоминание другого аккаунта меняем на свой, повтор хештега убираем."""
    all_, key = accounts(), acc or account_key(item_id)
    me = all_[key]
    for k, a in all_.items():
        # old — прежние ники канала (аккаунт заменили из бота): в подписи их быть не должно и на своём канале
        for w in ({a["username"], tag_of(a)} if k != key else set()) | {x for x in a.get("old") or [] if x.lower() != me["username"].lower()}:
            if w:
                text = re.sub(rf"(?<![\w])([#@]?){re.escape(w)}(?!\w)", lambda m: "#" + tag_of(me) if m[1] == "#" else m[1] + me["username"], text or "", flags=re.I)
    seen = []

    def once(m):
        seen.append(1)
        return m[0] if len(seen) == 1 else ""
    return re.sub(rf"[ \t]*#{re.escape(tag_of(me))}(?!\w)", once, text or "", flags=re.I)


def card_line(item_id: str = "", acc: str | None = None) -> str:
    """Строка карточки «Описания»: в какой аккаунт выйдет серия."""
    a = account(item_id, acc)
    return (f"👤 Аккаунт: <b>{html.escape(a['name'], quote=False)}</b> "
            f"(<a href=\"https://www.tiktok.com/@{a['username']}\">{a['username']}</a>)")


def recard(text: str, item_id: str = "", acc: str | None = None) -> str:
    """Готовая карточка под свой аккаунт: и строка с аккаунтом, и хештеги."""
    return re.sub(r"👤 Аккаунт: <b>.*?</a>\)", lambda _: card_line(item_id, acc), retag(text, item_id, acc))


ZERNIO_KEYS = ("ZERNIO_API_KEY", "ZERNIO_API_KEY_2", "ZERNIO_API_KEY_3")


def zernio_base() -> str:
    return (os.environ.get("ZERNIO_API_URL") or "https://zernio.com/api/v1").rstrip("/")


def zernio_target(item_id: str = "", acc: str | None = None) -> tuple[str, str]:
    """(ключ API, id аккаунта) в Zernio. id берётся из переменной или config; если там пусто — ищем аккаунт по нику во всех ключах,
    так что новый аккаунт начинает работать сразу после подключения в Zernio."""
    key = acc or account_key(item_id)
    a = accounts()[key]
    have = [(n, (os.environ.get(n) or "").strip()) for n in ZERNIO_KEYS]
    have = [(n, v) for n, v in have if v]
    if not have:
        raise RuntimeError("секрет ZERNIO_API_KEY ещё не добавлен в GitHub")
    var = {"main": "ZERNIO_ACCOUNT_ID", "town": "ZERNIO_ACCOUNT_ID_TOWN"}.get(key)
    env = (os.environ.get(var) or "").strip() if var and not a.get("old") else ""      # аккаунт заменили: в переменной остался прежний
    if env or a.get("id"):
        name = a.get("key") or "ZERNIO_API_KEY"
        if name not in dict(have):
            raise RuntimeError(f"нет секрета {name} — в нём ключ Zernio для @{a['username']}")
        return dict(have)[name], env or a["id"]
    for _, v in have:
        r = requests.get(f"{zernio_base()}/accounts", headers={"Authorization": f"Bearer {v}"}, timeout=30)
        if not r.ok:
            continue
        raw = r.json()
        for x in (raw if isinstance(raw, list) else raw.get("accounts") or raw.get("data") or []):
            if str(x.get("platform") or "").lower() == "tiktok" and str(x.get("username") or "").lstrip("@").lower() == a["username"].lower():
                return v, str(x.get("_id") or x.get("id"))
    raise RuntimeError(f"аккаунт @{a['username']} ещё не подключён в Zernio")
