#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把分阶段的 Markdown 渲染成 Roadmap 路线图 SVG（零依赖，纯标准库）。

输入格式：
    # 路线图标题
    ## 阶段一：打地基 | 0-1个月
    - 知识点 A
    - 知识点 B
    ## 阶段二：上手实操 | 1-3个月
    - 知识点 C

"|" 后面是可选的副标题（周期/目标），没有也行。
知识点行可用 `!` 开头标记为重点（会加粗高亮）。

用法：
    python3 roadmap_svg.py 路线.md -o roadmap.svg [--per-row 4] [--theme light|dark]
"""
import argparse
import html
import re
import sys
import unicodedata

FONT = "PingFang SC, Hiragino Sans GB, Heiti SC, Microsoft YaHei, sans-serif"
PALETTE = ["#2F6FED", "#00A28A", "#E8710A", "#B045D6", "#D93F5C", "#0E8FBF", "#6B8E23", "#8A6D3B"]
THEMES = {
    "light": dict(bg="#FFFFFF", card="#FFFFFF", border="#E3E7EE", text="#374151",
                  title="#111827", muted="#8A94A6", shadow="0.10"),
    "dark":  dict(bg="#12151A", card="#1B1F27", border="#2C3340", text="#D2D6DC",
                  title="#F3F4F6", muted="#7A8496", shadow="0.35"),
}

CARD_W, PAD, GAP_X, GAP_Y = 268, 18, 54, 46
FS_T, FS_S, FS_B = 16, 12, 13.5


def char_w(ch):
    return 1.0 if unicodedata.east_asian_width(ch) in ("W", "F") else 0.55


def text_w(s, size):
    return sum(char_w(c) for c in s) * size


def wrap(s, size, max_px):
    lines, cur, cur_w = [], "", 0.0
    for ch in s:
        w = char_w(ch) * size
        if cur_w + w > max_px and cur:
            lines.append(cur)
            cur, cur_w = "", 0.0
        cur += ch
        cur_w += w
    if cur:
        lines.append(cur)
    return lines or [""]


def parse(md):
    title, stages = "知识 Roadmap", []
    for raw in md.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        m = re.match(r"^#\s+(.*)$", line)
        if m:
            title = m.group(1).strip()
            continue
        m = re.match(r"^#{2,3}\s+(.*)$", line)
        if m:
            t = re.sub(r"\*\*(.+?)\*\*", r"\1", m.group(1)).strip()
            head, _, sub = t.partition("|")
            stages.append(dict(title=head.strip(), sub=sub.strip(), items=[]))
            continue
        m = re.match(r"^[-*+]\s+(.*)$", line)
        if m and stages:
            it = re.sub(r"\*\*(.+?)\*\*", r"\1", m.group(1)).strip()
            key = it.startswith("!")
            stages[-1]["items"].append((it.lstrip("!").strip(), key))
    return title, stages


def esc(s):
    return html.escape(s, quote=False)


def render(title, stages, per_row=0, theme="light"):
    th = THEMES[theme]
    n = len(stages)
    if per_row <= 0:
        per_row = n if n <= 4 else min(4, max(3, (n + 1) // 2))
    inner = CARD_W - PAD * 2

    for s in stages:
        s["tl"] = wrap(s["title"], FS_T, inner - 34)
        s["il"] = [(wrap(t, FS_B, inner - 16), k) for t, k in s["items"]]
        h = PAD + len(s["tl"]) * FS_T * 1.4 + (FS_S * 1.7 if s["sub"] else 0) + 14
        for lines, _ in s["il"]:
            h += len(lines) * FS_B * 1.45 + 9
        s["h"] = h + PAD - 9

    rows = [stages[i:i + per_row] for i in range(0, n, per_row)]
    row_h = [max(s["h"] for s in r) for r in rows]
    W = per_row * CARD_W + (per_row - 1) * GAP_X + 80
    top = 96 if title else 40
    H = top + sum(row_h) + GAP_Y * (len(rows) - 1) + 44

    o = [f'<rect width="{W}" height="{H:.0f}" fill="{th["bg"]}"/>']
    o.append('<defs><marker id="ar" markerWidth="9" markerHeight="9" refX="7" refY="3.2" orient="auto">'
             f'<path d="M0,0 L7,3.2 L0,6.4 z" fill="{th["muted"]}"/></marker>'
             f'<filter id="sh" x="-20%" y="-20%" width="140%" height="150%">'
             f'<feDropShadow dx="0" dy="2" stdDeviation="4" flood-color="#0B1220" flood-opacity="{th["shadow"]}"/>'
             '</filter></defs>')
    if title:
        o.append(f'<text x="40" y="56" font-size="27" font-weight="700" fill="{th["title"]}">{esc(title)}</text>')
        o.append(f'<rect x="40" y="70" width="56" height="4" rx="2" fill="{PALETTE[0]}"/>')

    idx, y = 0, top
    for r, row in enumerate(rows):
        for c, s in enumerate(row):
            col = PALETTE[idx % len(PALETTE)]
            x = 40 + c * (CARD_W + GAP_X)
            h = row_h[r]
            o.append(f'<rect x="{x}" y="{y:.0f}" width="{CARD_W}" height="{h:.0f}" rx="12" fill="{th["card"]}" '
                     f'stroke="{th["border"]}" stroke-width="1" filter="url(#sh)"/>')
            o.append(f'<path d="M{x},{y + 12:.0f} a12,12 0 0 1 12,-12 h{CARD_W - 24} a12,12 0 0 1 12,12 v4 h-{CARD_W} z" fill="{col}"/>')
            o.append(f'<circle cx="{x + PAD + 11}" cy="{y + PAD + 12:.0f}" r="12.5" fill="{col}"/>')
            o.append(f'<text x="{x + PAD + 11}" y="{y + PAD + 16.5:.0f}" font-size="13" font-weight="700" '
                     f'fill="#FFFFFF" text-anchor="middle">{idx + 1}</text>')
            ty = y + PAD + FS_T
            for i, ln in enumerate(s["tl"]):
                o.append(f'<text x="{x + PAD + 32}" y="{ty + i * FS_T * 1.4:.1f}" font-size="{FS_T}" '
                         f'font-weight="700" fill="{th["title"]}">{esc(ln)}</text>')
            ty += (len(s["tl"]) - 1) * FS_T * 1.4
            if s["sub"]:
                ty += FS_S * 1.7
                o.append(f'<text x="{x + PAD + 32}" y="{ty:.1f}" font-size="{FS_S}" fill="{th["muted"]}">{esc(s["sub"])}</text>')
            ty += 20
            for lines, key in s["il"]:
                o.append(f'<circle cx="{x + PAD + 4}" cy="{ty - FS_B * 0.32:.1f}" r="3" fill="{col}" '
                         f'opacity="{1 if key else 0.5}"/>')
                for i, ln in enumerate(lines):
                    o.append(f'<text x="{x + PAD + 15}" y="{ty + i * FS_B * 1.45:.1f}" font-size="{FS_B}" '
                             f'font-weight="{"600" if key else "400"}" '
                             f'fill="{col if key else th["text"]}">{esc(ln)}</text>')
                ty += len(lines) * FS_B * 1.45 + 9
            if c < len(row) - 1:
                x1, x2 = x + CARD_W + 10, x + CARD_W + GAP_X - 8
                o.append(f'<line x1="{x1}" y1="{y + 34:.0f}" x2="{x2}" y2="{y + 34:.0f}" stroke="{th["muted"]}" '
                         f'stroke-width="1.8" marker-end="url(#ar)"/>')
            idx += 1
        if r < len(rows) - 1:
            ye, ys = y + row_h[r], y + row_h[r] + GAP_Y
            xe = 40 + (len(row) - 1) * (CARD_W + GAP_X) + CARD_W / 2
            o.append(f'<path d="M{xe:.0f},{ye + 6:.0f} C{xe:.0f},{ye + GAP_Y * 0.75:.0f} '
                     f'{40 + CARD_W / 2:.0f},{ye + GAP_Y * 0.25:.0f} {40 + CARD_W / 2:.0f},{ys - 6:.0f}" '
                     f'fill="none" stroke="{th["muted"]}" stroke-width="1.8" stroke-dasharray="5 4" marker-end="url(#ar)"/>')
        y += row_h[r] + GAP_Y

    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H:.0f}" '
            f'viewBox="0 0 {W} {H:.0f}" font-family="{FONT}">' + "".join(o) + "</svg>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--per-row", type=int, default=0)
    ap.add_argument("--theme", choices=["light", "dark"], default="light")
    a = ap.parse_args()
    with open(a.input, encoding="utf-8") as f:
        title, stages = parse(f.read())
    if not stages:
        sys.exit("解析失败：没找到 ## 阶段标题")
    with open(a.output, "w", encoding="utf-8") as f:
        f.write(render(title, stages, a.per_row, a.theme))
    print(f"✅ SVG 已生成：{a.output}")


if __name__ == "__main__":
    main()
