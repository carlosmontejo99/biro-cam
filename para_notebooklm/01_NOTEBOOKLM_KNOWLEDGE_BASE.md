# Base de Conocimiento para NotebookLM — B.I.O.R. Cam v2.13.0

**Nombre**: B.I.O.R. Cam  
**Versión**: v2.13.0 (25-dic-2026)  
**DOI**: 10.5281/zenodo.21304061  
**GitHub**: https://github.com/carlosmontejo99/biro-cam  
**Núcleo Rust**: https://github.com/carlosmontejo99/bior-cam-engine  
**Autor**: Carlos Montejo Dávila (UACJ / DCQB · B.I.O.R.)  
**Plataformas**: x86_64 (Bazzite/Fedora/Ubuntu) y ARM64 (Orange Pi 5 Max · RK3588) vía AppImage

## Resumen
B.I.O.R. Cam es una suite multi-cámara para Linux: captura, grabación, escaneo QR/documentos,
modo seguridad y control en vivo para webcams UVC (EMEET SmartCam S600, integrada FHD/IR,
genéricas) y **Xbox 360 Kinect completo** (RGB, infrarrojo, profundidad, motor y LED).
Nació el **15-jun-2026** tras diagnosticar el colapso del kernel en Orange Pi 5 Max provocado
por el bug del motor RGA (>4 GB) con GStreamer `rockchipmpp`. Combina una GUI PySide6/Qt6 con
mpv embebido, un **núcleo de procesos en Rust** (`bior-cam-engine`) y **control CLI al 100 %**
(`bior-cam-ctl`).

## Arquitectura actual
- **GUI**: Python 3.12 + PySide6 (Qt6), visor mpv embebido (`--wid`, bwrap manual del mpv del
  flatpak con runtime real y GL NVIDIA; `--vo=x11` para IR `gray`), OpenCV (QR, escáner,
  seguridad, tracking), pyzbar.
- **Núcleo Rust `bior-cam-engine`** (~1 400 líneas, ~940 KB, 10 tests): `devices`, `modes`,
  `controls`, `get/set`, `mics`, `probe`, `validate`, `convert`, `record`, `photo`, `ctl`,
  `doctor`. El panel lo usa con fallback Python equivalente.
- **CLI `bior-cam-ctl`**: socket JSON `$XDG_RUNTIME_DIR/bior-cam-ctl-<uid>.sock` (0600).
- **Kinect**: `libfreenect 0.7.5` + `freenect.so` bundleados; regla udev
  `045e:02ad/02ae/02b0` (`packaging/install_kinect_udev.sh`).
- **Empaquetado**: AppImage x86_64 (~194 MB) y aarch64 (~172 MB); CI compila engine y
  libfreenect en ambas arquitecturas y publica Release en tags `v*`.

## Cámaras compatibles probadas (hardware real)
| Cámara | ID USB | Modos / notas |
|---|---|---|
| EMEET SmartCam S600 | `328f:00ad` | 4K30, 1440p30, 1080p60, 1280×960@30, 720p60, 576p60, 800×600@30, 480p30, 360p60 (MJPG obligatorio) |
| Integrada FHD (Shinetech) | `3277:0051` | 1080p30, 720p30, 600p30, 480p30, 288p30, 240p30, 144p30, 120p30 |
| Integrada IR | `3277:0051` | gray 640×360@15 |
| Genérica HD UVC | `349c:3307` | 720p15, 800×480@20, 640×480@25, 320p25 |
| Xbox 360 Kinect | `045e:02ae` | RGB 640×480, IR, profundidad, Split, PiP; motor ±27° |
| OBS Virtual Camera | — | no capturable: ignorada |

Cualquier webcam UVC Linux con MJPG/YUYV/GREY es compatible; los nodos redundantes (p. ej. el
gspca `y10b` del Kinect) se filtran; rutas estables `by-id`/`by-path`.

## Funciones clave
- **Multi-cámara**: selector con etiquetas limpias, cambio en caliente, modos reales y
  perfiles QSettings por cámara; controles V4L2 en vivo.
- **Kinect completo**: 5 vistas (RGB, IR, profundidad, Split, PiP), inclinación ±27° con
  botones ▲/▼ exclusivos de Kinect, LED, tracking NPU/GPU, foto y grabación.
- **Grabación atómica validada**: temporal MKV/WAV → validación ffprobe (vídeo, duración,
  audio, `yuv420p`) → `*.procesando.mp4` → rename atómico. H.264 (`avc1`) y H.265 (`hvc1`),
  `-color_range tv`, `+faststart`, audio AAC 48 kHz.
- **Escáner** QR/documentos (OpenCV + pyzbar, enderezado, color natural/B&N), **modo
  Seguridad** (movimiento/personas con NPU RK3588 o CPU), 6 guías de encuadre, efectos,
  espejo, zoom 1–3× horneado, timestamp (con o sin `drawtext` en mpv), presets.
- **UI**: etiquetas normalizadas, botones con color semántico (Foto azul, Grabar rojo,
  QR teal, Escanear violeta, Seguridad verde/ámbar, Guardar verde, etc.).

## Correcciones v2.13.0 destacadas
- Lanzador `.desktop` reparado; logging rotativo + excepthook; cierre limpio de mpv
  (`killpg`, sin huérfanos de ~290 MB) y de conversiones pendientes.
- EMEET: autodetección `input_format` MJPG (antes caía a 640×480).
- H.265 `libx265`: tag `hvc1` (antes `avc1` rompía el MP4 y caía a H.264 sin filtros).
- Timestamp con mpv flatpak sin `drawtext`: se omite del vf y la foto se estampa con OpenCV.
- mpv flatpak 0.42: wrapper `flatpak run` rompía IPC → bwrap manual; `stream-record` vacío
  por flags de sincronización → ajuste de flags; IR con `--vo=x11`.
- `_verify_resolution` blindado (sin `IndexError`), `resolution` mismo índice = no-op,
  nodo gspca del Kinect oculto, `-nostdin` en ffmpeg.

## Verificación (25-dic-2026)
- AppImage x86_64: **34/34** (integrada 1080p/480p, genérica 720p15/480p25, IR 360p15,
  EMEET 4K30/1080p60/720p60/480p30, Kinect) foto + vídeo H.265 `hevc yuv420p/tv` con
  timestamp ON; 0 warnings, 0 restos.
- Engine: 14/14 UVC/IR/Kinect gspca + 10/10 EMEET con dimensiones reales.
- Botones Kinect: ocultos fuera de Kinect; `up 7→7`, `up→12`, `up 100→27`, `down 100→−27`.
- Release v2.13.0 publicada con AppImages x86_64 y aarch64; DOI citado arriba.

## Potencial de publicación / difusión
Instrumentación científica abierta y herramientas de laboratorio (HardwareX, SoftwareX,
Revista Mexicana de Ingeniería Biomédica): bajo costo frente a cámaras industriales,
soberanía local, IA en el borde (NPU RK3588), empaquetado reproducible y documentación
citable con DOI.

## Enlaces
- Presentación HTML con narración: `docs/B.I.O.R._Cam_v2.13.0_Presentacion.html`
- Presentación PDF 16:9: `docs/B.I.O.R._Cam_v2.13.0_Presentacion.pdf`
- README/CHANGELOG y `_INDICE.md` del proyecto.
