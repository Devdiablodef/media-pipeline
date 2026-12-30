"""Сообщение боту (bot/worker.js, /gate) без привязки к публикации. Адрес бота в журнал не пишем: он публичный."""
import hashlib
import os
import time

import requests

import tg


def send(act: str, tries: int = 3, **data) -> str | None:
    """Ответ бота или None, если не дозвались."""
    for i in range(tries):
        try:
            secret = hashlib.sha256((os.environ["TG_BOT_TOKEN"].strip() + ":webhook").encode()).hexdigest()[:48]      # как в deploy-bot.yml
            r = requests.post(tg.call("getWebhookInfo")["url"].rstrip("/") + "/gate", timeout=15, headers={"X-Telegram-Bot-Api-Secret-Token": secret},
                              json={"key": "0:0", "act": act, **data})
            if r.ok:
                return r.json().get("v")
        except Exception as e:  # noqa: BLE001
            print("бот не ответил:", type(e).__name__)
        if i + 1 < tries:
            time.sleep(3 * (i + 1))
    return None
