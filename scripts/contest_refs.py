"""«🖼 Добавить баннер» (bot/contest.js, act "ref"): файл баннера на зелёном фоне → public/brands/windrop-contest/banner_<имя>.webm.
С этими файлами contest_banner.py сверяет ролики участников."""
import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import key2alpha  # noqa: E402
import tg  # noqa: E402

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "public/brands/windrop-contest")


def key(name: str, uid: str) -> str:
    """WinDrop_tiktok_banner_one.mp4 → one; у остальных — латиница из имени или номер файла."""
    m = re.search(r"banner_([a-z0-9]+)\.\w+$", name or "", re.I)
    return (m[1] if m else re.sub(r"[^a-z0-9]", "", (uid or "new").lower())[:12]).lower()


def main(p: dict):
    k = key(p.get("name"), p.get("uid"))
    try:
        with tempfile.TemporaryDirectory() as d:
            src, mid = os.path.join(d, "b.mp4"), os.path.join(d, "b.webm")
            tg.download(p["file_id"], src)
            dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True, check=True).stdout)
            if not 2 < dur < 15:
                raise ValueError(f"длина {dur:.0f} с, а баннер идёт 5–8 секунд")
            key2alpha.main(src, mid, 30)
            os.makedirs(OUT, exist_ok=True)
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-c:v", "libvpx-vp9", "-i", mid, "-vf", "scale=994:-2,fps=30,format=yuva420p", "-c:v", "libvpx-vp9", "-crf", "38", "-b:v", "0", "-row-mt", "1",
                            "-c:a", "libopus", "-b:a", "96k", os.path.join(OUT, f"banner_{k}.webm")], check=True)
    except Exception as e:  # noqa: BLE001
        tg.edit_text(p["chat_id"], p["ack_id"], f"❌ Баннер не добавил: {tg.esc(e) if isinstance(e, ValueError) else 'не смог разобрать файл'}. Нужен исходник на зелёном фоне, до 20 МБ.")
        raise
    print("готов", k)


if __name__ == "__main__":
    ev = json.load(open(sys.argv[1], encoding="utf-8"))["client_payload"]
    if len(sys.argv) > 2:
        tg.edit_text(ev["chat_id"], ev["ack_id"], f"🖼 Баннер «{tg.esc(ev.get('name') or 'без имени')}» добавлен. Дальше проверяю ролики и с ним.")
    else:
        main(ev)
