#!/bin/bash
# Compila libfreenect 0.7.x + bindings Python (freenect.so) dentro del
# entorno conda activo (CONDA_PREFIX), para que viaje en la AppImage.
#
# Requisitos en el entorno: cmake, make, cython, pkg-config, libusb,
# gcc_linux-64/gxx_linux-64 (o sus equivalentes aarch64), python, numpy.
#
# Uso:  CONDA_PREFIX=~/miniforge3/envs/biro-cam-build-x86 bash packaging/build_libfreenect.sh
set -euo pipefail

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

"$ENV_PREFIX/bin/python" -c "import freenect; ctx=freenect.init(); print('freenect OK · dispositivos:', freenect.num_devices(ctx)); freenect.shutdown(ctx)"
