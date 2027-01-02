"""Новые серии «Свидетеля» с нашим именем файла бот берёт в разбор, старые и готовые копии — нет."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import gdrive_sync as g  # noqa: E402


class Episode(unittest.TestCase):
    def test_new(self):
        n = g.named(g.episode("2027-01-02 svid_14 Свидетель — серия 14, «Четыре пуговицы».mp4"))
        self.assertEqual(n["title"], "Свидетель — серия 14, «Четыре пуговицы»")
        self.assertTrue(n["cover"].startswith("Серия 14|"))
        self.assertTrue(g.episode("2027-01-02 svid_18 Свидетель — серия 18, «Кто ходит сверху?».mp4"))

    def test_skip(self):
        for name in ("2026-12-23 svid_04 Свидетель — серия 4, «Пароль».mp4", "2026-12-23 svid_13 Пуговица.mp4",
                     "2027-01-03 svid_14 Свидетель — серия 14, «Четыре пуговицы» с баннером.mp4",
                     "2027-01-03 gd_h_abc Свидетель — серия 14, «Четыре пуговицы».mp4", "Свидетель — 1 серия.mp4"):
            self.assertEqual(g.episode(name), "", name)


if __name__ == "__main__":
    unittest.main()
