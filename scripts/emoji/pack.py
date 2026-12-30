"""Весь набор: порядок, соответствие обычным эмодзи, подгонка под холст."""
import copy, json
from pathlib import Path
import numpy as np
import icons, lot, old, own, show
WORDS = tuple(n for n in old.E if n.startswith(("logo", "sale", "d247")))
# линии скорости уходят за край нарочно — размер по ним не считаем
LOOSE = {"rocket": 1.0, "x2": 1.0}
# что влетает снаружи: эти секунды в замер не идут
SKIP = {"okup": (1.6, 2.25), "diamond_smile": (1.5, 2.6), "ic_cart": (.3, .97), "ic_wallet": (.3, .95)}
META = dict(rocket="🚀 ракета буст", gift="🎁 подарок", fire="🔥 огонь дроп", x100="💯 икс x100", timer="🎯 апгрейд шанс", win="🏆 вин win победа", coin="🪙 монета", x2="⬆️ x2 апгрейд", gg="🎮 gg", okup="🤑 окуп", izi="😎 изи легко", diamond_angry="😡 злой", diamond_star="🤩 вау", diamond_smile="😎 круто", diamond_cry="😭 флоп грусть", diamond_wink="😜 подмигнуть", diamond="💎 алмаз", moneybag="💰 деньги мешок", case="💼 кейс",
            down="⬇️ вниз", left="⬅️ влево", right="➡️ вправо", up="⬆️ вверх", wheel_prizes="🎡 колесо призы", wheel="🎡 колесо", gem="💎 кристалл", percent="🏷 скидка процент", chest="🧰 сундук", gift2="🎁 подарок", crown="👑 корона топ", coin2="🪙 монета рубль", dollar="💵 доллар", rub="💰 рубль",
            **{n: "💎 windrop" for n in ("logo1", "logo2", "logo3", "logo4", "logo5")}, **{n: "🛍 sale скидка" for n in ("sale1", "sale2", "sale3")}, **{n: "⏰ 24/7" for n in ("d247_1", "d247_2", "d247_3")},
            slot="🎰 слот казино", knife="🔪 нож скин", ticket="🎟 билет розыгрыш", trophy="🏆 кубок топ", bomb="💣 бомба мины", payout="📱 выплата ролик тикток", live="🔴 live эфир", zanos="🔥 занос", new="🆕 new новинка", promo="🎫 промокод промо",
            ic_check="✅ готово да", ic_warn="❗ важно внимание", ic_info="ℹ️ инфо", ic_mail="✉️ письмо", ic_mail_ok="📨 отправлено", ic_mails="📬 письма рассылка", ic_sound="🔊 звук", ic_mute="🔇 без звука", ic_cash="💵 деньги выплата", ic_wallet="👛 кошелёк баланс", ic_cart="🛒 корзина магазин", ic_percent="🏷 скидка процент", ic_chart="📈 рост статистика", ic_gold="🥇 первое место", ic_silver="🥈 второе место", ic_bronze="🥉 третье место", ic_diamond="🏅 медаль алмаз",
            ic_user="👤 профиль", ic_users="👥 друзья рефералы", ic_hand="👋 привет", ic_devil="😈 дерзко", ic_sparkle="✨ новое блеск", ic_clock="🕐 время", ic_hourglass="⏳ ждём", ic_refresh="🔄 обновить", ic_gear="⚙️ настройки", ic_settings="🎚 параметры", ic_pencil="✏️ изменить", ic_doc="📄 правила документ", ic_key="🔑 ключ доступ")
SRC = {**old.E, **own.E, **icons.E}; assert set(SRC) == set(META), set(SRC) ^ set(META)


def root(js, s, p): js = copy.deepcopy(js); tr = js["layers"][0]["shapes"][0]["it"][-1]; tr["s"] = lot.prop((s, s)); tr["p"] = lot.prop(p); return js


def fit(name, js, lo=7, hi=505):
    if name in WORDS: return js, 1
    x0 = y0 = 9e9; x1 = y1 = -9e9
    q = SKIP.get(name, (9, 9)); idx = [i for i in range(0, js["op"], 2) if not q[0] <= i / 60 <= q[1]]
    for f in show.frames(root(js, 50, (128, 128)), idx, 256):
        a = np.asarray(f)[..., 3] > 20; ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
        if not len(xs): continue  # «ОКУП» на миг пропадает перед ударом
        x0, x1, y0, y1 = min(x0, xs[0]), max(x1, xs[-1] + 1), min(y0, ys[0]), max(y1, ys[-1] + 1)
    x0, x1, y0, y1 = ((v * 2 - 128) * 2 for v in (x0, x1, y0, y1)); k = min(1, (hi - lo) / (x1 - x0), (hi - lo) / (y1 - y0)); k = max(k, LOOSE.get(name, 0))
    sh = lambda a, b: (max(lo, min(256 + (a - 256) * k, hi - (b - a) * k)) - a * k) if (b - a) * k <= hi - lo + 1 else 256 * (1 - k)
    return root(js, k * 100, (sh(x0, x1), sh(y0, y1))), k


# порядок в наборе: сначала слова (в Телеграме восемь эмодзи в ряд — «WINDROP SALE» ровно ряд), потом остальные старые, свои и иконки
ORDER = [*(n for n in old.E if n.startswith("logo")), *(n for n in old.E if n.startswith("sale")), *(n for n in old.E if n.startswith("d247")),
         *"rocket gift fire x100 timer win coin x2 gg okup izi diamond_angry diamond_star diamond_smile diamond_cry diamond_wink diamond moneybag case down left right up wheel_prizes wheel gem percent chest gift2 crown coin2 dollar rub".split(), *own.E,
         *("ic_" + n for n in "check warn info mail mail_ok mails sound mute cash wallet cart percent chart gold silver bronze diamond user users hand devil sparkle clock hourglass refresh gear settings pencil doc key".split())]
assert sorted(ORDER) == sorted(SRC), set(ORDER) ^ set(SRC)
ALL = {}; SCALE = {}
for n in ORDER: ALL[n], SCALE[n] = fit(n, SRC[n])


def export(out):
    """Файлы набора: 01-logo1.tgs … и set.json (имя, обычный эмодзи, слова для поиска)."""
    out = Path(out); out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.tgs")]; items = []
    for i, n in enumerate(ORDER, 1):
        f = f"{i:02d}-{n.removeprefix('ic_')}.tgs" if not n.startswith("ic_") else f"{i:02d}-icon-{n[3:]}.tgs"; (out / f).write_bytes(lot.pack(ALL[n])); e, *w = META[n].split(); items.append({"file": f, "name": n, "emoji": e, "keywords": ["windrop", *(k for k in w if k != "windrop")]})
    (out / "set.json").write_text(json.dumps(items, ensure_ascii=False, indent=0), "utf-8"); return items


if __name__ == "__main__":
    import sys
    print(len(export(sys.argv[1])), "эмодзи →", sys.argv[1]); print("ужаты под холст:", {n: round(float(k), 2) for n, k in SCALE.items() if k < .995})
