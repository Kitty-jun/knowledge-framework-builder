#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 Markdown 层级大纲渲染成思维导图 SVG（零依赖，纯标准库）。

输入格式（skill 阶段 4 产出的 01_思维导图层级大纲.md 即可直接用）：
    # 中心主题
    ## 一级模块
    ### 二级分支
    - 底层知识点
      - 更深一层（按缩进继续）

用法：
    python3 mindmap_svg.py 大纲.md -o 脑图.svg [--layout both|lr] [--theme light|dark]
"""
import argparse
import html
import re
import sys
import unicodedata

FONT = "PingFang SC, Hiragino Sans GB, Heiti SC, Microsoft YaHei, sans-serif"

PALETTE = [
    ("#2F6FED", "#EAF1FE"), ("#00A28A", "#E4F6F2"), ("#E8710A", "#FDF0E3"),
    ("#B045D6", "#F5EAFB"), ("#D93F5C", "#FCEAEE"), ("#0E8FBF", "#E5F4FA"),
    ("#6B8E23", "#F0F5E4"), ("#8A6D3B", "#F6F0E6"),
]

THEMES = {
    "light": dict(bg="#FFFFFF", root_fill="#1F2937", root_text="#FFFFFF",
                  leaf_text="#374151", line="#C9CFD8", title="#111827"),
    "dark":  dict(bg="#12151A", root_fill="#E5E7EB", root_text="#12151A",
                  leaf_text="#D2D6DC", line="#3A414C", title="#F3F4F6"),
}

# ---------- 文本度量（CJK 按 1 em，ASCII 按 0.55 em 估算）----------

def char_w(ch):
    if unicodedata.east_asian_width(ch) in ("W", "F"):
        return 1.0
    return 0.55


def text_w(s, size):
    return sum(char_w(c) for c in s) * size


def wrap(s, size, max_px):
    """按估算宽度折行，CJK 可任意断行，ASCII 尽量按空格断。"""
    lines, cur, cur_w = [], "", 0.0
    for ch in s:
        w = char_w(ch) * size
        if cur_w + w > max_px and cur:
            cut = cur
            if char_w(ch) < 1.0 and " " in cur.rstrip():
                idx = cur.rstrip().rfind(" ")
                if idx > len(cur) * 0.5:
                    cut, cur = cur[:idx], cur[idx + 1:]
                    cur_w = text_w(cur, size)
                    lines.append(cut)
                    cur += ch
                    cur_w += w
                    continue
            lines.append(cut)
            cur, cur_w = "", 0.0
        cur += ch
        cur_w += w
    if cur:
        lines.append(cur)
    return lines or [""]

# ---------- 解析 ----------

class Node:
    def __init__(self, text, depth):
        self.text, self.depth = text, depth
        self.children = []
        self.lines, self.w, self.h, self.x, self.y = [], 0.0, 0.0, 0.0, 0.0
        self.color, self.soft = PALETTE[0]
        self.side = 1


def parse(md):
    root, stack = None, []
    for raw in md.splitlines():
        line = raw.rstrip()
        if not line.strip() or line.strip().startswith("```"):
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", line)
        if m:
            depth = len(m.group(1)) - 1
            text = m.group(2)
        else:
            m = re.match(r"^(\s*)[-*+]\s+(.*)$", raw)
            if not m:
                continue
            indent = len(m.group(1).expandtabs(4))
            base = stack[-1].depth + 1 if stack else 1
            depth = base + indent // 2
            text = m.group(2)
        text = re.sub(r"\*\*(.+?)\*\*", r"\1", text).strip()
        text = re.sub(r"^[\d一二三四五六七八九十]+[、.．)]\s*", "", text)
        if not text:
            continue
        node = Node(text, depth)
        if root is None:
            root, stack = node, [node]
            continue
        while stack and stack[-1].depth >= depth:
            stack.pop()
        (stack[-1] if stack else root).children.append(node)
        stack.append(node)
    return root

# ---------- 布局 ----------

GAP_X, GAP_Y, PAD_X, PAD_Y = 46, 14, 14, 9


def size_of(n):
    if n.depth == 0:
        fs, maxw = 22, 300
    elif n.depth == 1:
        fs, maxw = 17, 220
    elif n.depth == 2:
        fs, maxw = 14.5, 210
    else:
        fs, maxw = 13, 250
    n.fs = fs
    n.lines = wrap(n.text, fs, maxw)
    n.w = max(text_w(l, fs) for l in n.lines) + PAD_X * 2
    n.h = len(n.lines) * (fs * 1.45) + PAD_Y * 2
    for c in n.children:
        size_of(c)


def col_widths(n, cols):
    cols[n.depth] = max(cols.get(n.depth, 0), n.w)
    for c in n.children:
        col_widths(c, cols)


def stack_h(n):
    if not n.children:
        n.sub_h = n.h
    else:
        n.sub_h = max(n.h, sum(stack_h(c) for c in n.children) + GAP_Y * (len(n.children) - 1))
    return n.sub_h


def place(n, x_of, top, side):
    n.side, n.y = side, top + n.sub_h / 2
    n.x = x_of[n.depth]
    cy = top + (n.sub_h - (sum(c.sub_h for c in n.children) + GAP_Y * (len(n.children) - 1))) / 2 \
        if n.children else top
    for c in n.children:
        c.color, c.soft = n.color, n.soft
        place(c, x_of, cy, side)
        cy += c.sub_h + GAP_Y

# ---------- 绘制 ----------

def esc(s):
    return html.escape(s, quote=False)


def draw_node(n, out, th):
    half = n.w / 2
    x0, y0 = n.x - half, n.y - n.h / 2
    if n.depth == 0:
        out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" rx="14" fill="{th["root_fill"]}"/>')
        fill, weight = th["root_text"], "700"
    elif n.depth == 1:
        out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" rx="11" fill="{n.color}"/>')
        fill, weight = "#FFFFFF", "700"
    elif n.depth == 2:
        out.append(f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{n.w:.1f}" height="{n.h:.1f}" rx="9" fill="{n.soft}" stroke="{n.color}" stroke-width="1.2"/>')
        fill, weight = n.color, "600"
    else:
        bx = x0 + 2 if n.side > 0 else x0 + n.w - 4
        out.append(f'<rect x="{bx:.1f}" y="{y0 + 3:.1f}" width="2.5" height="{n.h - 6:.1f}" rx="1.2" fill="{n.color}" opacity="0.65"/>')
        fill, weight = th["leaf_text"], "400"
    lh = n.fs * 1.45
    ty = n.y - n.h / 2 + PAD_Y + n.fs * 0.95
    anchor = "middle" if n.depth <= 2 else ("start" if n.side > 0 else "end")
    tx = n.x if n.depth <= 2 else (x0 + PAD_X if n.side > 0 else x0 + n.w - PAD_X)
    for i, ln in enumerate(n.lines):
        out.append(f'<text x="{tx:.1f}" y="{ty + i * lh:.1f}" font-size="{n.fs}" font-weight="{weight}" '
                   f'fill="{fill}" text-anchor="{anchor}">{esc(ln)}</text>')


def draw_edges(n, out, th):
    for c in n.children:
        if n.side > 0:
            x1, x2 = n.x + n.w / 2, c.x - c.w / 2
        else:
            x1, x2 = n.x - n.w / 2, c.x + c.w / 2
        mx = (x1 + x2) / 2
        col = c.color if c.depth > 1 else c.color
        wdt = 2.4 if c.depth == 1 else (1.8 if c.depth == 2 else 1.2)
        out.append(f'<path d="M{x1:.1f},{n.y:.1f} C{mx:.1f},{n.y:.1f} {mx:.1f},{c.y:.1f} {x2:.1f},{c.y:.1f}" '
                   f'fill="none" stroke="{col}" stroke-width="{wdt}" opacity="0.55" stroke-linecap="round"/>')
        draw_edges(c, out, th)


def walk(n, out, th):
    draw_node(n, out, th)
    for c in n.children:
        walk(c, out, th)


def render(root, layout="both", theme="light"):
    th = THEMES[theme]
    size_of(root)
    cols = {}
    col_widths(root, cols)
    maxd = max(cols)
    x_off = [0.0]
    for d in range(1, maxd + 1):
        x_off.append(x_off[-1] + cols[d - 1] / 2 + GAP_X + cols[d] / 2)

    tops = root.children
    if layout == "both" and len(tops) >= 3:
        right, left = tops[0::2], tops[1::2]
    else:
        right, left = tops, []

    def side_layout(nodes, sign):
        if not nodes:
            return 0.0
        x_of = {0: 0.0}
        for d in range(1, maxd + 1):
            x_of[d] = sign * x_off[d]
        total = sum(stack_h(n) for n in nodes) + GAP_Y * 2.2 * (len(nodes) - 1)
        cy = -total / 2
        for n in nodes:
            i = tops.index(n) % len(PALETTE)
            n.color, n.soft = PALETTE[i]
            place(n, x_of, cy, sign)
            cy += n.sub_h + GAP_Y * 2.2
        return total

    hr = side_layout(right, 1)
    hl = side_layout(left, -1)
    root.x, root.y, root.side = 0.0, 0.0, 1
    root.sub_h = max(hr, hl)

    out = []
    for n in tops:
        root.side = n.side
        for c in [n]:
            if n.side > 0:
                x1, x2 = root.w / 2, c.x - c.w / 2
            else:
                x1, x2 = -root.w / 2, c.x + c.w / 2
            mx = (x1 + x2) / 2
            out.append(f'<path d="M{x1:.1f},0 C{mx:.1f},0 {mx:.1f},{c.y:.1f} {x2:.1f},{c.y:.1f}" '
                       f'fill="none" stroke="{c.color}" stroke-width="2.6" opacity="0.55" stroke-linecap="round"/>')
        draw_edges(n, out, th)
    root.side = 1
    draw_node(root, out, th)
    for n in tops:
        walk(n, out, th)

    def bounds(n, acc):
        acc[0] = min(acc[0], n.x - n.w / 2); acc[1] = max(acc[1], n.x + n.w / 2)
        acc[2] = min(acc[2], n.y - n.h / 2); acc[3] = max(acc[3], n.y + n.h / 2)
        for c in n.children:
            bounds(c, acc)
    acc = [-root.w / 2, root.w / 2, -root.h / 2, root.h / 2]
    for n in tops:
        bounds(n, acc)
    M = 40
    W, H = acc[1] - acc[0] + M * 2, acc[3] - acc[2] + M * 2
    body = "\n".join(out)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
            f'viewBox="{acc[0] - M:.1f} {acc[2] - M:.1f} {W:.1f} {H:.1f}" font-family="{FONT}">'
            f'<rect x="{acc[0] - M:.1f}" y="{acc[2] - M:.1f}" width="{W:.1f}" height="{H:.1f}" fill="{th["bg"]}"/>'
            f'{body}</svg>')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("input")
    ap.add_argument("-o", "--output", required=True)
    ap.add_argument("--layout", choices=["both", "lr"], default="both")
    ap.add_argument("--theme", choices=["light", "dark"], default="light")
    a = ap.parse_args()
    with open(a.input, encoding="utf-8") as f:
        root = parse(f.read())
    if root is None:
        sys.exit("解析失败：没找到 # 标题作为中心主题")
    with open(a.output, "w", encoding="utf-8") as f:
        f.write(render(root, a.layout, a.theme))
    print(f"✅ SVG 已生成：{a.output}")


if __name__ == "__main__":
    main()
