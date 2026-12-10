#!/usr/bin/env bash
# Prepara o ambiente (corre uma vez por sessão, ~1-2 min).
set -e
cd "$(dirname "$0")/.."
pip install --break-system-packages -q rembg opencv-contrib-python pillow numpy
mkdir -p models
# Modelo de super-resolução EDSR x2 (raw.githubusercontent funciona; github.com/.../raw dá 403 no proxy)
[ -f models/EDSR_x2.pb ] || curl -sSLf -o models/EDSR_x2.pb \
  "https://raw.githubusercontent.com/Saafke/EDSR_Tensorflow/master/models/EDSR_x2.pb"
# Pré-descarrega o modelo de recorte (rembg isnet, ~180 MB)
python3 -c "from rembg import new_session; new_session('isnet-general-use')" 2>/dev/null
echo "ok: ambiente pronto"
