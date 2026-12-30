"""Большие стикеры: файлы 01-hi.tgs … и set.json. python3 pack_big.py assets/stickers"""
import json, sys
from pathlib import Path
import big, lot
META = dict(hi="👋 привет", izi="😎 изи легко", thanks="❤️ спасибо от души", top="👍 топ класс", wait="⏳ ждём", cry="😭 не фарт", angry="😡 где дроп", shock="😱 что шок", sleep="😴 спать", go="🚀 погнали", okup="🤑 окуп деньги", raffle="🎟 розыгрыш билет", zanos="🎰 занос слот", drop="🔥 дроп кейс", pay="💸 выплата", views="📈 залетело просмотры")
assert list(META) == list(big.E), set(META) ^ set(big.E)


def export(out):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob("*.tgs")]; items = []
    for i, (n, js) in enumerate(big.E.items(), 1):
        f = f"{i:02d}-{n}.tgs"; (out / f).write_bytes(lot.pack(js)); e, *w = META[n].split(); items.append({"file": f, "name": n, "emoji": e, "keywords": ["windrop", *w]})
    (out / "set.json").write_text(json.dumps(items, ensure_ascii=False, indent=0), "utf-8"); return items


if __name__ == "__main__": print(len(export(sys.argv[1])), "стикеров →", sys.argv[1])
