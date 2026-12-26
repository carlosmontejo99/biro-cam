#!/bin/bash
# Construye el AppImage para la arquitectura nativa (aarch64 o x86_64).
#
# Requisitos (ya hechos):
#   mamba create -n biro-cam-build python=3.12
#   <env>/bin/pip install PySide6
#   pip install conda-pack   (en base)
set -euo pipefail

if [ "$HOME" = "/home/carlos/snap/antigravity/6" ] || { [ ! -d "$HOME/miniforge3" ] && [ -d "/home/carlos/miniforge3" ]; }; then
    REAL_HOME="/home/carlos"
else
    REAL_HOME="$HOME"
fi

PROJECT_DIR="$(cd "$(dirname "${0}")/.." && pwd)"
PACK_DIR="$PROJECT_DIR/packaging"
ENV_NAME="${ENV_NAME:-biro-cam-build}"
APPDIR="$PROJECT_DIR/build/BiroCam.AppDir"
TARGET_ARCH="${TARGET_ARCH:-$(uname -m)}"
case "$TARGET_ARCH" in
    arm64) TARGET_ARCH="aarch64" ;;
    amd64) TARGET_ARCH="x86_64" ;;
    aarch64|x86_64) ;;
    *) echo "ERROR: arquitectura no soportada: $TARGET_ARCH" >&2; exit 1 ;;
esac
APPIMAGETOOL="${APPIMAGETOOL:-$REAL_HOME/.cache/the_curator/appimagetool-$TARGET_ARCH.AppImage}"
OUTPUT="$PROJECT_DIR/dist/Biro-Cam-$TARGET_ARCH.AppImage"
CONDA_PACK="${CONDA_PACK:-$REAL_HOME/miniforge3/bin/conda-pack}"

for cmd in tar install find; do
    command -v "$cmd" >/dev/null || {
        echo "ERROR: falta la herramienta requerida: $cmd" >&2
        exit 1
    }
done
[ -x "$CONDA_PACK" ] || {
    echo "ERROR: conda-pack no es ejecutable: $CONDA_PACK" >&2
    exit 1
}
[ -f "$APPIMAGETOOL" ] || {
    echo "ERROR: no se encontró appimagetool ARM64: $APPIMAGETOOL" >&2
    exit 1
}

TARBALL="$PROJECT_DIR/build/env.tar.gz"
ENV_PATH="$REAL_HOME/miniforge3/envs/$ENV_NAME"

if [ "${REUSE_APPDIR:-0}" = "1" ]; then
    [ -x "$APPDIR/usr/bin/python3" ] || {
        echo "ERROR: REUSE_APPDIR=1 pero el AppDir no está completo" >&2
        exit 1
    }
    mkdir -p "$PROJECT_DIR/dist"
    echo ">> Reutilizando AppDir ya extraído…"
else
    echo ">> Limpiando AppDir previo…"
    rm -rf "$APPDIR"
    mkdir -p "$APPDIR/usr" "$PROJECT_DIR/dist"

    echo ">> Empaquetando el entorno conda con conda-pack…"
    # Si conda no está en el PATH, usamos la ruta física del entorno si existe
    if [ -d "$ENV_PATH" ]; then
        if [ "$TARGET_ARCH" = "aarch64" ]; then
            "$ENV_PATH/bin/python" -c 'from rknnlite.api import RKNNLite' || {
                echo "ERROR: falta rknn-toolkit-lite2 en el entorno $ENV_NAME" >&2
                exit 1
            }
            [ -f "$PROJECT_DIR/assets/yolov5s-640-640-rk3588.rknn" ] || {
                echo "ERROR: falta el modelo YOLOv5 RKNN para RK3588" >&2
                exit 1
            }
        fi
        "$CONDA_PACK" -p "$ENV_PATH" -o "$TARBALL" --force --quiet --ignore-missing-files
    else
        "$CONDA_PACK" -n "$ENV_NAME" -o "$TARBALL" --force --quiet --ignore-missing-files
    fi

    tar -xzf "$TARBALL" -C "$APPDIR/usr"
    rm -f "$TARBALL"

    echo ">> conda-unpack (corrige rutas absolutas)…"
    "$APPDIR/usr/bin/conda-unpack" || true
fi

echo ">> Copiando la app, AppRun, .desktop e iconos…"
install -Dm644 "$PROJECT_DIR/camara_s600.py" "$APPDIR/usr/share/biro-cam/camara_s600.py"
if [ -f "$PROJECT_DIR/tools/enf/enf_report.py" ]; then
    install -Dm644 "$PROJECT_DIR/tools/enf/enf_report.py" "$APPDIR/usr/share/biro-cam/enf_report.py"
fi
rm -rf "$APPDIR/usr/share/biro-cam/assets"
cp -r "$PROJECT_DIR/assets" "$APPDIR/usr/share/biro-cam/assets"
install -m 755 "$PACK_DIR/AppRun" "$APPDIR/AppRun"
install -m 644 "$PACK_DIR/biro-cam.desktop" "$APPDIR/biro-cam.desktop"
install -Dm644 "$PACK_DIR/biro-cam.desktop" "$APPDIR/usr/share/applications/biro-cam.desktop"
install -Dm644 "$PACK_DIR/org.biro.BiroCam.appdata.xml" "$APPDIR/usr/share/metainfo/org.biro.BiroCam.appdata.xml"
for size in 48 64 128 256; do
    install -Dm644 "$PROJECT_DIR/assets/biro-cam-${size}.png" \
        "$APPDIR/usr/share/icons/hicolor/${size}x$size/apps/biro-cam.png"
done
install -Dm644 "$PROJECT_DIR/assets/icon.svg" \
    "$APPDIR/usr/share/icons/hicolor/scalable/apps/biro-cam.svg"
cp "$PROJECT_DIR/assets/biro-cam-256.png" "$APPDIR/biro-cam.png"
cp "$PROJECT_DIR/assets/icon.svg" "$APPDIR/biro-cam.svg" 2>/dev/null || true
ln -sf biro-cam.png "$APPDIR/.DirIcon"

echo ">> Bundleando bior-cam-engine (Rust) si está disponible…"
ENGINE_BIN=""
for c in "$REAL_HOME/.local/bin/bior-cam-engine" \
         "$REAL_HOME/Proyectos/bior-cam-engine/target/release/bior-cam-engine"; do
    if [ -x "$c" ]; then ENGINE_BIN="$c"; break; fi
done
if [ -n "$ENGINE_BIN" ]; then
    install -Dm755 "$ENGINE_BIN" "$APPDIR/usr/bin/bior-cam-engine"
    ln -sf bior-cam-engine "$APPDIR/usr/bin/bior-cam-ctl"
    echo "   + $ENGINE_BIN (+ alias bior-cam-ctl)"
else
    echo "   ! sin bior-cam-engine: el panel usará las rutas Python (fallback)"
fi

echo ">> Podando Qt (la app solo usa Core/Gui/Widgets)…"
SP="$APPDIR/usr/lib/python3.12/site-packages/PySide6"
# Módulos Qt no usados: bindings (PySide6/QtX.*) y libs (Qt/lib/libQt6X.*)
UNUSED="WebEngineCore WebEngineWidgets WebEngineQuick WebEngineQuickDelegatesQml \
WebChannel WebChannelQuick WebSockets WebView \
Quick Quick3D Quick3DRuntimeRender Quick3DUtils Quick3DAssetImport Quick3DAssetUtils \
Quick3DEffects Quick3DHelpers Quick3DParticles Quick3DPhysics Quick3DXr Quick3DSpatialAudio \
QuickControls2 QuickControls2Impl QuickControls2Basic QuickControls2BasicStyleImpl \
QuickControls2Fusion QuickControls2FusionStyleImpl QuickControls2Imagine \
QuickControls2ImagineStyleImpl QuickControls2Material QuickControls2MaterialStyleImpl \
QuickControls2Universal QuickControls2UniversalStyleImpl QuickControls2Windows \
QuickWidgets QuickTest QuickShapes QuickLayouts QuickDialogs2 QuickDialogs2Utils \
QuickDialogs2QuickImpl QuickTemplates2 QuickParticles QuickEffects QuickTimeline \
QuickVectorImage QuickVectorImageGenerator QuickControlsTestUtilsPrivate \
Qml QmlModels QmlWorkerScript QmlMeta QmlLocalStorage QmlXmlListModel QmlCompiler \
QmlCore QmlIntegration QmlNetwork QmlToolingSettings QmlTypeRegistrar QmlLint QmlDom QmlDebug \
3DCore 3DRender 3DInput 3DLogic 3DAnimation 3DExtras 3DQuick 3DQuickScene2D \
3DQuickRender 3DQuickInput 3DQuickExtras 3DQuickAnimation 3DQuickPhysics 3DQuickRender \
Charts ChartsQml DataVisualization DataVisualizationQml Graphs GraphsWidgets \
Multimedia MultimediaWidgets MultimediaQuick SpatialAudio \
Designer DesignerComponents Pdf PdfWidgets PdfQuick \
Sql Test Help UiTools Bluetooth Nfc SerialPort SerialBus Sensors SensorsQuick \
Positioning PositioningQuick Location RemoteObjects RemoteObjectsQml Scxml StateMachine \
TextToSpeech Concurrent ShaderTools Quick3DGlslParser"
for m in $UNUSED; do
    rm -f "$SP/Qt$m.abi3.so" "$SP/Qt/lib/libQt6$m.so"* 2>/dev/null || true
done
# Recursos/QML/translations/ejemplos pesados que no usamos
rm -rf "$SP/Qt/resources" "$SP/Qt/qml" "$SP/Qt/translations" "$SP/examples" \
       "$SP/Qt/libexec/QtWebEngineProcess" "$SP/scripts" 2>/dev/null || true
# Plugins no usados (mantener: platforms, imageformats, iconengines, styles, platformthemes)
for p in sqldrivers multimedia webview position sensors texttospeech \
         renderers geometryloaders sceneparsers assetimporters qmltooling; do
    rm -rf "$SP/Qt/plugins/$p" 2>/dev/null || true
done
# av* solo lo usa Multimedia/WebEngine (ya removidos)
rm -f "$SP/Qt/lib/"libav*.so* "$SP/Qt/lib/"libsw*.so* 2>/dev/null || true

echo ">> Bundleando libxcb-cursor (la necesita el plugin xcb para incrustar el vídeo bajo XWayland)…"
QTLIB="$SP/Qt/lib"
if [ ! -e "$QTLIB/libxcb-cursor.so.0" ]; then
    XCBCUR=$(find "$REAL_HOME/miniforge3/pkgs" -path \
        '*/xcb-util-cursor-*/lib/libxcb-cursor.so.0' -print -quit 2>/dev/null || true)
    if [ -n "$XCBCUR" ]; then cp "$XCBCUR"* "$QTLIB/" && echo "   + libxcb-cursor copiada"
    else echo "   ! AVISO: no se encontró libxcb-cursor en pkgs de conda"; fi
fi

echo ">> Bundleando libzbar (la necesita pyzbar para leer QRs estilizados con logo)…"
if [ ! -e "$QTLIB/libzbar.so.0" ] && [ ! -e "$APPDIR/usr/lib/libzbar.so.0" ]; then
    ZBAR=$(ldconfig -p 2>/dev/null | awk '/libzbar\.so\.0/{print $NF; exit}')
    if [ -n "$ZBAR" ] && [ -f "$ZBAR" ]; then
        cp -a "$ZBAR" "$QTLIB/libzbar.so.0"
        ln -sf libzbar.so.0 "$QTLIB/libzbar.so"
        echo "   + libzbar.so.0 copiada desde $ZBAR"
    else
        echo "   ! AVISO: no se encontró libzbar.so.0 en el sistema"
    fi
fi

echo ">> Adelgazando el bundle (cachés, tests, headers)…"
find "$APPDIR/usr" -type d -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null || true
find "$APPDIR/usr" -type d -name "tests" -path "*/site-packages/*" -prune -exec rm -rf {} + 2>/dev/null || true
rm -rf "$APPDIR/usr/share/man" "$APPDIR/usr/include" 2>/dev/null || true

echo ">> Podando toolchain de compilación (solo se usó para compilar libfreenect)…"
rm -rf "$APPDIR/usr/"*-conda-linux-gnu "$APPDIR/usr/lib/gcc" "$APPDIR/usr/libexec/gcc" \
       "$APPDIR/usr/share/cmake"* "$APPDIR/usr/share/doc" "$APPDIR/usr/share/info" \
       "$APPDIR/usr/lib/python3.12/site-packages/Cython" \
       "$APPDIR/usr/lib/python3.12/site-packages/cython"* \
       "$APPDIR/usr/conda-meta"/gcc* "$APPDIR/usr/conda-meta"/gxx* \
       "$APPDIR/usr/conda-meta"/binutils* "$APPDIR/usr/conda-meta"/cmake* \
       "$APPDIR/usr/conda-meta"/make* "$APPDIR/usr/conda-meta"/cython* \
       "$APPDIR/usr/conda-meta"/sysroot* "$APPDIR/usr/conda-meta"/kernel-headers* \
       "$APPDIR/usr/conda-meta"/_*-linux-* 2>/dev/null || true
rm -f "$APPDIR/usr/bin/"*-conda-linux-gnu* "$APPDIR/usr/bin/"*-conda_cos* \
      "$APPDIR/usr/bin/cmake" "$APPDIR/usr/bin/ctest" "$APPDIR/usr/bin/cpack" \
      "$APPDIR/usr/bin/ccmake" "$APPDIR/usr/bin/cython" "$APPDIR/usr/bin/cythonize" \
      "$APPDIR/usr/bin/make" "$APPDIR/usr/bin/gmake" \
      "$APPDIR/usr/bin/pkg-config"* "$APPDIR/usr/bin/pkgconf"* \
      "$APPDIR/usr/lib/libfreenect.a" "$APPDIR/usr/lib/libfreenect_sync.a" \
      "$APPDIR/usr/lib/libasan.so"* "$APPDIR/usr/lib/libtsan.so"* \
      "$APPDIR/usr/lib/libubsan.so"* "$APPDIR/usr/lib/liblsan.so"* \
      "$APPDIR/usr/lib/libhwasan.so"* 2>/dev/null || true

echo ">> Tamaño del AppDir tras podar:"; du -sh "$APPDIR" | cut -f1

echo ">> Construyendo el AppImage con appimagetool…"
if [ -f "$OUTPUT" ]; then
    USERS=$(fuser "$OUTPUT" 2>/dev/null || true)
    if [ -n "$USERS" ]; then
        echo "ERROR: la AppImage está en uso (PID:$USERS). Cierra B.I.O.R. Cam antes de reconstruir." >&2
        exit 1
    fi
fi
chmod +x "$APPIMAGETOOL" 2>/dev/null || true
ARCH="$TARGET_ARCH" NO_APPSTREAM=1 "$APPIMAGETOOL" "$APPDIR" "$OUTPUT" \
    || ARCH="$TARGET_ARCH" NO_APPSTREAM=1 "$APPIMAGETOOL" --appimage-extract-and-run "$APPDIR" "$OUTPUT"

echo ">> Listo: $OUTPUT"
ls -lh "$OUTPUT"
