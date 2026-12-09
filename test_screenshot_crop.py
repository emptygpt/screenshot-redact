#!/usr/bin/env python3
"""20261207-034 · 后台截图裁切工具 · 6 例盲跑验证（测试先行）。

读取 samples_manifest.json 里定死的「该留/该遮」框，逐例以子进程跑
screenshot_crop.py，再逐像素核对：
  1) 保留区内像素与原图完全一致（数字 100% 可读，无损）；
  2) 保留区外（除采集日期戳外）全部为纯色 fill（敏感字段 0 处漏出）；
  3) 每个敏感框与保留区不相交，且框内像素全为 fill（0 处漏出）；
  4) 日期戳位置确有文字画出（非纯色）。
最后把 6 例输入/输出拼成 overview.png 供人眼复核。
"""
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
TOOL = HERE / "screenshot_crop.py"
MANIFEST = json.loads((HERE / "samples_manifest.json").read_text(encoding="utf-8"))
FILL = "#1e1e1e"


def load_rgb(path):
    return np.asarray(Image.open(path).convert("RGB"))


def mask_from_rects(shape, rects):
    h, w = shape[:2]
    m = np.zeros((h, w), dtype=bool)
    for (x, y, rw, rh) in rects:
        x0, y0 = int(x), int(y)
        x1, y1 = x0 + int(rw), y0 + int(rh)
        m[y0:y1, x0:x1] = True
    return m


def pixels_differ_from_fill(img, m, fill):
    """返回 mask 内像素与 fill 不同的数量。"""
    region = img[m]
    if region.size == 0:
        return 0
    return int(np.count_nonzero(np.any(region != np.asarray(fill, dtype=np.uint8), axis=1)))


def run_one(sm):
    inp = HERE / sm["input"]
    out = HERE / "samples" / f"out_{sm['id']}.png"
    meta = HERE / "samples" / f"out_{sm['id']}.json"
    keeps = [f"{x},{y},{w},{h}" for (x, y, w, h) in sm["keep"]]
    argv = [str(TOOL), str(inp), "--out", str(out), "--fill", FILL, "--meta", str(meta),
            "--date", "2026-12-07"]
    for k in keeps:
        argv += ["--keep", k]
    proc = subprocess.run([sys.executable] + argv, capture_output=True, text=True)
    if proc.returncode != 0:
        return {"id": sm["id"], "ok": False, "msg": f"工具退出码 {proc.returncode}: {proc.stderr.strip()}"}

    orig = load_rgb(inp)
    got = load_rgb(out)
    meta_json = json.loads((meta).read_text(encoding="utf-8"))
    fill = tuple(int(meta_json["fill"][i:i + 2], 16) for i in (1, 3, 5))

    if got.shape != orig.shape:
        return {"id": sm["id"], "ok": False,
                "msg": f"尺寸不符 {got.shape} vs {orig.shape}"}

    keep_mask = mask_from_rects(orig.shape, sm["keep"])
    stamp_mask = mask_from_rects(orig.shape, [meta_json["stamp_bbox"]])
    outside = ~(keep_mask | stamp_mask)

    # 1) 保留区像素一致
    keep_diff = int(np.count_nonzero(
        np.any(got[keep_mask] != orig[keep_mask], axis=1))) if keep_mask.any() else 0
    # 2) 保留区外（除日期戳）纯色
    leak_outside = pixels_differ_from_fill(got, outside, fill)
    # 3) 每个敏感框：不与保留区相交，且框内纯色
    sens_bad = []
    for s in sm["sensitive"]:
        r = s["rect"]
        overlap = any(
            not (x + w <= r[0] or r[0] + r[2] <= x or y + h <= r[1] or r[1] + r[3] <= y)
            for (x, y, w, h) in sm["keep"]
        )
        sens_mask = mask_from_rects(orig.shape, [r])
        leak = pixels_differ_from_fill(got, sens_mask, fill)
        if overlap or leak != 0:
            sens_bad.append(f"{s['label']}(overlap={overlap},leak={leak})")
    # 4) 日期戳确有文字
    stamp_px = pixels_differ_from_fill(got, stamp_mask, fill)

    ok = (keep_diff == 0 and leak_outside == 0 and not sens_bad and stamp_px > 20)
    return {
        "id": sm["id"], "ok": ok,
        "keep_diff": keep_diff, "leak_outside": leak_outside,
        "sens_bad": sens_bad, "stamp_px": stamp_px,
        "out": str(out.relative_to(HERE)),
    }


def make_overview():
    """把 6 例输入/输出拼成一张 2 列网格，供人眼复核数字可读性。"""
    ids = [sm["id"] for sm in MANIFEST["samples"]]
    cells = []
    for sm in MANIFEST["samples"]:
        cells.append((HERE / sm["input"], f"{sm['id']} 输入"))
        cells.append((HERE / "samples" / f"out_{sm['id']}.png", f"{sm['id']} 输出"))
    W, H = 900, 600
    thumb_w, thumb_h = 450, 300
    cols, rows = 2, len(ids) * 2 // 2  # 每个样例占一行两格
    sheet = Image.new("RGB", (cols * thumb_w, rows * thumb_h), (255, 255, 255))
    from PIL import ImageDraw, ImageFont
    d = ImageDraw.Draw(sheet)
    fnt = ImageFont.truetype("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 20)
    for idx, (p, label) in enumerate(cells):
        im = Image.open(p).convert("RGB").resize((thumb_w, thumb_h))
        c = idx % 2
        r = idx // 2
        sheet.paste(im, (c * thumb_w, r * thumb_h))
        d.text((c * thumb_w + 10, r * thumb_h + 8), label, font=fnt, fill=(255, 0, 0))
    ov = HERE / "samples" / "overview.png"
    sheet.save(ov)
    return str(ov.relative_to(HERE))


def main():
    passed = 0
    print(f"{'例':<4} {'保留区像素一致':<14} {'区外纯色漏出':<12} {'敏感框问题':<28} {'日期戳像素':<10} 判定")
    for sm in MANIFEST["samples"]:
        r = run_one(sm)
        if r["ok"]:
            passed += 1
            print(f"{r['id']:<4} {r['keep_diff']:<14} {r['leak_outside']:<12} "
                  f"{'无':<28} {r['stamp_px']:<10} ✅")
        else:
            print(f"{r['id']:<4} {str(r):<10} ❌ {r.get('msg','')}")
    ov = make_overview()
    print(f"\n结果: {passed}/6 相符")
    print(f"OVERVIEW={ov}")
    return 0 if passed == 6 else 1


if __name__ == "__main__":
    sys.exit(main())
