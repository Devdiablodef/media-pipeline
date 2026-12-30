"""Розыгрыши: решение по заявкам, билеты, накрутка, копии, чужие бренды, правила баннера."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import contest as c  # noqa: E402
import contest_banner as cb  # noqa: E402

DAY, T0 = 86400, 1798318800                                     # 27.12.2026, 00:00 МСК
CFG = {"tag": "забегWinDrop", "cid": "забегwindrop", "from": T0, "to": T0 + 8 * DAY + 20 * 3600, "min": 1000}


def rec(n, user="a", d=0, v=1500, **kw):
    return {"n": n, "id": str(n), "url": f"https://www.tiktok.com/@{user}/video/{n}", "user": user, "nick": "", "t": T0 + d * DAY + 3600 + n, "v": v, "like": round(v * .05), "com": 3, "sh": 1, "save": 1,
            "tags": ["забегwindrop"], "gone": "", "issues": [], "notes": [], **kw}


def judged(*rs):
    return {r["n"]: r for r in c.judge(list(rs), CFG)}


class Judge(unittest.TestCase):
    def test_tag_any_case(self):
        for t in ("#забегWinDrop", "#ЗАБЕГWINDROP", "забегwindrop", "#Забегwindrop"):
            self.assertEqual(c.norm(t), c.norm(CFG["tag"]))
        self.assertIn("нет хештега", judged(rec(1, tags=["windrop", "забегwindrop2"]))[1]["why"][0])

    def test_dates_views(self):
        r = judged(rec(1, d=-1), rec(2, d=9), rec(3, v=999), rec(4, user="b", v=1000))
        self.assertEqual([r[k]["st"] for k in (1, 2, 3, 4)], ["bad", "bad", "bad", "ok"])

    def test_one_ticket_a_day(self):
        r = judged(rec(1), rec(2), rec(3, d=1), rec(4, user="b"), rec(5, user="c", nick="@Bob"), rec(6, user="d", nick="@bob"))
        self.assertEqual([r[k]["st"] for k in range(1, 7)], ["ok", "bad", "ok", "ok", "ok", "bad"])
        self.assertEqual(sorted(x["ticket"] for x in r.values() if x["ticket"]), [1, 2, 3, 4])
        self.assertIn("заявка 1", r[2]["why"][0])

    def test_failed_video_does_not_take_the_day(self):
        r = judged(rec(1, issues=[["bad", "banner", "баннера нет"]]), rec(2))
        self.assertEqual((r[1]["st"], r[2]["st"]), ("bad", "ok"))

    def test_owner_decides(self):
        r = judged(rec(1, issues=[["ask", "ads", "х"]]), rec(2, user="b", issues=[["ask", "ads", "х"]], man=1), rec(3, user="c", man=0))
        self.assertEqual([r[k]["st"] for k in (1, 2, 3)], ["ask", "ok", "bad"])

    def test_fake_views(self):
        self.assertEqual(judged(rec(1, v=9000, like=5))[1]["st"], "ask")
        self.assertEqual(c.fake({"v": 1283, "like": 22, "com": 1, "sh": 8, "save": 1}), [])
        self.assertTrue(c.fake({"v": 20000, "like": 900, "com": 0, "sh": 9, "save": 9}))
        self.assertFalse(c.fake({"v": 20000, "like": 900, "com": 0, "sh": 9, "save": 9, "cs": 1}))      # комментарии закрыты

    def test_copies(self):
        ph = "".join(f"{(0x9E3779B97F4A7C15 * k) & (2 ** 64 - 1):016x}" for k in range(1, 21))
        r = judged(rec(1, ph=ph, phm=""), rec(2, user="b", ph=ph, phm=""), rec(3, d=1, ph=ph, phm=""))
        self.assertEqual([r[k]["st"] for k in (1, 2, 3)], ["ok", "ask", "bad"])

    def test_brands(self):
        self.assertEqual(c.brand_in("Лучшие кейсы RUB UP 🔥"), "rubup")
        self.assertEqual(c.brand_in("mistake был мой #WinDrop"), "")
        self.assertEqual(c.brand_in("играю на Stake"), "stake")

    def test_table(self):
        import io
        from openpyxl import load_workbook
        rs = c.judge([rec(1), rec(2, user="b", issues=[["ask", "ads", "х"]]), rec(3, gone="ролик удалён")], CFG)
        wb = load_workbook(io.BytesIO(c.sheet(rs, CFG)))
        self.assertEqual([x[0].value for x in wb["Билеты"].iter_rows(min_row=2)], [1])
        self.assertEqual([x[1].value for x in wb["Все заявки"].iter_rows(min_row=2)], ["билет", "решить", "нет"])


class Banner(unittest.TestCase):
    def q(self, **kw):
        return {"key": "two", "t0": 27, "from": 27.2, "to": 33.6, "sec": 6.8, "sound": 6, "area": .247, "dx": 0, "dy": 0, **kw}

    def test_rules(self):
        kinds = lambda dur, *q: [x[1] for x in cb.rules({"dur": dur, "items": list(q)})]  # noqa: E731
        self.assertEqual(kinds(60, self.q()), [])
        self.assertEqual(kinds(60), ["баннера нет или он без звука"])
        self.assertEqual(kinds(60, self.q(sec=5.5)), [])
        for bad in (dict(sound=0), dict(sec=2), dict(sec=5), dict(area=.1), dict(dy=-.3), {"from": 2, "to": 8}):
            self.assertEqual(len(kinds(60, self.q(**bad))), 1, bad)
        self.assertEqual(kinds(60, self.q(sec=4.5, part=6.8, speed=1.5, sound=4.5)), [])                       # ускорен до 1,5 и не обрезан
        self.assertIn("ускорен", kinds(60, self.q(sec=3.4, part=6.8, speed=2.0, sound=3.4))[0])
        self.assertIn("обрезан", kinds(60, self.q(sec=3.1, part=4.0, speed=1.3, sound=3.1))[0])
        self.assertEqual(len(kinds(150, self.q())), 1)
        self.assertEqual(kinds(150, self.q(), self.q(**{"from": 91, "to": 97})), [])


if __name__ == "__main__":
    unittest.main()
