"""Сериалы из папки «Сериалы в канал» выходят в Telegram сами: целиком, один раз и без баннера."""
import datetime as dt
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import serial_auto as s  # noqa: E402

NOW = dt.datetime(2026, 12, 27, 12, tzinfo=dt.timezone.utc)


def f(name, hours=2, folder="Сериалы в канал/Там, за дверью"):
    t = (NOW - dt.timedelta(hours=hours)).isoformat()
    return {"id": name, "name": name, "folder": folder, "modified": t, "created": t}


class Auto(unittest.TestCase):
    def test_numbers_and_titles(self):
        for n, want, t in (("02 Соседка.mp4", 2, "Соседка"), ("Свидетель — 3 серия.mp4", 3, ""), ("Серия 5 - Новый жилец.mp4", 5, "Новый жилец"), ("Моя тень — злодей — 01 — По ту сторону стекла.mp4", 1, "По ту сторону стекла"),
                           ("дверь_7.mp4", 7, ""), ("просто ролик.mp4", None, "")):
            self.assertEqual((s.number(n), s.ep_title(n)), (want, t), n)

    def test_plan(self):
        p = lambda files, done=0: (lambda r: ([n for n, _ in r[0]], r[1]))(s.plan(files, done, NOW))      # noqa: E731
        self.assertEqual(p([f("02 б.mp4"), f("01 а.mp4")]), ([1, 2], ""))
        self.assertEqual(p([f("01 а.mp4"), f("02 б.mp4", 0.5)]), ([], ""))                 # ещё загружает
        self.assertEqual(p([f("01 а.mp4")]), ([], ""))                                     # одна серия — не сериал
        self.assertEqual(p([f("01 а.mp4"), f("02 б.mp4"), f("03 в.mp4")], 2), ([3], ""))    # доложили новую
        self.assertEqual(p([f("01 а.mp4"), f("02 б.mp4")], 2), ([], ""))
        self.assertIn("не хватает серий: 2", p([f("01 а.mp4"), f("03 в.mp4")])[1])
        self.assertIn("два файла", p([f("01 а.mp4"), f("1 серия.mp4")])[1])
        self.assertIn("номер серии", p([f("01 а.mp4"), f("ролик.mp4")])[1])

    def test_split_and_folders(self):
        self.assertEqual(s.split(list(range(1, 14))), [(1, 7), (8, 13)])
        self.assertEqual(s.split([1, 2, 3]), [(1, 3)])
        self.assertEqual(s.split([14]), [(14, 14)])
        self.assertEqual(list(s.serials([f("01.mp4"), f("x.mp4", folder="8BitStories"), f("y.mp4", folder="Сериалы в канал")])), ["Там, за дверью"])
        self.assertEqual(s.key("ТАМ ЗА ДВЕРЬЮ"), s.key("Там, за дверью"))

    def go(self, send, ad=False):
        log, state = [], {}
        with mock.patch.object(s.gdrive_sync, "download_drive_video", lambda i, d: d), mock.patch.object(s.banner, "check", lambda v: {"banner": ad}), mock.patch.object(s.describe, "duration", lambda v: 60), \
                mock.patch.object(s, "teaser", lambda v, t: ("Завязка.", 5)), mock.patch.object(s.describe, "frame_at", lambda v, x: None), mock.patch.object(s.describe, "make_cover", lambda i, t, d: d), \
                mock.patch.object(s.serial_post, "stage", lambda c, v, k: {"video": v, "cover": k, "duration": 60}), mock.patch.object(s, "save", lambda st, n: log.append(st[s.key("Там, за дверью")]["done"])), \
                mock.patch.object(s.serial_post, "send", send):
            try:
                s.publish("Там, за дверью", [(1, f("01.mp4")), (2, f("02.mp4"))], "-1", ["7"], state)
            except RuntimeError as e:
                return log, str(e)
        return log, ""

    def test_publish(self):
        sent = []
        self.assertEqual(self.go(lambda c, x, p, h: sent.append((c, p)) or [1, 2]), ([2], ""))      # записали до отправки
        self.assertEqual(sent, [("-1", {"from": 1, "to": 2, "text": "Завязка."})])

        def no(text):
            def send(*a):
                raise RuntimeError(text)
            return send
        self.assertEqual(self.go(no("Telegram sendMediaGroup: Bad Request"))[0], [2, 0])            # отказ — можно ещё раз
        self.assertEqual(self.go(no("Telegram sendMediaGroup: связь оборвалась (X)"))[0], [2])      # могло и уйти — второй раз не шлём
        self.assertEqual(self.go(no("не должны были дойти"), ad=True)[0], [])

    def test_caption(self):
        x = {"title": "Там, за дверью", "emoji": "🎬", "tiktok": "shm_project", "name": "SHM_PROJECT"}
        self.assertIn("Серии 1–5", s.serial_post.caption(x, {"from": 1, "to": 5, "text": "а"}))
        one = s.serial_post.caption(x, {"from": 6, "to": 6, "text": ""})
        self.assertIn("<b>Серия 6</b>", one)
        self.assertNotIn("<i></i>", one)


if __name__ == "__main__":
    unittest.main()
