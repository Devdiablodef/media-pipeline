"""«🔁 Заменить аккаунт»: что удаляем в Zernio, что пишем в настройки и что говорим человеку. Сети нет, всё подставное."""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import gdrive_sync  # noqa: E402
import tt_accounts as ta  # noqa: E402
import zernio_swap as z  # noqa: E402

OLD, NEW, MAIN = "6b281db513d4a69a9d26d46c", "6b39000013d4a69a9d26d46c", "6b24717f6b4c3442c4c836c6"


class R:
    def __init__(self, data=None, status=200):
        self.data, self.status_code, self.ok = data, status, status < 400

    def json(self):
        return self.data


def row(i, user, on=True):
    return {"_id": i, "platform": "tiktok", "username": user, "profileId": {"_id": "prof1"}, "isActive": on}


class Swap(unittest.TestCase):
    def go(self, act, rows, delete=None, connect=None, bot="ok"):
        self.calls, self.bot, self.said, self.files = [], [], [], {}

        def req(method, url, **kw):
            path = url.split("/api/v1")[1]
            self.calls.append((method, path))
            if method == "DELETE":
                return delete or R({"message": "ok"})
            if path == "/accounts":
                return R({"accounts": rows})
            if path == "/profiles":
                return R({"profiles": [{"_id": "prof1", "isDefault": True}]})
            return connect or R({"authUrl": "https://www.tiktok.com/auth?x"})

        def put(path, change, note):
            self.files[path] = change(open(os.path.join(ta.ROOT, path), encoding="utf-8").read())
        with mock.patch.dict(os.environ, {"ZERNIO_API_KEY": "k1"}), mock.patch.object(z.requests, "request", req), mock.patch.object(z, "put", put), \
                mock.patch.object(z.botline, "send", lambda a, **k: self.bot.append((a, k)) or bot), \
                mock.patch.object(z.tg, "edit_text", lambda c, m, t, reply_markup=None: self.said.append((t, reply_markup))):
            z.run({"zernio": act, "account": "town", "old": OLD, "since": 0x6b390000, "chat_id": 42, "ack_id": 9})
        return self.said[-1]

    def test_swap_deletes_only_ours_and_gives_link(self):
        text, kb = self.go("swap", [row(MAIN, "shm_project"), row(OLD, "mogglox")])
        self.assertEqual([c for c in self.calls if c[0] == "DELETE"], [("DELETE", f"/accounts/{OLD}")])
        self.assertEqual(kb["inline_keyboard"][0][0]["url"], "https://www.tiktok.com/auth?x")
        self.assertIn("удалён из Zernio", text)

    def test_other_nick_under_id_is_not_deleted(self):
        text, _ = self.go("swap", [row(OLD, "someone")])
        self.assertFalse([c for c in self.calls if c[0] == "DELETE"])
        self.assertEqual(self.bot[0][0], "swapfail")
        self.assertIn("Ничего не удалял", text)

    def test_delete_refused(self):
        self.go("swap", [row(OLD, "mogglox")], delete=R({"code": "insufficient_permissions"}, 403))
        self.assertEqual(self.bot[0][0], "swapfail")
        self.assertFalse([c for c in self.calls if "/connect" in c[1]])

    def test_again_after_delete_only_link(self):
        self.go("swap", [row(MAIN, "shm_project")])
        self.assertFalse([c for c in self.calls if c[0] == "DELETE"])
        self.assertIn(("GET", "/connect/tiktok"), self.calls)

    def test_limit_is_explained_and_channel_stays_stopped(self):
        text, kb = self.go("swap", [row(OLD, "mogglox")], connect=R({"code": "platform_account_limit"}, 403))
        self.assertIn("через час", text)
        self.assertEqual(self.bot, [])
        self.assertIn("au:rp4:town", str(kb))

    def test_find_writes_config(self):
        text, _ = self.go("find", [row(MAIN, "shm_project"), row(NEW, "new.nick")])
        cfg = json.loads(self.files[z.CONFIG])
        self.assertEqual((cfg["town"]["id"], cfg["town"]["username"], cfg["town"]["old"], cfg["town"]["tags"]), (NEW, "new.nick", ["mogglox"], ["#new.nick", "#WinDrop"]))
        self.assertEqual(cfg["main"]["id"], MAIN)
        self.assertIn(f'"id": "{NEW}"', self.files[z.SWAPPED])
        self.assertEqual(self.bot, [("swap", {"acc": "town", "id": NEW, "user": "new.nick", "tag": "new.nick"})])
        self.assertIn("Отлёжка до", text)
        with mock.patch.object(ta.json, "load", lambda f: json.loads(json.dumps(cfg))):      # старого ника в подписях новых роликов быть не должно
            self.assertEqual(ta.retag("Привет #mogglox от @mogglox", acc="town"), "Привет #new.nick от @new.nick")
            self.assertEqual(ta.retag("Привет #mogglox", acc="main"), "Привет #shm_project")

    def test_find_nothing_and_old_returned(self):
        text, kb = self.go("find", [row(MAIN, "shm_project")])
        self.assertIn("пока нет", text)
        self.assertEqual((self.files, self.bot), ({}, []))
        text, _ = self.go("find", [row(OLD, "mogglox")])
        self.assertIn("подключён прежний", text)
        self.assertEqual((self.files, self.bot[0][1]["id"]), ({}, OLD))

    def test_find_two_strangers_not_guessed(self):
        text, _ = self.go("find", [row(NEW, "a_one"), row("6b39000113d4a69a9d26d46c", "b_two")])
        self.assertIn("несколько новых", text)
        self.assertEqual(self.files, {})

    def test_rested_is_not_inherited(self):
        cfg = z.replaced({"surv": {"id": OLD, "username": "x", "tag": "т", "tags": ["#т"], "rested": True}}, "surv", NEW, "y")
        self.assertNotIn("rested", cfg["surv"])
        self.assertEqual(cfg["surv"]["tags"], ["#т"])


class Queue(unittest.TestCase):
    def test_what_goes_to_queue(self):
        q = gdrive_sync.queued
        self.assertEqual(q("main", "Вася/Свидетель", "2027-01-05 svid_20 Свидетель — серия 20, «Лифт».mp4")["named"]["title"], "Свидетель — серия 20, «Лифт»")
        self.assertEqual(q("main", "Вася/Свидетель", "Свидетель — 21 — Крыша.mp4")["named"]["title"], "Свидетель — серия 21, «Крыша»")
        for folder, name in (("Вася/Свидетель", "Свидетель — 05 — Старая.mp4"), ("Что если", "2027-01-05 wi_020 Что если.mp4"), ("Туман", "Туман — 20 — Дом.mp4"), ("Вася/Свидетель", "черновик.mp4")):
            self.assertIsNone(q("main", folder, name), name)
        self.assertIsNone(q("town", "В этом городе", "x.mp4"))
        self.assertIsNotNone(q("shad", "Тень в кубе", "x.mp4"))


if __name__ == "__main__":
    unittest.main()
