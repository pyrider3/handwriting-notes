#!/bin/sh
cd "$(dirname "$(readlink -f "$0")")" || exit 1
python3 -c 'import numpy,cairo,PIL' 2>/dev/null || { echo '缺少组件，先运行： sudo pacman -S python-numpy python-cairo python-pillow'; read -r _; exit 1; }
exec python3 app.py "$@"
