# Changelog — B.I.O.R. Cam

## v2.13.0 — 2026-12-25

### Añadido
- **Núcleo Rust `bior-cam-engine`** (`~/Proyectos/bior-cam-engine`, repo
  `carlosmontejo99/bior-cam-engine`): enumeración V4L2 por identidad, modos
  MJPG/YUYV/GREY, controles `get/set/lista`, mics PulseAudio, `probe`/`validate`
  (con `video_width/video_height`), `convert` atómico validado, `record`
  atómico, `photo` headless con autodetección de formato (`--format`), `doctor`
  y cliente `ctl`. 10 tests unitarios; bundleado en la AppImage por CI (x86_64
  y aarch64).
- **Control CLI al 100 % (`bior-cam-ctl`)**: socket JSON
  `$XDG_RUNTIME_DIR/bior-cam-ctl-<uid>.sock` en el panel; comandos de estado,
  dispositivos, resolución, controles V4L2, foto, grabación, zoom/efectos/
  espejo/encuadre/timestamp/bitrate/mic/códec/duración/calidad/timer/presets,
  pantalla completa, carpetas, escáner QR/documentos, modo seguridad, Kinect
  (`on/off/tilt/up/down/led/view/tracking/snapshot`) y `quit`.
- **Kinect Xbox 360 completo**: `libfreenect 0.7.5` + `freenect.so` compilados
  en el entorno (`packaging/build_libfreenect.sh`) y bundleados; vistas RGB,
  IR, profundidad, Split y PiP; motor de inclinación ±27° con **botones
  ▲ Subir / ▼ Bajar** exclusivos de Kinect (dentro de `kinect_panel`), LED,
  tracking, foto y vídeo; regla udev `packaging/install_kinect_udev.sh`.
- **Soporte multi-cámara** con cambio en caliente, rutas estables by-id/by-path
  y autodetección: EMEET S600 (4K30/1440p30/1080p60/720p60/480p30…), integrada
  Shinetech FHD + IR, genérica HD UVC, Xbox 360 Kinect; OBS virtual y nodos
  no capturables/redundantes se filtran.
- **CI**: compila `bior-cam-engine` y `libfreenect` en cada arquitectura y los
  bundlea; artefactos AppImage siempre disponibles; release automático con
  notas en tags `v*`.

### Corregido
- App no abría desde el menú: `.desktop` apuntaba a AppImage inexistente;
  lanzador `~/.local/bin/biro-cam` (AppImage o fuente+conda).
- Errores silenciosos: logging rotativo (`~/.local/share/bior-cam/bior-cam.log`)
  + excepthook; limpieza de procesos ffmpeg VU/audio.
- Rango de color: MJPEG full-range salía `yuvj420p` → `-color_range tv`;
  todo MP4 `yuv420p/tv`.
- EMEET salía siempre 640×480 en engine: auto `-input_format` MJPG>YUYV>GREY y
  `--format`.
- H.265 (`libx265`) usaba tag `avc1` y fallaba la conversión (caía a H.264 sin
  filtros) → `hvc1` en engine y fallback Python.
- mpv flatpak 0.42 vía `flatpak run` dejaba de responder IPC al reproducir →
  `bwrap` manual con `bin/mpv`, runtime real de metadata y GL NVIDIA del driver.
- Timestamp ON + mpv sin `drawtext` tumbaba mpv al cambiar resolución → se
  detecta `mpv_supports_drawtext()`, se omite del `vf` y la foto se estampa con
  OpenCV (vídeo por ffmpeg).
- `_verify_resolution`: `IndexError` por timers obsoletos y `_res_change_busy`
  colgado al cambiar cámara → guardas y reset.
- Fuga de mpv huérfano (~290 MB) al cerrar → sesión propia + `killpg`;
  cierre durante la conversión deja de perder MKV (`_finish_pending`).
- Kinect Split fallaba por RGB 640×488 vs depth 640×480 → resize previo.
- `stream-record` escribía MKV vacío (591 B) de forma intermitente con
  `vo=gpu`+`--wid` → eliminados `--framedrop=vo --video-sync=display-desync
  --video-latency-hacks`; IR (`gray`) usa `--vo=x11` (software, ligero a
  640×360@15) porque con `vo=gpu`/`gpu-next` no grababa.
- `ctl resolution` con el índice activo recargaba el stream (mataba IR) →
  no-op.
- Nodo V4L2 gspca del Kinect (y10b, no reproducible por mpv) oculto; Kinect va
  por libfreenect.
- ffmpeg del engine con `-nostdin`; empaquetado con poda de toolchain y
  `AppRun` con `$PREFIX/lib`; README de desarrollo corregido.

### Matriz de verificación (hardware real)
- **AppImage final x86_64:** 34/34 OK (integrada 1080p/480p, genérica
  720p15/480p25, IR 360p15, EMEET 4K30/1080p60/720p60/480p30, Kinect RGB):
  foto + vídeo H.265 `hevc` `yuv420p/tv` con timestamp ON; 0 restos; 0
  WARNING/ERROR; `journalctl -k` sin errores USB/uvc.
- **Engine headless:** 14/14 en cámaras UVC/IR/Kinect gspca y 10/10 en EMEET
  con dimensiones reales.
- **Botones Kinect:** ocultos con integrada; visibles solo con Kinect;
  `up 7→7`, `up→12`, `up 100→27`, `down 100→−27`, `tilt 0`.

## v2.12.1 — 2026-08-14
- Modo QR 60 FPS GPU, Escáner de documentos color natural, MP4 YUV420p
  universal, arranque fiable 1080p/4K, carpetas XDG dinámicas, apertura de
  fotos/vídeos con `gio open`/`QDesktopServices`.

## v2.11.0 — 2026-08-13
- Modo QR (pyzbar + OpenCV) y Escáner de documentos, preview 720p en modos de
  escaneo, panel compacto, ventana maximizada, splitter redimensionable, zoom
  real horneado y cambio de resolución verificado.

## v2.10.0 — 2026-07-21
- AppImage x86_64 (Bazzite), detección automática de cámaras integradas/IR/USB,
  códecs por arquitectura, mpv nativo o Flatpak, CI dual.

## v2.9 y anteriores
- Grabación atómica validada con ffprobe, RKMPP H.264/H.265, audio AAC 48 kHz,
  modo seguridad con NPU RK3588 + fallback HOG, Kinect (RGB/IR/profundidad),
  visor mpv embebido seguro frente al bug RGA >4 GB, escáner y QR iniciales.
