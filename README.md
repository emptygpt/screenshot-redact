# 截图打码工具

把一张合成或真实的后台截图处理成可公开的证据片段：只保留你指定的矩形区域，其余区域铺成纯色，并在角落印上采集日期。工具不会自动判断哪些内容敏感，真实后台图必须人工复核。

## 安装

需要 Python 3.9 或更高版本。

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -r requirements.txt
```

## 用法

```bash
python3 screenshot_crop.py 输入.png \
    --keep 57,147,197,44 \
    --keep 57,227,217,45 \
    --out 输出.png \
    --date 2026-12-07 \
    --fill 1e1e1e \
    --stamp-corner BR \
    --meta 输出.json
```

命令里的 `输入.png`、`输出.png` 是占位名，换成你自己的文件；想先试一遍，可以把 `输入.png` 换成 `samples/01.png`。

`--keep` 可以重复使用，格式是 `X,Y,W,H`：`X,Y` 是矩形左上角的像素坐标，`W,H` 是宽和高。用图片编辑器查看图片尺寸和鼠标位置即可量坐标；坐标原点在图片左上角，向右为 X，向下为 Y。矩形的右边界和下边界分别是 `X+W`、`Y+H`。框只应覆盖准备公开的内容，框外所有原图像素都会被覆盖。

参数说明：

- `--out` 指定输出 PNG。
- `--date` 指定采集日期；不传时使用 America/Chicago 当天日期。
- `--fill` 指定遮盖颜色，格式为六位十六进制颜色，可带或不带 `#`。
- `--stamp-corner` 选择 `TL`、`TR`、`BL` 或 `BR` 印日期。
- `--meta` 可选，写出尺寸、遮盖颜色、保留框和日期戳位置。

## 跑测试

安装依赖后，在仓库根目录运行：

```bash
python3 test_screenshot_crop.py
```

测试会处理 `samples/01.png` 到 `samples/06.png`，检查保留区像素、遮盖区纯色、敏感框和日期戳，并生成 `samples/overview.png` 供人工查看。

## 局限

保留框由人手指定，真实后台图必须逐张逐区域人工复核，不能把测试通过当成隐私保证。导出的 PNG 和元数据可能包含文件或图片信息，发布前要自己检查导出的元数据。
