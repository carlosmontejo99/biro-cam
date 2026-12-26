# B.I.O.R. Cam v2.13.5 — Panel UVC multi-cámara con núcleo Rust y soporte completo Kinect

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21304061.svg)](https://doi.org/10.5281/zenodo.21304061)

Aplicación profesional de control, grabación y escaneo para **múltiples cámaras**
en Linux: webcams UVC (integradas RGB/IR de laptops, USB genéricas, EMEET
SmartCam S600) y **Xbox 360 Kinect completo** (RGB, infrarrojo, profundidad,
motor y LED). Diseñada para la **EMEET SmartCam S600** y optimizada para
**Orange Pi 5 Max (RK3588, ARM64)** y equipos **x86_64** (Bazzite/Fedora,
Ubuntu), con AppImage autónoma para ambas arquitecturas.

Incluye un **núcleo de procesos en Rust** (`bior-cam-engine`) y **control total
por CLI** (`bior-cam-ctl`) sobre la aplicación abierta.

📽️ **Presentación**: **[Ver en el navegador (HTML con narración)](https://carlosmontejo99.github.io/biro-cam/B.I.O.R._Cam_v2.13.0_Presentacion.html)**
— 13 diapositivas con la voz de Carlos Montejo Dávila en OmniVoice ·
[Portada de presentaciones](https://carlosmontejo99.github.io/biro-cam/) ·
[PDF 16:9](docs/B.I.O.R._Cam_v2.13.0_Presentacion.pdf) ·
[fuente HTML en el repo](docs/B.I.O.R._Cam_v2.13.0_Presentacion.html) ·
[CHANGELOG](CHANGELOG.md).

---

## 🚀 Novedades v2.13.5

- **Reporte ENF desde la app:** tras completar el análisis, aparece el botón
  `📄 Abrir reporte ENF`; genera el HTML+SVG (traza + heatmap + tablas) con
  `enf_report.py` incluido en la AppImage y lo abre con `xdg-open`. También
  `bior-cam-ctl enf report` genera el HTML sin abrirlo (útil en scripts/headless).

---

## 🚀 Novedades v2.13.4

- **Análisis ENF opcional en la app:** casilla `📡 Análisis ENF (experimental)`
  en el panel (persistente, también `bior-cam-ctl enf on|off|status`). Tras
  publicar el MP4 validado y **sin bloquear** la UI ni la notificación normal,
  lanza `bior-cam-engine enf analyze` en un proceso separado usando el WAV
  `pre_aac_wav` (se conserva hasta terminar el análisis, con timeout 60 s y
  limpieza garantizada) y escribe `<video>.enf.json`. El panel muestra
  `ENF: ok 16.1 dB · cob 1.00`, `ENF: señal insuficiente`, `ENF: sin audio` o
  `ENF: error`; un fallo de ENF nunca afecta al MP4.
- **Motor Rust:** `bior-cam-engine enf analyze|compare` en Rust puro (FFT
  radix-2 propia, sin dependencias nuevas ni SciPy): multi-armónico
  60/120/180/240 Hz, banda ±0.5 Hz, `no_audio`/`insufficient_signal`,
  discontinuidades `review_only` y bootstrap de bloques móviles. Paridad
  numérica verificada con el prototipo Python (mismos SNR/cobertura/frecuencia
  y detección sintética).
- **Verificado:** grabación Kinect + micrófono Kinect 15 s con ENF activo →
  MP4 H.265+AAC intacto, sidecar `pre_aac_wav` `ok` cobertura 1.0 SNR 16.06 dB,
  WAV eliminado tras el análisis, 0 notificaciones críticas.

---

## 🚀 Novedades v2.13.3

- **Micrófono Kinect (NUI Audio):** helper nativo `kinect-audio` (libfreenect +
  libusb) que captura la mezcla cruda de los 4 micrófonos del Xbox 360 Kinect a
  WAV PCM 16 kHz mono 16-bit. En el selector de micrófono aparece
  `🛰️ Micrófono Kinect (array)` cuando el Kinect está conectado y el helper está
  disponible; funciona con la cámara Kinect (vídeo + audio) o como micrófono
  externo para cámaras UVC. Requiere el firmware `audios.bin` en
  `~/.libfreenect/` (no se redistribuye por licencia;
  `bash packaging/install_kinect_audio_firmware.sh`).
- **Verificado:** grabación Kinect 15 s → MP4 H.265 640×480 + AAC 16 kHz mono;
  ENF sobre el MP4 (`encoded_media`): `ok`, cobertura 1.0, SNR ~12–15 dB,
  armónico 120 Hz; Kinect audio directo 25 s: SNR 17.05 dB, cobertura 1.0,
  ~60.0186 Hz. Prototipo ENF en `tools/enf/` (8/8 pruebas).

---

## 🚀 Novedades v2.13.2

- **Kinect por CLI restaurado:** el guard `_video_ready` de `bior-cam-ctl record
  start` bloqueaba la grabación con Xbox 360 Kinect (que no usa mpv). Ahora el
  guard aplica solo a cámaras mpv; Kinect graba de nuevo vía CLI (foto 640×488
  en vista IR y vídeo H.264 `yuv420p` validados).

---

## 🚀 Novedades v2.13.1

- **Fin del desfase/arranque lento en EMEET 4K:** visor con `--video-sync=desync`
  (sin `--framedrop=vo` ni `--video-latency-hacks`), verificación de fotogramas
  reales (dimensión + `time-pos` avanzando) tras cada apertura o cambio de
  cámara, reinicio automático de mpv hasta 3 veces si la cámara no entrega
  vídeo, espera a que termine todo el grupo mpv antes de reabrir el nodo V4L2 y
  bloqueo de foto/grabación (GUI y CLI) hasta confirmar vídeo.
- **Conversión sin notificaciones fantasma:** si el MKV temporal desaparece se
  cancela con aviso suave, sin reintento de emergencia ni notificación crítica.
- **UI limpia y semántica:** etiquetas V4L2 normalizadas (`EMEET SmartCam S600`,
  `HD video`, `[IR / Infrarrojo]`), botones con color por función (foto azul,
  grabar rojo, QR teal, escanear violeta, seguridad ámbar/verde, guardar verde,
  Kinect violeta) y `🔒 Modo Seguridad` consistente.
- **Auditoría:** 38/38 comprobaciones en dos loops completos (EMEET 4K H.264/H.265,
  IR, genérica HD; foto + vídeo; 0 notificaciones de error, 0 restos, 0 procesos).

---

## 🚀 Novedades v2.13.0

### Núcleo Rust: `bior-cam-engine`
Nuevo binario Rust (~1 400 líneas, 10 tests unitarios, ~940 KB) que sustituye la
orquestación crítica de procesos del panel Python (con *fallback* Python
equivalente en cada punto):

- `devices` — enumeración V4L2 por identidad (sysfs, driver, IDs USB, ruta
  estable `by-id`/`by-path`, capacidad de captura).
- `modes` — modos reales MJPG/YUYV/GREY con fps y etiquetas.
- `controls` / `get` / `set` — rangos y ajuste V4L2 en vivo.
- `mics` — fuentes PulseAudio/PipeWire (sin monitores).
- `probe` / `validate` — ffprobe con `width/height`, códec, `pix_fmt`,
  `--strict-pix` (`yuv420p/tv`) y `--require-audio`.
- `convert` — MKV/WAV → MP4 atómico validado (H.264/H.265, `-color_range tv`,
  `+faststart`, tags `avc1`/`hvc1` correctos, filtros `--vf`, audio AAC).
- `record` — grabar → validar → publicar atómicamente (`*.procesando.mp4`).
- `photo` — captura JPEG headless con autodetección de formato (`--format`).
- `ctl` — cliente del socket de control del panel (alias `bior-cam-ctl`).
- `doctor` — comprobación de dependencias del sistema.

Repositorio del motor: <https://github.com/carlosmontejo99/bior-cam-engine>

### Control CLI al 100 %: `bior-cam-ctl`
El panel escucha en `$XDG_RUNTIME_DIR/bior-cam-ctl-<uid>.sock` (JSON por línea,
0600) y expone **todas** sus funciones:

```bash
bior-cam-ctl status | devices | modes | controls | get <c> | set <c>=<v>[,...]
bior-cam-ctl device <índice|texto> | resolution <índice|etiqueta>
bior-cam-ctl photo | record start|stop|status
bior-cam-ctl zoom <0..100> | effect <i|nombre> | mirror on|off | grid <i>
bior-cam-ctl timestamp on|off | bitrate <mbps> | mic <i|nombre|none>
bior-cam-ctl codec <libx264|libx265|...> | duration <i|texto> | photo_quality <i|texto>
bior-cam-ctl timer <i|texto> | preset lowlight|reset | fullscreen on|off|toggle
bior-cam-ctl open photos|videos | settings save | quit
bior-cam-ctl scan <qr|doc> start|stop|capture|save|discard|copy|open-url|save-qr|result
bior-cam-ctl enf on|off|status|report
bior-cam-ctl security on|off|status|sens <n>|cooldown <s>
bior-cam-ctl kinect status|on|off|tilt <deg>|up [deg]|down [deg]
bior-cam-ctl kinect led <0..6|nombre> | view <rgb|ir|depth|split|pip>
bior-cam-ctl kinect tracking on|off | snapshot [ruta]
```

### Kinect Xbox 360 completo
- **`libfreenect 0.7.5` + bindings Python** compilados dentro del entorno y
  bundleados en la AppImage (`packaging/build_libfreenect.sh`, también en CI
  x86_64/aarch64).
- Vistas **RGB, Infrarrojo, Profundidad, Dividido (Split) y Miniatura (PiP)**;
  la vista IR/profundidad funciona en oscuridad (emisor IR activo).
- **Motor de inclinación −27°…+27°** con botones **▲ Subir / ▼ Bajar** (±5°)
  y slider, **exclusivos de Kinect**: todo el bloque Kinect solo se muestra
  con `Dispositivo = 🛡️ Xbox 360 Kinect`.
- LED frontal, tracking corporal (NPU/GPU), foto y grabación Kinect.
- Regla udev incluida: `bash packaging/install_kinect_udev.sh` (045e:02ad,
  045e:02ae, 045e:02b0 → 0666).

### Compatibilidad multi-cámara (cambiables en caliente desde el panel o CLI)
Probado en hardware real con cambio de cámara y resolución, foto y vídeo H.265:

| Cámara | ID USB | Nodo / ruta | Modos reales |
|---|---|---|---|
| **EMEET SmartCam S600** | `328f:00ad` | `/dev/video5` (by-id EMEET S600) | 4K30, 1440p30, 1080p60, 1280×960@30, 720p60, 576p60, 800×600@30, 480p30, 360p60 |
| **Integrada FHD (Shinetech)** | `3277:0051` | `/dev/video1` | 1080p30, 720p30, 600p30, 480p30, 288p30, 240p30, 144p30, 120p30 |
| **Integrada IR** | `3277:0051` | `/dev/video3` | gray 640×360@15 |
| **Genérica HD UVC** | `349c:3307` | `/dev/video6` | 720p15, 800×480@20, 640×480@25, 320p25 |
| **Xbox 360 Kinect** | `045e:02ae` | libfreenect (RGB/IR/depth) | RGB 640×480, IR, profundidad, split/PiP |
| OBS Virtual Camera | — | `/dev/video0` | no capturable (se ignora) |

Cualquier webcam UVC Linux con MJPG/YUYV/GREY es compatible: el motor
autodetecta formato y modos; los nodos no capturables o redundantes (p. ej. el
nodo `y10b` de gspca del Kinect) se filtran automáticamente. Las rutas
estables `by-id`/`by-path` evitan depender de la numeración `/dev/videoN`.

### Correcciones de bugs y robustez
- **Arranque:** lanzador del menú apuntaba a un AppImage inexistente; se
  reconstruye y se instala con `packaging/install_desktop.sh` + `~/.local/bin/biro-cam`.
- **Logging:** log rotativo en `~/.local/share/bior-cam/bior-cam.log` +
  excepthook global (antes errores silenciosos con `except: pass`).
- **Rango de color:** MJPEG full-range salía `yuvj420p` → `-color_range tv`
  en engine y fallback; todo MP4 sale `yuv420p/tv` universal.
- **Kinect:** vista Split fallaba por alturas distintas RGB 488 vs depth 480
  (ahora se igualan); fuga de mpv (~290 MB) al cerrar corregida con sesión
  propia + `killpg`; cierre durante conversión ya no deja MKV huérfanos.
- **mpv flatpak:** el wrapper `flatpak run` dejaba de responder al IPC al
  reproducir (ao/pipewire) → el panel usa el `bin/mpv` real por `bwrap` manual
  con el runtime real de la metadata (26.08) y la extensión GL NVIDIA del
  driver instalado.
- **Timestamp:** mpv flatpak no incluye `drawtext`; se detecta y se estampa en
  fotos con OpenCV (en vídeo lo hace ffmpeg al convertir) sin tumbar mpv.
- **Resoluciones:** guardas en `_verify_resolution` y reset de estado al
  cambiar de cámara; EMEET cambia realmente 4K/1080p60/720p60/480p30.
- **H.265 (`libx265`):** tag `hvc1` correcto (antes `avc1` → fallaba el MP4 y
  caía al reintento H.264 sin filtros).
- **Grabación:** eliminados `--framedrop=vo --video-sync=display-desync
  --video-latency-hacks` (dejaban MKV vacío de forma intermitente con
  `vo=gpu`+`--wid`); la cámara IR (`gray`) usa `--vo=x11` (software, ligero a
  640×360@15) porque con `vo=gpu`/`gpu-next` el `stream-record` de mpv 0.42
  escribía MKV vacío.
- **EMEET:** el engine autodetecta `input_format` (MJPG > YUYV > GREY);
  sin `-input_format mjpeg` ffmpeg negociaba YUYV y la EMEET caía a 640×480.
- **Ajustes/empaquetado:** `build/` y `dist/` excluidos de Syncthing; poda de
  compiladores del bundle (586→353 MB local, ~194/172 MB en CI); doble copia
  del proyecto en cuarentena; guía de entorno de desarrollo corregida.

---

## 📸 Demostración Visual

| Interfaz Principal | Visor en Vivo y Panel de Control |
|:------------------:|:--------------------------------:|
| ![B.I.O.R. Cam Interface 1](docs/assets/biro_cam_app_preview_1.jpg) | ![B.I.O.R. Cam Interface 2](docs/assets/biro_cam_app_preview_2.jpg) |

| Captura de Alta Definición | Detección y Prueba de Cámara |
|:--------------------------:|:----------------------------:|
| ![Captura Feature 1](docs/assets/biro_cam_feature_shot1.jpg) | ![Captura Feature 2](docs/assets/biro_cam_feature_shot2.jpg) |

| Evaluación de Renderizado Nítido | Prueba de Enfoque y Exposición |
|:--------------------------------:|:------------------------------:|
| ![Captura Feature 3](docs/assets/biro_cam_feature_shot3.jpg) | ![Captura Feature 4](docs/assets/biro_cam_feature_shot4.jpg) |

| Muestra de Fotografía Capturada |
|:-------------------------------:|
| ![Muestra de Foto](docs/assets/biro_cam_photo_sample.jpg) |

---

## 🏗️ Arquitectura del Sistema

```mermaid
graph TD
    subgraph Frontend["GUI y CLI"]
        UI["Panel PySide6 / Qt6"]
        CLI["bior-cam-ctl (Rust) → socket JSON"]
        Preview["Visor mpv embebido (--wid, bwrap manual)"]
        Controls["Ajustes V4L2 en vivo"]
    end

    subgraph Rust["bior-cam-engine (Rust, 10 tests)"]
        DEV["devices / modes / controls"]
        MED["probe / validate / convert"]
        REC["record atómico validado / photo"]
        CTL["ctl (cliente socket)"]
    end

    subgraph Hardware["Entradas"]
        UVC["Webcams UVC: EMEET S600, integrada FHD/IR, genérica"]
        KIN["Xbox 360 Kinect (libfreenect 0.7.5 + udev)"]
        V4L2["Kernel V4L2 / USB"]
    end

    subgraph ScanEngine["Procesamiento"]
        ZBAR["pyzbar + OpenCV (QR, documentos, seguridad)"]
        FFMPEG["FFmpeg (H.264/H.265, AAC, yuv420p/tv)"]
    end

    UI --> Preview
    UI --> Controls --> V4L2
    CLI --> CLI_SOCK["Socket $XDG_RUNTIME_DIR/bior-cam-ctl-uid.sock"] --> UI
    UVC --> V4L2
    UVC --> Preview
    KIN --> libfreenect
    UI --> DEV --> V4L2
    UI --> MED --> FFMPEG
    UI --> REC --> FFMPEG
    Preview --> ZBAR
    UI --> KIN
```

- **GUI:** PySide6/Qt6 + mpv embebido (render por GPU en X11/XWayland; sin
  decodificación hardware para evitar el bug RGA >4 GB del RK3588) + OpenCV
  (QR, escáner de documentos, modo seguridad, filtros NPU/CPU) + Kinect vía
  libfreenect.
- **Núcleo de procesos:** `bior-cam-engine` (Rust) — el panel delega en él y
  cae a la implementación Python si no está disponible.
- **Control:** servidor JSON `ControlServer` en el panel + cliente Rust
  `bior-cam-ctl`.

---

## 💻 Ejecución y Desarrollo

- **Orange Pi 5 / RK3588:** `dist/Biro-Cam-aarch64.AppImage`
- **PC / Bazzite / Fedora / Ubuntu:** `dist/Biro-Cam-x86_64.AppImage`
- **Instalador de Menú GNOME:**
  ```bash
  bash packaging/install_desktop.sh
  ```
- **Kinect (una vez, requiere sudo):**
  ```bash
  bash packaging/install_kinect_udev.sh
  ```
- **Lanzador local:** `~/.local/bin/biro-cam` (usa AppImage si existe; si no,
  la fuente con el entorno conda `biro-cam-build-x86`).
- **Entorno de Desarrollo Python** (NO usar el `python3` del sistema en Bazzite):
  ```bash
  ~/miniforge3/envs/biro-cam-build-x86/bin/python camara_s600.py
  ```
- **Reconstruir libfreenect en el entorno:**
  ```bash
  CONDA_PREFIX=~/miniforge3/envs/biro-cam-build-x86 bash packaging/build_libfreenect.sh
  ```
- **Reconstruir AppImage:**
  ```bash
  ENV_NAME=biro-cam-build-x86 bash packaging/build_appimage.sh
  ```
  El CI (`.github/workflows/build.yml`) compila `bior-cam-engine` y
  `libfreenect` para x86_64 y aarch64 y los bundlea en ambas AppImages.

### Motor Rust (compilación limpia en Bazzite)

```bash
cd ~/Proyectos/bior-cam-engine
env -i HOME="$HOME" PATH="$HOME/.cargo/bin:/usr/bin:/bin" \
  CARGO_HOME="$HOME/.cargo" RUSTUP_HOME="$HOME/.rustup" LANG=C.UTF-8 \
  cargo build --release --locked
```

---

## ✨ Características

- **Multi-cámara:** selector de dispositivo; detección automática de modos,
  rutas estables y controles V4L2; perfiles por cámara en QSettings.
- **Kinect completo:** RGB/IR/profundidad/split/PiP, motor ±27° (botones
  ▲/▼ exclusivos de Kinect + slider), LED, tracking, foto y grabación;
  micrófono NUI Audio (array de 4 micrófonos) con helper `kinect-audio`
  (requiere firmware local `~/.libfreenect/audios.bin`).
- **Visor en vivo:** mpv embebido por GPU (x11vk/x11egl) o x11 para IR.
- **Grabación acelerada:** H.264/H.265 (RKMPP en RK3588, libx264/libx265 en
  PC), bitrate 1–50 Mbps, duración límite, audio AAC 48 kHz, validación
  atómica con `ffprobe` y `yuv420p/tv` universal.
- **Escáner QR y documentos:** pyzbar/OpenCV, enderezado, color natural/B&N.
- **Modo Seguridad:** detección de movimiento y personas (NPU/CPU).
- **6 guías de encuadre**, efectos, espejo, zoom digital horneado, timestamp,
  presets poca luz/reset.
- **CLI 100 %** (`bior-cam-ctl`) y modo headless (`bior-cam-engine`).
- **Atajos:** `Espacio`/`S` foto · `R` grabar · `Q` QR · `E` escáner ·
  `C` capturar página · `G` fotos · `V` vídeos · `F11` pantalla completa ·
  `Esc` salir de modos.

## 📁 Estructura de Guardado

| Contenido | Carpeta |
|---|---|
| Fotos | `~/Imágenes/Camera/` |
| Escaneos | `~/Imágenes/Camera/Escaner/` |
| QR | `~/Imágenes/Camera/QR/` |
| Vídeos MP4 | `~/Vídeos/Camera/` |
| Seguridad | `~/Vídeos/Camera/Seguridad/` |
| Ajustes | `~/.config/BIOR/BiroCam.conf` |
| Log | `~/.local/share/bior-cam/bior-cam.log` |

## 🧠 Justificación Técnica

Las apps genéricas de Linux (Cheese, GNOME Snapshot) fallan con webcams 4K
(EMEET S600) en RK3588 porque: (1) piden YUYV y saturan el bus USB (la EMEET
requiere MJPEG); y (2) al usar GStreamer `rockchipmpp`, el motor RGA tiene MMU
de 32 bits y corrompe memoria en equipos con >4 GB, provocando *kernel panic*.
**B.I.O.R. Cam** fuerza MJPEG, decodifica en software por mpv (`--hwdec=no`),
controla la cámara por `v4l2-ctl` y reserva el codificador hardware
(`h264_rkmpp`/`hevc_rkmpp`) solo para la compresión final.

## 📋 Bitácora

Las incidencias y soluciones históricas (v2.2–v2.12.1: colapso RGA, visor
incrustado, audio, guardado atómico, escáner, QR, zoom real, cambio de
resolución fiable) se conservan en `_INDICE.md` y en el historial de git.
La v2.13.x añade lo descrito arriba; el detalle técnico de cada corrección
está en [`CHANGELOG.md`](CHANGELOG.md).
