"""Эмодзи из assets/emoji: файлы подходят под правила Телеграма, а имена покрывают всё, что используют посты."""
import gzip
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ITEMS = json.loads((ROOT / "assets/emoji/set.json").read_text("utf-8"))


def nodes(x):
    if isinstance(x, dict):
        yield x
        for v in x.values(): yield from nodes(v)
    elif isinstance(x, list):
        for v in x: yield from nodes(v)


class Emoji(unittest.TestCase):
    def test_files_fit_telegram(self):
        for d, it in [("emoji", i) for i in ITEMS] + [("stickers", i) for i in json.loads((ROOT / "assets/stickers/set.json").read_text("utf-8"))]:
            raw = (ROOT / "assets" / d / it["file"]).read_bytes(); js = json.loads(gzip.decompress(raw))
            with self.subTest(it["file"]):
                self.assertLessEqual(len(raw), 64 * 1024); self.assertEqual((js["w"], js["h"], js["fr"], js["ip"]), (512, 512, 60, 0)); self.assertLessEqual(js["op"], 180); self.assertEqual(js.get("tgs"), 1)
                self.assertTrue(all(l["ty"] in (3, 4) for l in js["layers"]))
                for d in nodes(js):
                    self.assertFalse({"masksProperties", "ef", "tt"} & set(d)); self.assertNotIn(d.get("ty"), ("rp", "sr", "mm", "gs")); self.assertFalse(isinstance(d.get("x"), str)); self.assertFalse(d.get("ddd")); self.assertFalse(d.get("ao"))

    def test_set_list(self):
        self.assertEqual(len({i["name"] for i in ITEMS}), len(ITEMS)); self.assertEqual({i["file"] for i in ITEMS}, {p.name for p in (ROOT / "assets/emoji").glob("*.tgs")})
        for i in ITEMS: self.assertTrue(i["emoji"]); self.assertLessEqual(sum(map(len, i["keywords"])), 64)

    def test_posts_find_every_name(self):
        """Имена, которые знают посты, есть и в новом наборе — при смене набора ничего не пропадёт."""
        self.assertLessEqual(set(json.loads((ROOT / "config/windrop-emoji.json").read_text("utf-8"))), {i["name"] for i in ITEMS})
        text = (ROOT / "scripts/channel_make.py").read_text("utf-8"); self.assertLessEqual({m for m in re.findall(r"(?<!:):([a-z][a-z0-9_]+):(?!:)", text)}, {i["name"] for i in ITEMS})


if __name__ == "__main__":
    unittest.main()
