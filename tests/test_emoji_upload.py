"""Загрузка набора: лимит Телеграма не мешает, загруженное не грузится второй раз, прерванный запуск продолжается."""
import importlib.util
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]


def load():
    spec = importlib.util.spec_from_file_location("emoji_upload", ROOT / "scripts/emoji_upload.py"); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


class Fake:
    """Телеграм: берёт файлы, на каждом пятом просит подождать, помнит набор."""
    def __init__(self, fail_add=None): self.up = 0; self.asked = set(); self.set = None; self.fail_add = fail_add; self.sizes = []

    def post(self, url, data, files, timeout):
        method = url.rsplit("/", 1)[1]; r = getattr(self, method)(data, files); return mock.Mock(json=lambda: r)

    def uploadStickerFile(self, d, f):
        name = f["sticker"][0]
        if int(name[:2]) % 5 == 0 and name not in self.asked: self.asked.add(name); return {"ok": False, "error_code": 429, "description": "Too Many Requests", "parameters": {"retry_after": 200}}
        self.up += 1; return {"ok": True, "result": {"file_id": "id-" + name}}

    def getMe(self, d, f): return {"ok": True, "result": {"username": "test_bot"}}
    def getStickerSet(self, d, f): return {"ok": True, "result": {"stickers": [{"custom_emoji_id": "e" + s["sticker"]} for s in self.set]}} if self.set is not None else {"ok": False, "description": "STICKERSET_INVALID"}
    def createNewStickerSet(self, d, f): self.set = json.loads(d["stickers"]); self.sizes.append(len(self.set)); return {"ok": True}

    def addStickerToSet(self, d, f):
        if len(self.set) == self.fail_add: self.fail_add = None; return {"ok": False, "description": "сбой"}
        self.set.append(json.loads(d["sticker"])); return {"ok": True}


class Upload(unittest.TestCase):
    def setUp(self):
        self.m = load(); t = Path(tempfile.mkdtemp()); self.m.IDS = t / "ids.json"; self.m.CONF = t / "conf.json"; self.names = [i["name"] for i in json.loads((ROOT / "assets/emoji/set.json").read_text("utf-8"))]
        for p in (mock.patch.dict(os.environ, TG_BOT_TOKEN="t"), mock.patch.object(self.m.time, "sleep"), mock.patch("builtins.print")): p.start(); self.addCleanup(p.stop)

    def run_(self, tg, *a):
        with mock.patch.object(self.m.requests, "post", tg.post): self.m.main(*a)

    def test_check_makes_no_set(self):
        tg = Fake(); self.run_(tg, "check"); self.assertEqual(tg.up, len(self.names)); self.assertIsNone(tg.set)
        self.run_(tg, "check"); self.assertEqual(tg.up, len(self.names))  # второй раз — из памяти

    def test_create_and_resume(self):
        tg = Fake(fail_add=60)
        with self.assertRaises(SystemExit): self.run_(tg, "create")
        self.assertFalse(self.m.CONF.exists()); self.run_(tg, "create"); self.assertEqual(tg.sizes, [50]); self.assertEqual(tg.up, len(self.names))
        ids = json.loads(self.m.CONF.read_text("utf-8")); self.assertEqual(list(ids), self.names); self.assertEqual(ids["rocket"], "eid-12-rocket.tgs")

    def test_stickers_keep_emoji_ids(self):
        tg = Fake(); self.run_(tg, "create", "stickers"); self.assertEqual(tg.sizes, [16]); self.assertFalse(self.m.CONF.exists())


if __name__ == "__main__":
    unittest.main()
