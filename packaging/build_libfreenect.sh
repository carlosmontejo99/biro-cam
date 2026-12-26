#!/bin/bash
# Compila libfreenect 0.7.x + bindings Python (freenect.so) dentro del
# entorno conda activo (CONDA_PREFIX), para que viaje en la AppImage.
#
# Requisitos en el entorno: cmake, make, cython, pkg-config, libusb,
# gcc_linux-64/gxx_linux-64 (o sus equivalentes aarch64), python, numpy.
#
# Uso:  CONDA_PREFIX=~/miniforge3/envs/biro-cam-build-x86 bash packaging/build_libfreenect.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ENV_PREFIX="${CONDA_PREFIX:-$HOME/miniforge3/envs/biro-cam-build-x86}"
SRC_DIR="${LIBFREENECT_SRC:-/tmp/bior-libfreenect-src}"
[ -d "$ENV_PREFIX" ] || { echo "ERROR: no existe el entorno $ENV_PREFIX" >&2; exit 1; }

if "$ENV_PREFIX/bin/python" -c "import freenect" 2>/dev/null; then
    echo ">> freenect ya está instalado en $ENV_PREFIX (se recompila igual)"
fi

if [ ! -d "$SRC_DIR/.git" ]; then
    git clone --depth 1 https://github.com/OpenKinect/libfreenect.git "$SRC_DIR"
fi

CC_BIN=$(ls "$ENV_PREFIX/bin/"*conda-linux-gnu-gcc 2>/dev/null | head -1 || true)
CXX_BIN=$(ls "$ENV_PREFIX/bin/"*conda-linux-gnu-g++ 2>/dev/null | head -1 || true)
[ -z "$CC_BIN" ] && CC_BIN="$ENV_PREFIX/bin/cc"
[ -z "$CXX_BIN" ] && CXX_BIN="$ENV_PREFIX/bin/c++"

rm -rf "$SRC_DIR/build"
mkdir -p "$SRC_DIR/build"
cd "$SRC_DIR/build"
PATH="$ENV_PREFIX/bin:$PATH" \
CC="$CC_BIN" CXX="$CXX_BIN" \
"$ENV_PREFIX/bin/cmake" .. -G "Unix Makefiles" \
    -DCMAKE_INSTALL_PREFIX="$ENV_PREFIX" \
    -DCMAKE_PREFIX_PATH="$ENV_PREFIX" \
    -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_EXAMPLES=OFF -DBUILD_FAKENECT=OFF -DBUILD_CPP=OFF \
    -DBUILD_PYTHON2=OFF -DBUILD_PYTHON3=ON \
    -DPython3_EXECUTABLE="$ENV_PREFIX/bin/python" \
    -DCYTHON_EXECUTABLE="$ENV_PREFIX/bin/cython"
PATH="$ENV_PREFIX/bin:$PATH" make -j"$(nproc)"
PATH="$ENV_PREFIX/bin:$PATH" make install

# Helper nativo de audio del Kinect (NUI Audio -> WAV PCM 16 kHz mono 16-bit).
# Se compila con gcc del sistema en entorno limpio (sin CFLAGS/LDFLAGS de
# miniforge) y enlaza contra libfreenect/libusb del entorno con rpath relativo
# $ORIGIN/../lib (válido en el AppImage y en el entorno conda).
KINECT_AUDIO_SRC="$SCRIPT_DIR/kinect_audio.c"
if [ -f "$KINECT_AUDIO_SRC" ]; then
    env -i HOME="$HOME" PATH="/usr/bin:/bin:/usr/local/bin" LANG=C.UTF-8 \
        gcc -O2 -Wall -Wextra \
        -I"$ENV_PREFIX/include/libfreenect" \
        "$KINECT_AUDIO_SRC" \
        -L"$ENV_PREFIX/lib" -lfreenect -lusb-1.0 \
        -Wl,-rpath,'$ORIGIN/../lib' -Wl,--disable-new-dtags \
        -o "$ENV_PREFIX/bin/kinect-audio"
    chmod 755 "$ENV_PREFIX/bin/kinect-audio"
    echo ">> kinect-audio compilado: $ENV_PREFIX/bin/kinect-audio"
fi

"$ENV_PREFIX/bin/python" -c "import freenect; ctx=freenect.init(); print('freenect OK · dispositivos:', freenect.num_devices(ctx)); freenect.shutdown(ctx)"
