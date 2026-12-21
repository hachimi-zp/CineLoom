#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

echo ""
echo "  ===================================================="
echo "    CineLoom · 影织 — V4 半程序化电影动画导演台"
echo "  ===================================================="
echo ""

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/2] 首次运行，正在创建 Python 虚拟环境..."
  python3 -m venv .venv
  echo "[2/2] 正在安装基础依赖..."
  .venv/bin/pip install -r requirements.txt
fi

echo "[启动] 正在打开 CineLoom 本地 Web 导演台..."
exec .venv/bin/python app.py
