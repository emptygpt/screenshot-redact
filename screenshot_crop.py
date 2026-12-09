#!/usr/bin/env python3
"""本机「后台截图 → 可公开证据片段」工具。

输入一张后台截图和要保留的区域（keep 矩形），输出一张 PNG：
  - 只保留 keep 矩形内的原图像素（PNG 无损，不重采样、不重新压缩为有损）；
  - 其余全部铺成纯色，遮住账号名、头像、ID、手机号等敏感字段；
  - 在指定角印「采集日期 YYYY-MM-DD」。

用法：
    python3 screenshot_crop.py <input.png> \
        --keep X,Y,W,H [--keep X,Y,W,H ...] \
        --out out.png \
        [--date YYYY-MM-DD] [--fill RRGGBB] \
        [--stamp-corner TL|TR|BL|BR] [--meta out.json]

说明：
  - 保留区用坐标参数传入（左上角 x,y 与宽高 w,h，像素坐标，可多次 --keep）。
  - OCR 只作提示不作判定，本工具不内置 OCR；如需提示可另接 tesseract，不参与导出判定。
  - 日期默认取 America/Chicago 当天，可 --date 显式指定采集日期。

退出码：0 成功；2 参数错误；3 无有效保留区（仍会输出全遮图，但提示）。
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

TZ = "America/Chicago"
STAMP_TEXT = "采集日期 {date}"

# 字体优先级：CJK 优先（日期戳含中文），其次 DejaVu，最后 PIL 内置位图字体。
FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
]


def load_font(size):
    for p in FONT_CANDIDATES:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                continue
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def parse_hex_color(s):
    s = (s or "").strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"颜色需为 6 位十六进制 RRGGBB，得到：{s!r}")
    try:
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError:
        raise ValueError(f"颜色需为 6 位十六进制 RRGGBB，得到：{s!r}")


def parse_keep(s):
    parts = [p.strip() for p in s.split(",")]
    if len(parts) != 4:
        raise ValueError(f"--keep 需为 X,Y,W,H，得到：{s!r}")
    try:
        vals = [int(p) for p in parts]
    except ValueError:
        raise ValueError(f"--keep 的四个值需为整数，得到：{s!r}")
    x, y, w, h = vals
    if w <= 0 or h <= 0:
        raise ValueError(f"--keep 的宽高需为正数，得到：{s!r}")
    return (x, y, w, h)


def parse_date(s):
    try:
        d = datetime.strptime(s, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"--date 需为 YYYY-MM-DD，得到：{s!r}")
    return d


def today_chicago():
    try:
        return datetime.now(ZoneInfo(TZ)).date()
    except Exception:
        return datetime.now().date()


def luminance(rgb):
    r, g, b = rgb
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def clip_rect(rect, w, h):
    x, y, rw, rh = rect
    x2 = min(w, max(0, x + rw))
    y2 = min(h, max(0, y + rh))
    x = max(0, min(w, x))
    y = max(0, min(h, y))
    return (x, y, x2 - x, y2 - y)


def stamp_bbox(img_w, img_h, text, fnt, corner, margin=14):
    l, t, r, b = fnt.getbbox(text)
    tw, th = r - l, b - t
    if corner == "TL":
        x, y = margin, margin
    elif corner == "TR":
        x, y = img_w - tw - margin, margin
    elif corner == "BL":
        x, y = margin, img_h - th - margin
    else:  # BR
        x, y = img_w - tw - margin, img_h - th - margin
    # 补足 anchor 偏移量，保证整行文字落在框内
    x -= l
    y -= t
    return [x, y, tw, th]


def rect_overlap(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def process(input_path, keep_rects, out_path, date=None, fill="#1e1e1e",
            stamp_corner="BR", meta_path=None):
    im = Image.open(input_path).convert("RGB")
    W, H = im.size
    fill_rgb = parse_hex_color(fill)

    keeps = []
    for rect in keep_rects:
        c = clip_rect(rect, W, H)
        if c[2] <= 0 or c[3] <= 0:
            print(f"[warn] keep 框 {rect} 在画面外或面积为零，已忽略", file=sys.stderr)
            continue
        keeps.append(c)

    if not keeps:
        print("[warn] 没有任何有效 keep 框，输出为全遮图", file=sys.stderr)

    # 1) 全图铺纯色；2) 只把 keep 区域的原图贴回（无损像素）。
    out = Image.new("RGB", (W, H), fill_rgb)
    for (x, y, w, h) in keeps:
        out.paste(im.crop((x, y, x + w, y + h)), (x, y))

    # 3) 角上印采集日期。
    date_str = (date or today_chicago()).isoformat()
    text = STAMP_TEXT.format(date=date_str)
    fnt = load_font(26)
    text_rgb = (255, 255, 255) if luminance(fill_rgb) < 128 else (0, 0, 0)
    sbox = stamp_bbox(W, H, text, fnt, stamp_corner)

    d = ImageDraw.Draw(out)
    # 若日期戳与保留区重叠，仅告警不移动，避免静默改动保留内容。
    for (x, y, w, h) in keeps:
        if rect_overlap(sbox, (x, y, w, h)):
            print("[warn] 日期戳与保留区重叠，可能压住保留数字", file=sys.stderr)
    d.text((sbox[0], sbox[1]), text, font=fnt, fill=text_rgb, anchor="lt")

    out.save(out_path, "PNG")

    meta = {
        "width": W, "height": H,
        "fill": "#{:02x}{:02x}{:02x}".format(*fill_rgb),
        "date": date_str,
        "stamp_corner": stamp_corner,
        "stamp_text": text,
        "stamp_bbox": [int(v) for v in sbox],
        "keep": [[int(v) for v in k] for k in keeps],
    }
    if meta_path:
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)
    return meta


def main(argv=None):
    ap = argparse.ArgumentParser(
        prog="screenshot_crop.py",
        description="把后台截图裁成只含保留区、其余纯色遮罩并印采集日期的可公开 PNG。",
    )
    ap.add_argument("input", help="输入截图路径")
    ap.add_argument("--keep", action="append", required=True,
                    help="保留区 X,Y,W,H（可多次给出）")
    ap.add_argument("--out", required=True, help="输出 PNG 路径")
    ap.add_argument("--date", help="采集日期 YYYY-MM-DD，默认 America/Chicago 当天")
    ap.add_argument("--fill", default="#1e1e1e", help="遮罩纯色 RRGGBB（默认 #1e1e1e）")
    ap.add_argument("--stamp-corner", default="BR", choices=["TL", "TR", "BL", "BR"],
                    help="日期戳所在角（默认 BR）")
    ap.add_argument("--meta", help="可选：输出元信息 JSON 路径")
    args = ap.parse_args(argv)

    try:
        keeps = [parse_keep(k) for k in args.keep]
        fill = parse_hex_color(args.fill)
        date = parse_date(args.date) if args.date else None
    except ValueError as e:
        print(f"参数错误: {e}", file=sys.stderr)
        return 2

    try:
        meta = process(args.input, keeps, args.out, date=date, fill=args.fill,
                       stamp_corner=args.stamp_corner, meta_path=args.meta)
    except FileNotFoundError as e:
        print(f"找不到文件: {e.filename or args.input}（README 里的 输入.png 是占位名，请换成你的截图路径）",
              file=sys.stderr)
        return 2

    print(f"OUT: {args.out}")
    print(f"SIZE: {meta['width']}x{meta['height']}")
    print(f"FILL: {meta['fill']}")
    print(f"KEEP: {meta['keep']}")
    print(f"STAMP: {meta['stamp_text']} @ {meta['stamp_corner']} bbox={meta['stamp_bbox']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
