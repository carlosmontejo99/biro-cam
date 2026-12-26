# Changelog — B.I.O.R. Cam

## v2.13.5 — 2026-12-26

### Añadido
- **Botón `📄 Abrir reporte ENF`:** visible tras un análisis ENF exitoso
  (`ok`, `insufficient_signal` o `no_audio`); genera `<video>.enf.html` con
  `enf_report.py` (bundleado en `usr/share/biro-cam/enf_report.py` dentro de la
  AppImage, sin dependencias) y lo abre con `xdg-open`/`gio open`.
- `bior-cam-ctl enf report` genera el reporte HTML sin abrirlo y devuelve la
  ruta; `enf status` informa `report_ready`.

## v2.13.4 — 2026-12-26

### Añadido
- **Análisis ENF opt-in en la app:** `QCheckBox "📡 Análisis ENF (experimental)"`
  + etiqueta de estado; persistencia (`enf`); `bior-cam-ctl enf on|off|status`
  en panel y cliente Rust. Tras `os.replace` del MP4, `_start_enf_job()` lanza
  `bior-cam-engine enf analyze <wav> --out <mp4>.enf.json --video <mp4>`
  desacoplado, conserva el WAV `pre_aac_wav` hasta que termina (timeout 60 s,
  borrado garantizado), actualiza `ENF: ok X dB · cob Y` / `señal insuficiente`
  / `sin audio` / `error` y nunca emite notificación crítica ni bloquea el MP4.
  `closeEvent` y `_maybe_close_after_conversion` esperan trabajos ENF.
- **Motor Rust `enf`:** `bior-cam-engine enf analyze|compare` en `src/enf.rs`
  (FFT radix-2 propia, sin dependencias nuevas): multi-armónico configurable,
  banda ±0.5 Hz, estados honestos, métricas, serie, detalle por ventana,
  discontinuidades `review_only`, bootstrap de bloques móviles y compare con
  convención de lag documentada. Paridad exacta con `tools/enf/` en inte­grada,
  genérica, Kinect, EMEET, constante sintética y corte sintético.

### Verificado
- App fuente con ENF activo + Kinect/mic Kinect 15 s: sidecar `pre_aac_wav`
  `status=ok`, cobertura 1.0, SNR 16.055 dB, armónico 60 Hz, MP4 `hevc`+AAC
  conservado, WAV eliminado, notificación normal y 0 críticas.
- `tools/enf/test_enf.py` 8/8; `cargo test` 10/10; binario Rust sin rpath ni
  libs de miniforge.

## v2.13.3 — 2026-12-25

### Añadido
- **Micrófono Kinect (NUI Audio):** helper nativo `packaging/kinect_audio.c`
  (`kinect-audio`, 18 KB, enlazado a libfreenect/libusb del bundle con rpath
  relativo `$ORIGIN/../lib`) que captura la mezcla cruda de los 4 micrófonos a
  WAV PCM 16 kHz mono 16-bit; ignora la salida `cancelled` (suprime el zumbido).
  Se compila en `packaging/build_libfreenect.sh` (gcc limpio, sin rpath de
  miniforge) y se bundlea en la AppImage. En el combo de micrófono aparece
  `🛰️ Micrófono Kinect (array)` si hay Kinect + helper; `_start_audio_capture`
  lo lanza y espera a que fluyan muestras reales; VU omitido con tooltip claro.
  `packaging/install_kinect_audio_firmware.sh` instala `audios.bin` local en
  `~/.libfreenect/` (extraído de la actualización oficial de Xbox 360; NO se
  incluye en repo/AppImage por licencia).
- **ENF `tools/enf/`:** prototipo Python+NumPy (sin SciPy) con analizador
  multi-armónico 60/120/180/240 Hz, comparador de sidecars y reporte HTML+SVG
  (traza + heatmap tiempo×armónico); banda por defecto ±0.5 Hz; 8/8 pruebas
  sintéticas/controles; resultados reales integrada/genérica/Kinect/EMEET.

### Verificado
- Grabación Kinect + micrófono Kinect por CLI/app fuente: MP4 H.265 640×480 +
  AAC 16 kHz mono; `enf_analyze` sobre el MP4: `ok`, cobertura 1.0, SNR 12–15 dB,
  armónico 120 Hz; helper directo 25 s: `ok`, cobertura 1.0, SNR 17.05 dB,
  60.0186 Hz.
- CI run pendiente (tag v2.13.3) para AppImages x86_64/aarch64 con
  `kinect-audio` incluido y sin `audios.bin`.

## v2.13.2 — 2026-12-25

### Corregido
- **Grabación Kinect por CLI:** `bior-cam-ctl record start` devolvía «la cámara
  aún está iniciando el vídeo» al seleccionar Xbox 360 Kinect porque el guard
  `_video_ready` (pensado para cámaras con mpv) se aplicaba también a Kinect.
  Ahora se excluye `dev_combo == "kinect"`; verificado en fuente y AppImage:
  foto Kinect 640×488 (vista IR activa) y vídeo H.264 640×480 `yuv420p` vía CLI.

### Verificado
- Matriz completa AppImage x86_64 v2.13.1/v2.13.2 de todos los formatos:
  **108/108 OK** en 23 modos UVC (EMEET 10 modos, FHD integrada 8, IR 1,
  genérica HD 4): cambio de formato, foto con dimensiones exactas y vídeo
  `yuv420p` en cada modo; 23 notificaciones de éxito, 0 críticas, 0 ERROR,
  0 restos. Kinect por CLI en v2.13.2 OK.

## v2.13.1 — 2026-12-25

### Corregido
- **Desfase / arranque lento en EMEET 4K** al abrir la app o cambiar de cámara:
  verificación de fotogramas reales (`video-params` con dimensión y `time-pos`
  avanzando) tras cada `launch_mpv`, con reinicio automático de mpv (hasta 3
  reintentos); espera a que muera todo el grupo de procesos mpv y margen de
  liberación del nodo V4L2 antes de reabrir. Foto/grabación (GUI y `bior-cam-ctl`)
  quedan bloqueadas hasta confirmar vídeo (`_video_ready`).
- **Flags del visor:** `--video-sync=desync` sin `--framedrop=vo` ni
  `--video-latency-hacks` (menor desfase sin MKV vacíos); caché mínima intacta.
- **Conversión:** si el MKV temporal desaparece durante la conversión se cancela
  con aviso suave, sin reintento de software ni notificación crítica repetida.
- **UI:** `_clean_camera_label()` normaliza etiquetas V4L2 y añade
  `[IR / Infrarrojo]` a la cámara IR; botones con color semántico por función y
  `🔒 Modo Seguridad` sin doble espacio al reiniciar el botón.

### Verificado
- Auditoría en hardware real: 2 loops completos con foto y vídeo en EMEET 4K
  (2× H.264 + H.265), IR 640×360 y genérica HD 1280×720: **38/38 OK**; 10 MP4
  válidos `yuv420p`, H.265 `hevc`, sin restos MKV/WAV, 0 procesos residuales,
  0 ERROR en log, 0 notificaciones de error (solo 10 de éxito); arranque inicial
  EMEET 4K listo en ~4.1 s y guard de grabación temprana activo.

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
