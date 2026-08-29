#!/bin/bash
# 把 SVG 转成 PNG（用系统已装的 Chrome/Edge/Brave 无头模式，无需 npm 安装任何东西）。
# 用法：bash svg2png.sh 输入.svg [输出.png] [缩放倍数，默认2]
set -euo pipefail

SVG="$1"
OUT="${2:-${SVG%.svg}.png}"
SCALE="${3:-2}"

BROWSER=""
for c in "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
         "/Applications/Chromium.app/Contents/MacOS/Chromium" \
         "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge" \
         "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" \
         "$(command -v chromium 2>/dev/null || true)" \
         "$(command -v google-chrome 2>/dev/null || true)"; do
  [ -n "$c" ] && [ -x "$c" ] && BROWSER="$c" && break
done

if [ -z "$BROWSER" ]; then
  echo "⚠️  没找到 Chrome/Chromium/Edge/Brave，无法转 PNG。"
  echo "   SVG 已经可用：直接双击用浏览器打开，或拖进 Keynote/PPT/飞书都能显示，也可以在浏览器里另存为图片。"
  exit 3
fi

# 从 SVG 根标签读取画布尺寸
read -r W H < <(python3 - "$SVG" <<'PY'
import re,sys
s=open(sys.argv[1],encoding='utf-8').read(4000)
w=re.search(r'\bwidth="([\d.]+)"',s); h=re.search(r'\bheight="([\d.]+)"',s)
print(int(float(w.group(1))) if w else 1600, int(float(h.group(1))) if h else 1200)
PY
)

# Chrome 无头截图不能跨盘符处理相对路径，统一转绝对路径
ABS_SVG="$(cd "$(dirname "$SVG")" && pwd)/$(basename "$SVG")"
ABS_OUT="$(cd "$(dirname "$OUT")" && pwd)/$(basename "$OUT")"

"$BROWSER" --headless --disable-gpu --no-sandbox --hide-scrollbars \
  --force-device-scale-factor="$SCALE" \
  --window-size="$W,$H" \
  --screenshot="$ABS_OUT" "file://$ABS_SVG" >/dev/null 2>&1

if [ -f "$ABS_OUT" ]; then
  echo "✅ PNG 已生成：$ABS_OUT  （${W}×${H} @${SCALE}x）"
else
  echo "❌ PNG 生成失败，但 SVG 可用：$ABS_SVG"
  exit 1
fi
