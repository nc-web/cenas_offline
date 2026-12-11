#!/usr/bin/env bash
# Prepara o ambiente para renderizar a Grow uP Universe.
# Uso: bash setup.sh <growup_universe_dados.zip> [v8_IA_4K.mp4] [Natal.mp4] [B_FINAL.mp4]
# Os ficheiros vêm do PC do Nuno (ver CLAUDE.md, "Onde estão os dados").
set -e
ZIP="$1"; V8="$2"; NATAL="$3"; BFINAL="$4"
[ -f "$ZIP" ] || { echo "falta o zip de dados"; exit 1; }
mkdir -p /root/x /root/y /root/hf /root/natal/ov /root/natal/ovd /root/natal/fontes /root/earth /root/core
TMP=$(mktemp -d); unzip -q -o "$ZIP" -d "$TMP"
for d in x y hf natal earth core; do cp -n "$TMP/$d/"* /root/$d/ 2>/dev/null || true; done
rm -rf "$TMP"
HERE="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /root/txt; cp "$HERE"/texto/* /root/txt/; cp "$HERE"/render/*.py /root/y/; cp "$HERE"/render/nucleo_lib.py /root/core/; cp "$HERE"/render/terra_lib.py /root/earth/earth_lib.py; cp "$HERE"/render/terra_prep.py /root/earth/earth_prep.py; cp "$HERE"/render/terra_clean_prep.py /root/earth/clean_prep.py; cp "$HERE"/natal/extrair_overlay_v9f.py /root/natal/extract_f.py
cp "$HERE"/hyperframes/{universe.js,mkassets.py,mkproj.py} /root/hf/
[ -n "$V8" ] && cp "$V8" /root/x/GrowUp_Universe_Intro_v8_IA_4K.mp4
[ -n "$NATAL" ] && cp "$NATAL" /root/natal/fontes/GrowUp_Universe_Intro_Natal.mp4
[ -n "$BFINAL" ] && cp "$BFINAL" /root/natal/fontes/GrowUp_Universe_Intro_B_FINAL.mp4
python3 -c "import cv2, numpy; print('opencv', cv2.__version__)"
ffmpeg -version | head -1
echo "pronto: dados em /root/x /root/y /root/hf /root/natal"
mkdir -p /root/seam && cp "$HERE"/costura/seam_*.py /root/seam/ && (cd /root/seam && python3 seam_prep.py)
mkdir -p /root/form && cp "$HERE"/formacao/* /root/form/ && (cd /root/form && gcc -O3 -march=native -ffast-math -shared -fPIC -o libdust.so dust.c -lm && python3 measure.py >/dev/null && python3 energy_prep.py >/dev/null)
