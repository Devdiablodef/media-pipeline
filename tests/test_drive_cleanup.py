"""Автоочистка Google Диска спустя 2–3 дня после публикации на каналы TikTok и в Telegram-канал SHM."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
import drive_cleanup as dc  # noqa: E402

NOW = datetime(2026, 12, 31, 12, 0, tzinfo=timezone.utc)


def h_id(s: str) -> str:
    return "h_" + hashlib.sha256(s.encode("utf-8")).hexdigest()[:24]


class DriveCleanupTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.idx = os.path.join(self.d, "index.json")
        self.seen = os.path.join(self.d, "seen.json")
        self.serials = os.path.join(self.d, "serials.json")

        old_ts = (NOW - timedelta(days=3, hours=2)).isoformat()
        fresh_ts = (NOW - timedelta(days=1, hours=5)).isoformat()

        src_fid = "driveSourceOldFile1"
        src_hash = h_id(src_fid)
        self.src_fid, self.src_hash = src_fid, src_hash
        self.gd_item = f"gd_{src_hash[:14]}"

        with open(self.seen, "w", encoding="utf-8") as fh:
            json.dump({src_hash: {"name": "Тень — 01.mp4", "folder": "Тень в кубе"}}, fh)
        with open(self.idx, "w", encoding="utf-8") as fh:
            json.dump(
                [
                    {"id": "wi_010", "status": "posted", "postedAt": old_ts},
                    {"id": "wi_014", "status": "delivered", "postedAt": old_ts},
                ],
                fh,
            )
        with open(self.serials, "w", encoding="utf-8") as fh:
            json.dump(
                {
                    "там за дверью": {
                        "done": 2,
                        "posted_at": {"1": old_ts, "2": old_ts},
                    }
                },
                fh,
            )

        self.assets = {
            "msg_10.json": {
                "id": self.gd_item,
                "title": "Тень — серия 1",
                "posted": True,
                "posted_at": old_ts,
                "video_asset": f"{self.gd_item}.mp4",
                "cover_asset": f"{self.gd_item}.cover.jpg",
            },
            f"{self.gd_item}.mp4": b"v",
            f"{self.gd_item}.cover.jpg": b"c",
            "msg_20.json": {
                "id": "town_e20",
                "title": "Пол — это лава — серия 20",
                "posted": True,
                "posted_at": fresh_ts,
                "video_asset": "town_e20.mp4",
            },
            "town_e20.mp4": b"v",
            "msg_30.json": {
                "id": "town_e25",
                "title": "Лифт — серия 25",
                "posted": False,
                "saved_at": old_ts,
                "video_asset": "town_e25.mp4",
            },
            "town_e25.mp4": b"v",
        }
        self.json_store = {}

        self.drive = [
            {"id": src_fid, "name": "Тень — 01.mp4", "folder": "Тень в кубе", "trashed": False},
            {"id": "out_gd1", "name": f"2026-12-27 {self.gd_item} Тень 1.mp4", "folder": "Тень в кубе", "trashed": False},
            {"id": "out_wi10", "name": "2026-12-25 wi_010 Что если.mp4", "folder": "Что если/2026-12", "trashed": False},
            {"id": "out_wi14", "name": "2026-12-25 wi_014 Что если.mp4", "folder": "Что если/2026-12", "trashed": False},
            {"id": "out_e20", "name": "2026-12-30 town_e20 Пол лава.mp4", "folder": "В этом городе", "trashed": False},
            {"id": "out_e25", "name": "2026-12-20 town_e25 Лифт.mp4", "folder": "В этом городе", "trashed": False},
            {"id": "ser_1", "name": "01 Начало.mp4", "folder": "Сериалы в канал/Там, за дверью", "trashed": False},
            {"id": "ser_2", "name": "02 Шаги.mp4", "folder": "Сериалы в канал/Там, за дверью", "trashed": False},
            {"id": "ser_3", "name": "03 Финал.mp4", "folder": "Сериалы в канал/Там, за дверью", "trashed": False},
        ]
        self.trash_calls = []

        def trash(item_id, file_id="", dry=False):
            self.trash_calls.append((item_id, file_id, dry))
            hit = [
                f
                for f in self.drive
                if not f["trashed"]
                and ((f["name"][11:].startswith(item_id + " ") if re.match(r"^\d{4}-\d{2}-\d{2} ", f["name"]) else False) or (file_id and f["id"] == file_id))
            ]
            for f in hit:
                if not dry:
                    f["trashed"] = True
            return [{**f, "trashed": not dry} for f in hit]

        import re

        for p in (
            mock.patch.dict(os.environ, {"GDRIVE_WEBAPP_URL": "https://script.google.com/macros/s/test/exec"}),
            mock.patch.object(dc, "INDEX_FILE", self.idx),
            mock.patch.object(dc, "SERIALS_STATE", self.serials),
            mock.patch.object(dc.farm_delete, "SEEN_FILE", self.seen),
            mock.patch.object(dc.gdrive, "list_videos", lambda: [dict(f) for f in self.drive if not f["trashed"]]),
            mock.patch.object(dc.gdrive, "trash", trash),
            mock.patch.object(dc.voice_stage, "assets", lambda: {k: {"name": k} for k in self.assets}),
            mock.patch.object(dc.voice_stage, "read_json", lambda a: self.assets[a["name"]]),
            mock.patch.object(dc.voice_stage, "delete_asset", lambda a: self.assets.pop(a["name"], None)),
            mock.patch.object(dc.voice_stage, "load_json", lambda n: self.json_store.get(n)),
            mock.patch.object(dc.voice_stage, "save_json", lambda n, d: self.json_store.__setitem__(n, d)),
        ):
            p.start()
            self.addCleanup(p.stop)

    def trashed_ids(self):
        return sorted(f["id"] for f in self.drive if f["trashed"])

    def test_cleans_only_posted_older_than_keep_days(self):
        res = dc.run(keep_days=3, now=NOW)
        self.assertTrue(res["ok"])
        # Удалены только: исходник и рендер gd_item (старше 3 дн.), wi_010 (posted старше 3 дн.), и серии 1–2 из «Сериалы в канал»
        self.assertEqual(self.trashed_ids(), sorted([self.src_fid, "out_gd1", "out_wi10", "ser_1", "ser_2"]))
        # Свежая серия (1 день), неопубликованная серия (town_e25, wi_014) и невышедшая 3-я серия канала НЕ тронуты
        for keep in ("out_wi14", "out_e20", "out_e25", "ser_3"):
            self.assertNotIn(keep, self.trashed_ids())
        # Из voice-staging убраны тяжёлые медиа старой опубликованной карточки, но сам msg_10.json сохранён
        self.assertNotIn(f"{self.gd_item}.mp4", self.assets)
        self.assertNotIn(f"{self.gd_item}.cover.jpg", self.assets)
        self.assertIn("msg_10.json", self.assets)
        self.assertIn("town_e20.mp4", self.assets)
        self.assertIn("town_e25.mp4", self.assets)
        # В drive_cleaned.json нет сырых file_id Google Диска
        saved_txt = json.dumps(self.json_store[dc.CLEANED_ASSET])
        self.assertNotIn(self.src_fid, saved_txt)
        self.assertNotIn("ser_1", saved_txt)

        # Повторный запуск ничего повторно не дёргает
        calls_before = len(self.trash_calls)
        dc.run(keep_days=3, now=NOW)
        self.assertEqual(len(self.trash_calls), calls_before)

    def test_dry_run_changes_nothing(self):
        res = dc.run(keep_days=3, dry=True, now=NOW)
        self.assertEqual(res["trashed"], 5)
        self.assertEqual(self.trashed_ids(), [])
        self.assertIn(f"{self.gd_item}.mp4", self.assets)
        self.assertNotIn(dc.CLEANED_ASSET, self.json_store)

    def test_legacy_serial_without_timestamp_gets_grace_period(self):
        with open(self.serials, "w", encoding="utf-8") as fh:
            json.dump({"там за дверью": {"done": 2}}, fh)
        dc.run(keep_days=3, now=NOW)
        self.assertNotIn("ser_1", self.trashed_ids())
        self.assertNotIn("ser_2", self.trashed_ids())
        # Спустя 3 дня и 1 час после проставления отметки — уходят в корзину
        dc.run(keep_days=3, now=NOW + timedelta(days=3, hours=1))
        self.assertIn("ser_1", self.trashed_ids())
        self.assertIn("ser_2", self.trashed_ids())
        self.assertNotIn("ser_3", self.trashed_ids())


if __name__ == "__main__":
    unittest.main()
