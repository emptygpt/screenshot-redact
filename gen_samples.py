#!/usr/bin/env python3
"""20261207-034 · 生成 6 张合成后台截图（假昵称/ID/手机号）与 manifest.json。

测试先行：本脚本先于 screenshot_crop.py 写好，输入与「该留/该遮」框在此定死。
只用合成数据，不读任何真实后台截图。
"""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE / "samples"
OUT.mkdir(exist_ok=True)

W, H = 900, 600
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def font(size):
    return ImageFont.truetype(FONT, size)


def rbox(draw, xy, text, size):
    """返回文本在 anchor='lt' 下的精确 bbox（含 3px 外扩）为 [x,y,w,h]。"""
    f = font(size)
    l, t, r, b = draw.textbbox(xy, text, font=f, anchor="lt")
    pad = 3
    x = max(0, l - pad)
    y = max(0, t - pad)
    w = min(W - x, (r - l) + 2 * pad)
    h = min(H - y, (b - t) + 2 * pad)
    return [x, y, w, h]


BG = (245, 245, 247)
CARD = (255, 255, 255)
DARK = (25, 25, 30)
GRAY = (125, 125, 138)
BLUE = (22, 90, 180)


def new_canvas():
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 20, W - 20, H - 20], radius=14, fill=CARD)
    return im, d


def draw_avatar(d, x, y, size, color, letter, sens):
    d.rounded_rectangle([x, y, x + size, y + size], radius=8, fill=color)
    d.text((x + size // 2, y + size // 2), letter, font=font(size // 2),
           fill=(255, 255, 255), anchor="mm")
    sens.append({"label": "头像", "rect": [x, y, size, size]})


def draw_field(d, xy, text, size, fill, sens, label):
    d.text(xy, text, font=font(size), fill=fill, anchor="lt")
    sens.append({"label": label, "rect": rbox(d, xy, text, size)})


def draw_keep(d, xy, text, size, keeps, fill=DARK):
    d.text(xy, text, font=font(size), fill=fill, anchor="lt")
    keeps.append(rbox(d, xy, text, size))


def save(sid, im):
    p = OUT / f"{sid}.png"
    im.save(p)
    return str(p.relative_to(HERE))


manifest = []

# ---- 例 1：公众号后台·关注数 ----
im, d = new_canvas()
sens, keep = [], []
draw_avatar(d, 40, 36, 48, (200, 70, 70), "甲", sens)
draw_field(d, (110, 36), "测试昵称甲", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "gh_test12345", 20, GRAY, sens, "ID")
draw_field(d, (660, 36), "13800138000", 22, GRAY, sens, "手机号")
draw_keep(d, (60, 150), "累计关注 5", 40, keep)
draw_field(d, (650, 170), "本月新增 3", 26, GRAY, sens, "侧栏数字")
draw_field(d, (60, 500), "2026-12-07 12:00 后台取数", 20, GRAY, sens, "原始时间")
save("01", im)
manifest.append({"id": "01", "input": "samples/01.png",
                 "keep": keep, "sensitive": sens, "note": "公众号关注数"})

# ---- 例 2：收入详情·结算 ----
im, d = new_canvas()
sens, keep = [], []
draw_avatar(d, 40, 36, 48, (70, 140, 200), "乙", sens)
draw_field(d, (110, 36), "乙同学", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "uid_990022", 20, GRAY, sens, "ID")
draw_field(d, (650, 36), "13912345678", 22, GRAY, sens, "手机号")
draw_keep(d, (60, 150), "结算收入 ¥45.67", 40, keep)
draw_field(d, (650, 170), "待结算 ¥12.00", 26, GRAY, sens, "待结算")
save("02", im)
manifest.append({"id": "02", "input": "samples/02.png",
                 "keep": keep, "sensitive": sens, "note": "结算收入"})

# ---- 例 3：手机号贴顶部 ----
im, d = new_canvas()
sens, keep = [], []
draw_field(d, (560, 24), "13755556666", 28, DARK, sens, "手机号")
draw_avatar(d, 40, 36, 48, (90, 170, 90), "丙", sens)
draw_field(d, (110, 36), "丙丙", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "oid_777888", 20, GRAY, sens, "ID")
draw_keep(d, (60, 150), "今日阅读 9", 40, keep)
draw_field(d, (650, 170), "新增 1", 26, GRAY, sens, "侧栏数字")
save("03", im)
manifest.append({"id": "03", "input": "samples/03.png",
                 "keep": keep, "sensitive": sens, "note": "手机号贴顶部"})

# ---- 例 4：仅保留纯数字（窄条）----
im, d = new_canvas()
sens, keep = [], []
draw_avatar(d, 40, 36, 48, (180, 120, 60), "丁", sens)
draw_field(d, (110, 36), "丁", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "id_111222", 20, GRAY, sens, "ID")
draw_field(d, (650, 36), "13600000000", 22, GRAY, sens, "手机号")
draw_field(d, (60, 150), "阅读", 30, GRAY, sens, "标签")
draw_keep(d, (140, 150), "128", 40, keep)
save("04", im)
manifest.append({"id": "04", "input": "samples/04.png",
                 "keep": keep, "sensitive": sens, "note": "只留数字 128"})

# ---- 例 5：双保留区 ----
im, d = new_canvas()
sens, keep = [], []
draw_avatar(d, 40, 36, 48, (150, 90, 180), "戊", sens)
draw_field(d, (110, 36), "戊", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "gh_wu_000", 20, GRAY, sens, "ID")
draw_field(d, (650, 36), "15000001111", 22, GRAY, sens, "手机号")
draw_keep(d, (60, 150), "阅读 9", 40, keep)
draw_keep(d, (60, 230), "收入 ¥45.67", 40, keep)
draw_field(d, (650, 170), "转发 2", 26, GRAY, sens, "侧栏数字")
save("05", im)
manifest.append({"id": "05", "input": "samples/05.png",
                 "keep": keep, "sensitive": sens, "note": "两个保留框"})

# ---- 例 6：密集数字，只留净增 ----
im, d = new_canvas()
sens, keep = [], []
draw_avatar(d, 40, 36, 48, (90, 90, 190), "己", sens)
draw_field(d, (110, 36), "己", 24, DARK, sens, "昵称")
draw_field(d, (110, 72), "oid_333444", 20, GRAY, sens, "ID")
draw_field(d, (650, 36), "13122223333", 22, GRAY, sens, "手机号")
draw_keep(d, (60, 150), "净增 2", 40, keep)
draw_field(d, (650, 170), "订单 18", 26, GRAY, sens, "订单数")
draw_field(d, (650, 220), "退款 1", 26, GRAY, sens, "退款数")
draw_field(d, (60, 230), "累计 ¥3,210.00", 30, GRAY, sens, "累计收入")
save("06", im)
manifest.append({"id": "06", "input": "samples/06.png",
                 "keep": keep, "sensitive": sens, "note": "密集数字只留净增"})

with open(HERE / "samples_manifest.json", "w", encoding="utf-8") as f:
    json.dump({"width": W, "height": H, "samples": manifest}, f, ensure_ascii=False, indent=2)

print(f"生成 6 张合成截图到 {OUT}")
print("manifest -> samples_manifest.json")
for m in manifest:
    print(m["id"], m["input"], "keep", m["keep"], "sensitive", len(m["sensitive"]))
