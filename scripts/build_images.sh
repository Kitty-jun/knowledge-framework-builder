#!/bin/bash
# 一条命令把知识梳理目录里的「脑图大纲」和「Roadmap」出成 SVG + PNG。
#
# 用法：
#   bash build_images.sh <知识梳理目录>            # 自动识别目录里的大纲和 roadmap 文件
#   bash build_images.sh <大纲.md> [roadmap.md]    # 显式指定
#
# 产出写到同目录的 images/ 子目录里。
set -uo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

MIND=""; ROAD=""; DIR=""
if [ $# -ge 1 ] && [ -d "$1" ]; then
  DIR="$(cd "$1" && pwd)"
  MIND="$(ls "$DIR"/*思维导图* "$DIR"/*脑图* "$DIR"/*大纲* 2>/dev/null | head -1)"
  ROAD="$(ls "$DIR"/*[Rr]oadmap* "$DIR"/*路线* "$DIR"/*路径* 2>/dev/null | head -1)"
else
  MIND="${1:-}"; ROAD="${2:-}"
  [ -n "$MIND" ] && DIR="$(cd "$(dirname "$MIND")" && pwd)"
fi

[ -z "$DIR" ] && { echo "用法：bash build_images.sh <目录|大纲.md> [roadmap.md]"; exit 2; }
OUT="$DIR/images"; mkdir -p "$OUT"

made=0
if [ -n "$MIND" ] && [ -f "$MIND" ]; then
  base="$OUT/脑图"
  python3 "$HERE/mindmap_svg.py" "$MIND" -o "$base.svg" && bash "$HERE/svg2png.sh" "$base.svg" "$base.png" 2
  made=1
else
  echo "ℹ️  没找到思维导图大纲文件，跳过脑图。"
fi

if [ -n "$ROAD" ] && [ -f "$ROAD" ]; then
  base="$OUT/roadmap"
  python3 "$HERE/roadmap_svg.py" "$ROAD" -o "$base.svg" && bash "$HERE/svg2png.sh" "$base.svg" "$base.png" 2
  made=1
else
  echo "ℹ️  没找到 roadmap 文件，跳过路线图。"
fi

[ "$made" = 1 ] && echo "📁 图片目录：$OUT" && ls -1 "$OUT"
