"""Не выложил ли владелец ролик сам: перед публикацией ищем в профиле TikTok ролик с такой же подписью."""
import os
import re
import sys
import time


def _norm(text: str) -> str:
    return re.sub(r"[\W_]+", "", re.sub(r"#\S+", "", text or "").lower())[:60]


def find(meta: dict) -> str | None:
    """Ссылка на уже выложенный ролик или None. Профиль не прочитался — ошибка: лучше не выложить, чем выложить дважды.
    Работает только при публикации (voice_post.py), остальным читателям карточек не мешает."""
    if os.path.basename(sys.argv[0]) != "voice_post.py":
        return None
    want = _norm(meta.get("caption") or "")
    if len(want) < 20:                       # по короткой подписи легко спутать разные ролики
        return None
    import tg_stats
    import tt_accounts
    acc = meta.get("account") or tt_accounts.account_key(meta.get("id") or "")
    username = tt_accounts.accounts()[acc]["username"]
    err = None
    for i in range(3):
        try:
            for v in tg_stats.public_videos(username):
                fresh = time.time() - float(v.get("create_time") or 0) < 60 * 86400
                if fresh and _norm(v.get("video_description")) == want:
                    return v.get("share_url") or f"https://www.tiktok.com/@{username}"
            return None
        except Exception as e:  # noqa: BLE001
            if "пустой список" in str(e):   # в профиле ещё нет роликов
                return None
            err = e
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"не смог проверить профиль @{username}, не выложен ли ролик вручную, поэтому не публикую ({str(err)[:100]})")
