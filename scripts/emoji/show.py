"""Проверка и просмотр: python3 show.py имя… | all"""
import json, math, sys
from PIL import Image, ImageDraw
from rlottie_python import LottieAnimation
import lot


def frames(js, idx, size=160):
    a = LottieAnimation.from_data(json.dumps(js)); return [a.render_pillow_frame(frame_num=i, width=size, height=size).convert("RGBA") for i in idx]


def sheet(items, out, k=5, size=150, cols=2, old=None, bg=(44, 44, 54)):
    rows = -(-len(items) // cols); W = (k + (1 if old else 0)) * size + 16; im = Image.new("RGB", (cols * W, rows * (size + 16)), bg); d = ImageDraw.Draw(im)
    for n, (name, js) in enumerate(items):
        x0, y0 = n % cols * W, n // cols * (size + 16)
        if old and old.get(name): o = Image.open(old[name]).convert("RGBA").resize((size, size), Image.BICUBIC); im.paste(o, (x0, y0 + 15), o); x0 += size
        for j, f in enumerate(frames(js, [int(j * js["op"] / k) for j in range(k)], size)): im.paste(f, (x0 + j * size, y0 + 15), f)
        kb = len(lot.pack(js)) / 1024; d.text((n % cols * W + 4, y0 + 1), f"{name} {kb:.1f}KB {js['op'] / 60:.1f}s" + (" !!!" if kb > 63 or js["op"] > 180 else ""), fill="white")
    im.save(out)
