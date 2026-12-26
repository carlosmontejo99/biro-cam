#!/bin/bash
# Instala el firmware audios.bin del Xbox 360 Kinect en ~/.libfreenect/ para
# habilitar el arreglo de micrófonos (NUI Audio) con libfreenect.
#
# IMPORTANTE: este firmware es propiedad de Microsoft y NO se redistribuye con
# B.I.O.R. Cam ni se incluye en la AppImage. El script lo extrae localmente de
# la actualización oficial de Xbox 360 usando fwfetcher.py de libfreenect, o
# acepta un audios.bin ya extraído como argumento:
#
#   bash packaging/install_kinect_audio_firmware.sh /ruta/audios.bin
#   bash packaging/install_kinect_audio_firmware.sh
#
set -euo pipefail

DEST="${HOME}/.libfreenect"
mkdir -p "$DEST"
TARGET="$DEST/audios.bin"

if [ $# -ge 1 ] && [ -f "$1" ]; then
    install -m 644 "$1" "$TARGET"
    echo "✔ audios.bin instalado en $TARGET"
    exit 0
fi

FW_SCRIPT=""
for c in \
    "$HOME/miniforge3/envs/biro-cam-build-x86/share/fwfetcher.py" \
    "$HOME/miniforge3/envs/biro-cam-build/share/fwfetcher.py" \
    "$HOME/miniforge3/share/fwfetcher.py"; do
    if [ -f "$c" ]; then
        FW_SCRIPT="$c"
        break
    fi
done

if [ -z "$FW_SCRIPT" ]; then
    cat >&2 << 'EOF'
No se encontró fwfetcher.py de libfreenect.
Opciones:
  1) Instala el entorno de desarrollo (biro-cam-build-x86) para tener fwfetcher.py.
  2) Descarga un audios.bin ya extraído y vuelve a ejecutar:
       bash packaging/install_kinect_audio_firmware.sh /ruta/audios.bin
El firmware no se incluye en el repositorio ni en la AppImage por licencia.
EOF
    exit 1
fi

echo ">> Extrayendo audios.bin con $FW_SCRIPT (se descarga la actualización oficial de Xbox 360)…"
(
    cd "$DEST"
    python3 "$FW_SCRIPT" audios.bin
)
if [ ! -f "$TARGET" ]; then
    echo "ERROR: no se generó $TARGET" >&2
    exit 1
fi
chmod 644 "$TARGET"
echo "✔ Firmware Kinect audio en $TARGET"
