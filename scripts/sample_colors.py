#!/usr/bin/env python3
"""
GTA 风封面取色工具：对参考图关键区域聚类取中位色，输出 HEX 与 HSV。

用法：
    python sample_colors.py <图片路径>
    python sample_colors.py <图片路径> --regions regions.json

regions.json 格式（坐标为 0–1000 归一化，原点左上角）：
[
  {
    "name": "标题亮绿",
    "x0": 210, "y0": 380, "x1": 330, "y1": 450,
    "s_min": 0.35, "v_min": 0.45, "dominate": "green"
  },
  {
    "name": "标题白芯",
    "x0": 380, "y0": 380, "x1": 620, "y1": 450,
    "v_min": 0.72, "s_max": 0.28
  }
]

筛选字段（均可省略）：
    s_min / s_max  饱和度区间 0–1
    v_min / v_max  明度区间 0–1
    dominate       "green" 绿通道主导 | "warm" 暖色 r>=g>b | "red" 红通道主导 | "none" 不筛选
未提供 --regions 时使用下方 DEFAULT_REGIONS 基准样例。
"""

import argparse
import colorsys
import json
import sys
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    sys.exit("需要 Pillow：pip install Pillow")


DEFAULT_REGIONS = [
    {"name": "天空冷青", "x0": 430, "y0": 30, "x1": 580, "y1": 130},
    {"name": "建筑暗部", "x0": 90, "y0": 200, "x1": 180, "y1": 350},
    {"name": "标题亮绿", "x0": 210, "y0": 380, "x1": 330, "y1": 450,
     "s_min": 0.35, "v_min": 0.45, "dominate": "green"},
    {"name": "标题白芯", "x0": 380, "y0": 380, "x1": 620, "y1": 450,
     "v_min": 0.72, "s_max": 0.28},
    {"name": "标题橙黄", "x0": 560, "y0": 500, "x1": 900, "y1": 590,
     "s_min": 0.35, "v_min": 0.5, "dominate": "warm"},
    {"name": "药水/道具绿", "x0": 370, "y0": 130, "x1": 480, "y1": 230,
     "s_min": 0.4, "v_min": 0.6, "dominate": "green"},
    {"name": "血条红", "x0": 800, "y0": 915, "x1": 960, "y1": 945,
     "s_min": 0.4, "dominate": "red"},
    {"name": "血条绿", "x0": 800, "y0": 945, "x1": 960, "y1": 975,
     "s_min": 0.35, "dominate": "green"},
    {"name": "标题黑描边", "x0": 200, "y0": 375, "x1": 900, "y1": 595,
     "v_max": 0.22},
]


def hexof(r, g, b):
    return "#%02X%02X%02X" % (r, g, b)


def passes(r, g, b, rule):
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    if "s_min" in rule and s < rule["s_min"]:
        return False
    if "s_max" in rule and s > rule["s_max"]:
        return False
    if "v_min" in rule and v < rule["v_min"]:
        return False
    if "v_max" in rule and v > rule["v_max"]:
        return False
    dom = rule.get("dominate", "none")
    if dom == "green" and not (g >= r and g >= b):
        return False
    if dom == "warm" and not (r >= g > b):
        return False
    if dom == "red" and not (r > g and r > b):
        return False
    return True


def sample_region(img, region):
    W, H = img.size
    px = img.load()
    xa, xb = sorted((int(region["x0"] / 1000 * W), int(region["x1"] / 1000 * W)))
    ya, yb = sorted((int(region["y0"] / 1000 * H), int(region["y1"] / 1000 * H)))
    rs, gs, bs = [], [], []
    for y in range(ya, yb, 2):
        for x in range(xa, xb, 2):
            r, g, b = px[x, y]
            if passes(r, g, b, region):
                rs.append(r)
                gs.append(g)
                bs.append(b)
    if not rs:
        return None
    rs.sort()
    gs.sort()
    bs.sort()
    m = len(rs) // 2
    r, g, b = rs[m], gs[m], bs[m]
    hi = int(len(rs) * 0.8)
    r2, g2, b2 = rs[hi], gs[hi], bs[hi]
    h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    return {
        "name": region["name"],
        "n": len(rs),
        "hex": hexof(r, g, b),
        "hex_hi": hexof(r2, g2, b2),
        "hsv": (round(h * 360, 1), round(s * 100, 1), round(v * 100, 1)),
    }


def main():
    ap = argparse.ArgumentParser(description="封面关键区域聚类取色")
    ap.add_argument("image", help="参考图路径")
    ap.add_argument("--regions", help="区域定义 JSON 文件路径")
    args = ap.parse_args()

    img_path = Path(args.image)
    if not img_path.exists():
        sys.exit(f"图片不存在：{img_path}")

    if args.regions:
        regions = json.loads(Path(args.regions).read_text(encoding="utf-8"))
    else:
        regions = DEFAULT_REGIONS

    img = Image.open(img_path).convert("RGB")
    print(f"canvas {img.size[0]}x{img.size[1]}\n")

    for region in regions:
        result = sample_region(img, region)
        if result is None:
            print(f"{region['name']:18s} 无命中（调整筛选条件或区域范围）")
            continue
        h, s, v = result["hsv"]
        print(f"{result['name']:18s} n={result['n']:5d} "
              f"HEX={result['hex']} 亮部={result['hex_hi']} "
              f"HSV=({h},{s},{v})")


if __name__ == "__main__":
    main()
