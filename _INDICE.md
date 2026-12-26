# 📷 Cámara EMEET SmartCam S600 — Hub del tema

Hogar canónico de B.I.O.R. Cam para la EMEET S600, Orange Pi/RK3588 y equipos
x86_64 como ASUS ROG con Bazzite.
**Siempre trabajar este tema desde aquí:**
`~/Documentos/B.I.O.R./5. PROJECTS/CAMARA_EMEET_S600/` (código + AppImage + docs, todo junto).

---

## 📄 Documentación (subcarpeta `docs/`)

- **🎬 [Presentación B.I.O.R. Cam · HTML con narración en tu voz (GitHub Pages)](https://carlosmontejo99.github.io/biro-cam/B.I.O.R._Cam_v2.13.0_Presentacion.html)**
  — [portada de presentaciones](https://carlosmontejo99.github.io/biro-cam/) ·
  [fuente HTML en el repo](./docs/B.I.O.R._Cam_v2.13.0_Presentacion.html) ·
  y **[PDF 16:9](./docs/B.I.O.R._Cam_v2.13.0_Presentacion.pdf)** — **13 diapositivas**:
  multi-cámara, núcleo Rust `bior-cam-engine`, CLI 100 % `bior-cam-ctl`, Kinect
  completo, **bypass RGA y arquitectura dual RK3588/x86_64**, **Modo Seguridad e IA
  en el borde**, UX/bitrates, bugs corregidos, matriz 34/34 + actualización 108/108,
  ENF experimental y hoja de ruta concreta. La narración usa la voz
  `carlos-montejo` de OmniVoice Studio (botón Narración / tecla N) en 12 de 13
  diapositivas (falta solo la voz de la nueva de Seguridad).
- **[README v2.13.5](../README.md)** y **[CHANGELOG](../CHANGELOG.md)** — novedades,
  compatibilidad multi-cámara, Rust, CLI y correcciones.
- **[Evaluación técnica, nivel e impacto de B.I.O.R. Cam v2.9](./docs/EVALUACION_E_IMPACTO_BIOR_CAM_v2.9.md)**
  — valoración histórica del nivel de ingeniería e impacto (v2.9).
- **[Bitácora: Diagnóstico, Arreglos y Plan](./docs/Cámara%20EMEET%20S600%20—%20Diagnóstico,%20Arreglos%20y%20Plan%20(Bitácora).html)**
  — causa raíz del colapso (bug RGA >4GB), arreglos con rutas exactas, verificación,
  recuperación manual y roadmap. Abrir en navegador.
- **docs/EMEET S600 WEBCAM.pdf** — manual/ficha de la webcam.

## 💻 Código (en esta misma carpeta)

- `packaging/kinect_audio.c` / `kinect-audio` — helper nativo del micrófono Kinect (NUI Audio, mezcla cruda 4 mic → WAV 16 kHz mono 16-bit); opción `🛰️ Micrófono Kinect (array)` en el selector; firmware local `~/.libfreenect/audios.bin` no redistribuido (`packaging/install_kinect_audio_firmware.sh`).
- `enf` en app/motor — análisis ENF opt-in: casilla `📡 Análisis ENF (experimental)`, estado en panel, `bior-cam-ctl enf on|off|status`; `bior-cam-engine enf analyze|compare` en Rust puro; sidecar `<video>.enf.json` con WAV `pre_aac_wav` retenido hasta terminar (timeout 60 s).
- `tools/enf/` — **prototipo ENF (Electric Network Frequency)** en Python+NumPy
  (sin SciPy): `enf_analyze.py`, `enf_compare.py`, `enf_report.py` (HTML+SVG con
  traza y heatmap), `test_enf.py` (8/8) y `README.md`. Opt-in post-grabación,
  60 Hz México, armónicos 60/120/180/240, estados honestos `ok` /
  `insufficient_signal` / `no_audio`; sin tocar AppImage ni validación atómica.
- `camara_s600.py` — **panel de control Qt/PySide6 v2.13.5**: multi-cámara UVC + Xbox 360
  Kinect (libfreenect), mpv embebido, CLI 100 % vía socket JSON y servidor de control.
  Detecta y usa **`bior-cam-engine`** (Rust, repo `carlosmontejo99/bior-cam-engine`) con
  fallback Python en cada operación.
- **AppImages v2.13.5:** `dist/Biro-Cam-x86_64.AppImage` (194 MB) y
  `dist/Biro-Cam-aarch64.AppImage` (172 MB) — incluyen panel, engine Rust, libfreenect,
  PySide6, OpenCV, libzbar y RKNNLite/YOLOv5 (aarch64).
- Lanzador en el menú: `~/.local/share/applications/biro-cam.desktop` → "B.I.O.R. Cam"
  (`~/.local/bin/biro-cam`); Kinect: `packaging/install_kinect_udev.sh`.
- Reconstruir: `bash packaging/build_appimage.sh` (entorno conda `camara-s600-build`).
- Re-registrar en el menú: `bash packaging/install_desktop.sh`.

## 🛠️ Otros archivos del sistema (fuera de B.I.O.R., no mover)

- `~/.local/share/applications/org.gnome.Snapshot.desktop` — **arreglo de la Cámara por
  defecto** (fuerza decode por software, evita el RGA).
- `~/.config/mpv/scripts/sistema_camara.lua` — app mpv mejorada (zoom/foco/timer/galería).
  Respaldo original: `sistema_camara.lua.bak-20260615`.
- `~/.local/share/applications/camara-4k.desktop` — visor mpv "EMEET 4K Carlos".

---

## ✅ Estado del roadmap

| Paso | Estado | Nota |
|------|--------|------|
| 0 · Diagnóstico + bitácora | ✅ | Bug RGA >4GB identificado y documentado |
| 1 · Arreglar Cámara por defecto | ✅ | Override `org.gnome.Snapshot.desktop` (decode software) |
| 1b · Probado en la práctica | ✅ | Foto tomada sin colgar el sistema (15-jun) |
| 2 · Mejorar app mpv | ✅ | `sistema_camara.lua` con controles nativos |
| 3 · Panel Qt/PySide6 | ✅ | `camara_s600.py` |
| 4 · Empaquetar AppImage aarch64 | ✅ | `dist/Biro-Cam-aarch64.AppImage` (141 MB), en el menú |
| 5 · Consolidar en 5. PROJECTS | ✅ | Todo en esta carpeta (16-jun) |
| 6 · Vídeo incrustado en la ventana | ✅ | mpv `--wid` (xcb/XWayland); cámara dentro del panel |
| 7 · Pulido | ✅ | Atajos, recordar ajustes (QSettings); pantalla completa retirada |
| 8 · Zoom + grabación + icono | ✅ | Zoom `video-zoom`; grabación `stream-record`→MP4; logo en barra GNOME; Fotos/Vídeos |
| 9 · Guardado robusto v2.2 | ✅ | Marca de tiempo corregida; FFmpeg se valida y conserva originales si falla |

## 🔜 Próximas funciones (pendientes, sin prisa)

- ✅ ~~🎙️ Grabación de audio personalizada~~ **HECHO (16-jun):** selector de micrófono en la UI
  (Sin audio / integrada OPi / K66 / cámara EMEET, por defecto el de la cámara). Al grabar,
  captura audio en paralelo con `ffmpeg -f pulse -i <source>` (independiente de la cámara que
  tiene mpv) y al detener mezcla vídeo+audio → MP4 (`h264_rkmpp` + `aac`). Verificado end-to-end.
- ⚙️ **Optimización de recursos:** el decode software a 4K es pesado; evaluar preview a menor
  resolución vs captura a 4K, hilos de mpv, uso de CPU/RAM.
- ✅ ~~Refresco al volver a la ventana~~ **HECHO (16-jun):** al reactivar la ventana se recarga
  el stream (`changeEvent`/`ActivationChange` → `loadfile`), quitando el retraso acumulado de la
  cámara en vivo mientras estuvo oculta. NO se hace durante la grabación.
- ✅ ~~Bloqueo de controles al grabar~~ **HECHO (16-jun):** resolución y micrófono se deshabilitan
  mientras se graba (evita romper la grabación por accidente).
- ✅ ~~Encuadre + efectos + layout~~ **HECHO (16-jun):** guía de composición (Tercios / Áurea)
  por OSD — solo visual, NO sale en foto (`screenshot video`) ni en vídeo. Efectos (B/N, Sepia,
  Vívido, Cálido, Negativo) por filtro `vf` de mpv → se ven en preview y foto, y se aplican a la
  grabación al convertir (`-vf` + `h264_rkmpp`). Layout: `addStretch` final para que no se
  repartan los controles al maximizar.
- ✨ **Otras pulidas futuras:** recordar tamaño/posición de ventana, afinar preset poca luz, etc.

## 🔑 Datos técnicos clave

- Cámara: EMEET SmartCam S600, USB UVC 4K, `328f:00ad`, `/dev/video0`.
- Formatos MJPEG: 4K30 · 1440p30 · **1080p60** · 720p60 · 480p30.
- Controles v4l2 nativos: zoom_absolute (0-100), brillo/contraste/saturación/gamma/ganancia,
  autofoco + focus_absolute, auto_exposure.
- ⚠️ **Nunca** decodificar esta cámara con el plugin GStreamer `rockchipmpp` (hardware) →
  dispara el bug RGA >4GB y cuelga el kernel. Siempre software (mpv `--hwdec=no` o
  `GST_PLUGIN_FEATURE_RANK=...:NONE`).
- 🎬 **Vídeo incrustado:** mpv se embebe en el QWidget con `--wid`. Requiere X11 → la app
  corre en **xcb/XWayland** (`QT_QPA_PLATFORM=xcb`). El plugin xcb necesita
  `libxcb-cursor.so.0` (no está en el sistema): se bundlea en la AppImage automáticamente.

## Corrección v2.2 · 21-jun-2026

- La marca de fecha/hora ya no inserta sus `:` dentro de la sintaxis de `drawtext`; usa un
  archivo de texto temporal, válido tanto en grabación normal como en modo seguridad.
- La conversión normal invoca FFmpeg con argumentos estructurados, comprueba el resultado y
  solo borra MKV/WAV después de crear un MP4 válido.
- El modo seguridad ahora detecta si FFmpeg falla y no anuncia falsamente «Vídeo guardado».
- Si el codificador RKMPP no puede inicializarse, ambos modos reintentan automáticamente con
  `libx264`/`libx265` por software; así el archivo se conserva sin depender del estado de MPP.

_Última actualización: 2026-08-13 — B.I.O.R. Cam v2.11.0_

## Corrección v2.3 · 21-jun-2026

- Seguridad ya no alterna `/dev/video0` entre OpenCV, FFmpeg y mpv: el kernel fallaba al
  reservar memoria DMA UVC y terminaba perdiendo el dispositivo.
- La detección usa capturas internas de mpv y `stream-record`; una sola conexión a la cámara.
- Seguridad usa exactamente la resolución normal seleccionada.
- Preview con caché reducida, descarte de cuadros atrasados y FPS de exposición estable.

## Corrección v2.4 · 21-jun-2026

- Las capturas del detector alternan archivos y esperan confirmación de mpv antes de leer;
  elimina los JPEG truncados (`Premature end of JPEG file`).
- Seguridad lee la respuesta IPC real al iniciar `stream-record` y muestra su causa exacta.
- Limpia explícitamente el estado de una grabación normal antes de armar seguridad.
- En 4K espera hasta 4.5 segundos y confirma la propiedad antes de declarar un fallo.

## Corrección v2.5 · 21-jun-2026

- Un evento de movimiento mantiene un único clip mientras continúe la actividad; ya no crea
  grabaciones nuevas cada 10 segundos ni satura el conversor.
- Todo fallo detiene inmediatamente el FFmpeg de audio y elimina MKV/WAV incompletos.

## Corrección v2.6 · 10-jul-2026

- Grabación normal confirma que `stream-record` fue aceptado antes de mostrar REC.
- Las fuentes PulseAudio se validan y FFmpeg debe seguir activo antes de anunciar audio.
- Audio estéreo PCM 48 kHz con compensación del instante real de inicio; salida AAC 160 kbps.
- Salida atómica `*.procesando.mp4`: el destino final aparece únicamente tras pasar FFprobe.
- FFprobe exige vídeo, duración válida y audio cuando este fue solicitado.
- H.264 se etiqueta `avc1`; H.265 se etiqueta `hvc1` para mayor compatibilidad.
- Grabación normal y Seguridad comparten el mismo conversor validado.
- Seguridad espera la conversión anterior para no competir por el codificador RKMPP.
- Al cerrar durante una grabación, la aplicación finaliza y valida el clip antes de salir.
- Pipeline físico verificado en RK3588: H.264/H.265 RKMPP, AAC y decodificación RKMPP.
- Recuperación automática del flujo una vez si mpv conserva la ruta pero deja de escribir.
- Estado persistente visible en el panel lateral, botón y overlay nativo sobre el vídeo.

## Corrección v2.7 · 10-jul-2026

- Se corrige el comando de verificación de PulseAudio usando `pactl list short sources` (evitando el comando inexistente `get-source-info` que provocaba que la app siempre creyera que el micro no estaba disponible).
- Se implementa `clean_env()` para aislar todas las llamadas a subprocesos externos (`ffmpeg`, `ffprobe`, `pactl`, `v4l2-ctl`, `mpv`, `xdg-open`, `paplay`, `notify-send`) de las variables de entorno de la AppImage (como `LD_LIBRARY_PATH`), previniendo errores de carga de librerías incompatibles.
- Se restablece la redirección de errores a `subprocess.PIPE` en `ffmpeg` de audio para capturar y mostrar detalles en la barra de estado en caso de fallos.

## Corrección v2.8 · 10-jul-2026

- **Solución a grabaciones a 1080p 60fps aceleradas (250 FPS):** Se fuerza la tasa de fotogramas del vídeo de salida (`-r <fps>`) durante la conversión de FFmpeg, obteniendo el valor exacto de la resolución activa seleccionada (por ejemplo, 60 FPS para 1080p/720p o 30 FPS para 4K). Esto evita que FFmpeg interprete incorrectamente la tasa de cuadros de los paquetes MJPEG de mpv y prevenga el efecto de cámara rápida y desincronización de audio.

## Actualización Kinect + NPU · 14-jul-2026

- Kinect solo aparece cuando `libfreenect` detecta el dispositivo físico; apagado seguro del hilo/libusb.
- Seguridad detecta personas con YOLOv5 en la NPU RK3588 y cae a HOG/CPU si el runtime falla.
- AppImage incluye RKNNLite 2.3.2 y el modelo RKNN validado sobre hardware real.
- Se recuperan conversiones interrumpidas y se rechazan MP4 cuya duración resulte truncada.
- El constructor ya no cierra una AppImage que se encuentre en ejecución.

## Actualización v2.11.0 · 13-ago-2026 · Modo QR + Escáner de documentos

- **Modo QR («📱 QR» / tecla Q):** detecta códigos QR en vivo usando el mismo
  motor de captura interna de mpv que Seguridad (una sola conexión a la UVC, sin
  riesgo del bug DMA). Resalta el QR con una caja verde, muestra el contenido en
  un banner y ofrece **Copiar**, **Abrir URL** y **Guardar QR** (recorte a
  resolución real en `~/Imágenes/Camera/QR`).
- **Modo Escáner («📄 Escanear» / tecla E):** detecta el borde de la página en
  vivo (Canny + contorno + approxPolyDP), la endereza con `getPerspectiveTransform`
  sobre el frame a resolución real, y la guarda con acabado **B/N automático** o
  **Color natural** en `~/Imágenes/Camera/Escaner`, o la copia al portapapeles.
- Los modos son excluyentes entre sí y con Seguridad; mientras están activos se
  bloquean foto/grabación/resolución para evitar estados rotos. `Esc` sale.
- Sin dependencias nuevas (usa `cv2.QRCodeDetector` + numpy ya bundleados);
  AppImage reconstruido en aarch64 y regenerado en x86_64 por GitHub Actions al
  pushear el tag `v2.11.0`.
- **Corrección QR + fluidez (13-ago):** el preview de QR/Escáner ahora baja a
  720p por filtro `vf scale` de mpv (sin reiniciar el stream), pasando de ~2-4 a
  ~10 fps; al capturar un documento, el `vf` se retira un instante para guardar
  el enderezado a resolución completa. La detección QR es multiescala
  (`INTER_AREA`) y corrige el chequeo de puntos `pts.shape[1]>=4` que impedía
  aceptar QRs decodificados; si el detector ve patrones sin decodificar, el
  banner guía: «aleja o centra un poco el código».
- **QRs estilizados (13-ago, v2.11.0):** el detector clásico de OpenCV no puede
  leer QRs con logo o de color (p. ej. el QR rojo de YouTube). Se añadió un
  fallback con **zbar** (`pyzbar`, sin nuevas dependencias de Python pesadas:
  `libzbar.so.0` va bundleada dentro del AppImage y se instala `libzbar0` en el
  runner de GitHub Actions para ambas arquitecturas). La cadena queda:
  OpenCV multiescala primero (rápido) → si no decodifica, zbar. Así el QR de
  YouTube (`https://m.youtube.com/`) se detecta y los B&W siguen siendo
  instantáneos.
- **Escáner de notas adhesivas + panel compacto (13-ago):** la detección de
  documento ya no depende solo del contraste en grises: baja el mínimo de área
  a 2%, prueba dos umbrales de Canny, acepta rectángulos rotados (notas con
  esquinas redondeadas) y añade una pasada por color HSV (amarillo/naranja) que
  enmarca la nota adhesiva incluso sobre fondos claros. El panel de controles
  se compactó (márgenes y espaciado menores) y los botones **QR / Escanear** y
  su panel de resultados se movieron arriba, justo bajo el selector de
  dispositivo:   al detectar un QR, el enlace y sus botones aparecen sin tener
  que bajar la barra.
- **Ergonomía + zoom real (13-ago, v2.11.3):**
  - Los botones **QR / Escanear** y su panel de resultados se reubicaron
    **debajo de la fila Fotos/Vídeos** (QR no es la herramienta principal);
    al entrar en un modo o detectar un QR, el panel hace **auto-scroll** para
    mostrar el resultado sin bajar la barra a mano.
  - La app **arranca en pantalla completa** (`F11` alterna).
  - El **panel lateral es redimensionable** (splitter arrastrable, 340–560px):
    ya no queda un ancho fijo que deje espacio muerto; puedes encogerlo para
    dar más sitio al vídeo.
  - El **zoom digital ahora se hornea en la foto y en el vídeo**: se implementa
    con un filtro `crop+scale` en el `vf` de mpv (no el `video-zoom` de salida,
    que no se capturaba), y al convertir la grabación a MP4 se replica el mismo
    filtro. Foto y MP4 salen con el zoom aplicado (1x–3x).
- **Cambio de resolución fiable (13-ago, v2.11.4):** al bajar la resolución y
  volver a subirla, el vídeo podía quedarse en negro (sobre todo en x86_64).
  Ahora `change_resolution` verifica con `video-params` que el stream volvió a
  cargar con el tamaño pedido; si no, reintenta la recarga (hasta 3 veces) y
  como último recurso reinicia mpv por completo (equivale al arranque, que sí
  carga). Se muestra un aviso «Cambiando resolución…» durante el proceso.
  Verificado en aarch64 con el ciclo 720p→4K→1080p→4K.

## Rescate Fase 0 · 2026-12-25 (maha-g16, x86_64)

- **Síntoma:** desde el menú GNOME la app no abría. Causa raíz: el `.desktop`
  apuntaba a `dist/Biro-Cam-x86_64.AppImage` y `dist/` no existía en la copia
  canónica; además `python3 camara_s600.py` falla en Bazzite (sin PySide6/cv2).
- **Arreglos:** lanzador `~/.local/bin/biro-cam` (AppImage si existe; si no,
  fuente con env `biro-cam-build-x86`) + `.desktop` reapuntado y validado;
  logging rotativo a `~/.local/share/bior-cam/bior-cam.log` con excepthook
  (los `except: pass` ya no dejan la app fallando en silencio) y esperas al
  cerrar los procesos ffmpeg de audio/medidor VU.
- **Duplicado eliminado (2026-12-25):** la copia de `Apps_y_Software/CAMARA_EMEET_S600`
  se eliminó tras verificar que el canónico está en GitHub con todo su historial; liberó 102 MB.
- **Syncthing:** `build/` y `dist/` de este proyecto excluidos en `.stignore`
  del vault (~1.5 GB de AppDir no deben ir a la tablet/Orange Pi).
- **Pendiente (Fase 1, decisión de Carlos):** extraer a Rust solo el núcleo de
  procesos (enumeración V4L2 por identidad + grabación atómica + supervisión);
  la GUI PySide6/mpv se queda en Python (política `RUST-MIGRACION-BIO.md`).

## Fase 1 Rust · 2026-12-25 (maha-g16) — engine integrado

- **`bior-cam-engine`** (`~/Proyectos/bior-cam-engine/`, binario en
  `~/.local/bin/`): enumera cámaras (sysfs + captura + ruta estable by-id),
  modos MJPG/YUYV reales, controles V4L2 (get/set/lista), mics, sonda/validación
  ffprobe y conversión/grabación atómica validadas. 9 tests unitarios.
- **Panel integrado** (commit `c3e393c`): `camara_s600.py` localiza el engine
  (`$BIOR_CAM_ENGINE` → PATH → `usr/bin` del AppImage) y lo usa en
  `list_camera_devices`, `camera_modes`, `v4l2_set/set_batch/get/details`,
  `list_mics`, `_media_is_valid`, `_media_duration` y la conversión de
  grabaciones; sin engine, cae a la implementación Python anterior
  (equivalencia verificada función a función el 2026-12-25).
- **Empaquetado:** `AppRun` añade `usr/bin` al PATH y `build_appimage.sh`
  bundlea el binario si existe en `~/.local/bin` o `~/Proyectos/.../target`
  (si no, fallback Python). El CI del panel compila el engine desde el repo
  `bior-cam-engine` en cada arquitectura y lo bundlea (verificado el
  2026-12-25 en las AppImages x86_64 y aarch64 de CI).
- **Pendiente:** grabar con el engine desde el panel si se quiere (hoy el
  panel graba vía mpv y convierte con el engine); decisión sobre mediapipe
  dentro del bundle (~200 MB). Build ARM64 del engine: resuelto vía CI del
  repo `carlosmontejo99/bior-cam-engine` (artefacto `bior-cam-engine-aarch64`
  verificado; copia local en `~/Proyectos/bior-cam-engine/bior-cam-engine-aarch64`
  lista para `scp` a la Orange Pi).
- **Corrección rango de color (2026-12-25, probando hardware real):** las
  cámaras MJPEG genéricas entregan full-range (`yuvj420p`); `-pix_fmt yuv420p`
  a secas NO convierte el rango y el MP4 salía `yuvj420p/pc` pese a la
  promesa del README. Fix en engine (`record`/`convert`) y fallback Python:
  añadir `-color_range tv` (swscale convierte pc→tv y etiqueta `yuv420p/tv`;
  en fuentes tv/unknown no altera). Detectado porque `validate --strict-pix`
  del engine rechazó la grabación de la cámara genérica de prueba.

## Kinect completo + control CLI 100% · 2026-12-25 (maha-g16)

- **libfreenect 0.7.5 + freenect.so** compilados dentro del env de build con
  `packaging/build_libfreenect.sh` (también en CI, ambas arquitecturas); viaja
  en la AppImage (conda-pack lo incluye). Sin permisos USB da
  `LIBUSB_ERROR_ACCESS`: instalar una vez con sudo
  `bash packaging/install_kinect_udev.sh` (regla 90-kinect.rules para
  045e:02ad/02ae/02b0). El panel ahora verifica permisos antes de lanzar
  KinectWorker y muestra un aviso claro en vez de fallar.
- **Control CLI total:** `ControlServer` (QLocalServer, socket
  `$XDG_RUNTIME_DIR/bior-cam-ctl-<uid>.sock`, 0600) dentro del panel +
  `Panel.ctl_dispatch` con todos los comandos; cliente en Rust
  `bior-cam-engine ctl ...` + symlink `bior-cam-ctl` (dentro de la AppImage
  en `usr/bin`). Subcomando nuevo `photo` en el engine (captura JPEG headless).
  Verificado headless: status/devices/get/set/zoom/effect/mirror/grid/
  timestamp/bitrate/mic/photo_quality/codec/timer/fullscreen/preset/kinect
  status,tilt,view,on (aviso udev)/security/scan/quit.
- **Kinect E2E real (2026-12-25):** regla udev instalada
  (`/etc/udev/rules.d/90-kinect.rules`, nodos USB 045e:02ad/02ae/02b0 → 666).
  libfreenect abre el dispositivo, LED/motor responden, RGB 640×488,
  profundidad 640×480 uint16, IR y split/PiP vía `bior-cam-ctl kinect ...`;
  grabación Kinect por CLI → MP4 h264 `yuv420p/tv` validado (2.2 s). Dos bugs
  reales corregidos: (1) vista dividida fallaba al concatenar RGB 640×488 con
  depth 640×480 (`np.hstack`) y perdía frames de grabación → resize previo;
  (2) cerrar la app justo tras «detener» antes de los 800 ms de
  `_finish_recording` dejaba el MKV huérfano → contador `_finish_pending`
  incluido en `closeEvent`/`_wait_then_close`. CI run 51862788602 verde con
  libfreenect en x86_64 y aarch64.
- **Fuga de mpv al cerrar (2026-12-25, detectada midiendo RAM):** el wrapper
  flatpak/bwrap moría antes que su hijo `mpv-bin`, dejando un huérfano de
  ~290 MB reteniendo `/dev/video*`. Fix: mpv se lanza con
  `start_new_session=True`, helper `Panel._stop_mpv()` (IPC quit + espera +
  `os.killpg` TERM/KILL del grupo) usado en cierre, cambio de cámara y
  reinicios; verificado que tras `quit` no quedan procesos y el nodo V4L2
  queda libre. Consumo medido en 1080p30 (laptop): panel Python ~180 MB RSS
  + mpv ~290 MB RSS (decodificación software `--hwdec=no`); engine Rust
  one-shot ~5 MB RSS y 5–80 ms (`validate` incluye ffprobe ~80 MB).
- **Matriz de pruebas reales 2026-12-25 (4 cámaras):**
  - Engine headless: 14/14 OK — integrada 1080p/480p, IR 640×360@15,
    Kinect gspca 1280×1024→sale 640×480, genérica 720p15/480p25; fotos y
    MP4 `yuv420p/tv` validados.
  - GUI por CLI (cambio de cámara y resolución, foto y vídeo): integrada
    1080p/480p, genérica 720p15/480p25, IR 360p15 y Kinect libfreenect RGB
    pasan foto + vídeo; Kinect requiere ~2–4 s de espera tras el cambio.
    Registros: 0 WARNING/ERROR en la pasada final; `journalctl -k` sin errores
    `uvcvideo`/USB (solo `gspca_kinect: Invalid magic` benigno del nodo gspca).
  - **Bugs corregidos durante la matriz:** (a) mpv flatpak 0.42 (`flatpak run`)
    dejaba de responder al IPC al reproducir (ao/pipewire) → `_mpv_candidates`
    lanza `bin/mpv` del flatpak por `bwrap` manual usando el runtime real de
    la metadata (26.08) y la extensión GL NVIDIA del driver (620.85.02);
    (b) `ctl resolution` con el mismo índice recargaba el stream e IR moría →
    no-op; (c) nodo V4L2 `gspca` del Kinect (y10b) oculto de la lista (Kinect
    va por libfreenect); (d) ffmpeg del engine con `-nostdin`.
- **Control de motor Kinect (2026-12-25):** botones **▲ Subir / ▼ Bajar**
  (±5°, rango ±27°) añadidos dentro de `kinect_panel` — solo se muestran con
  Dispositivo = Xbox 360 Kinect; además `bior-cam-ctl kinect up [deg]` /
  `down [deg]` (incrementales con clamp) y `status.kinect` expone
  `panel_visible`/`tilt_buttons_visible`. Verificado en aislado (botones hijos
  de kinect_panel oculto por defecto; up7→7, up100→27, down100→−27).
- **EMEET S600 re-conectada (2026-12-25):** nodo `/dev/video5` (by-id
  `usb-EMEET_EMEET_SmartCam_S600_A250314000802430-video-index0`); modos
  4K30, 1440p30, 1080p60, 960p30, 720p60, 576p60, 480p30… La matriz del
  engine detectó que foto/vídeo salían **siempre 640×480** porque ffmpeg sin
  `-input_format mjpeg` negocia YUYV y la EMEET cae a 640x480. Fix engine:
  autodetección MJPG>YUYV>GREY en `photo`/`record`, opción `--format`, y
  `probe`/`validate` ahora incluyen `video_width/video_height` (commit
  engine `f1816f5`). Matriz EMEET engine: **10/10 con dimensiones reales**
  (4K 3840×2160, 1440p, 1080p60, 720p60, 480p30; fotos + MP4 `yuv420p/tv`).
  Ojo: `video9` pasó a ser el nodo gspca del Kinect tras la re-enumeración
  USB; el panel usa rutas by-id/by-path y filtra `driver=kinect`.
- **Timestamp + mpv flatpak sin drawtext (2026-12-25):** el mpv flatpak 0.42
  no trae el filtro `drawtext` (`No such filter: 'drawtext'`); con timestamp
  ON, aplicar `vf` al cambiar resolución mataba mpv (y dejaba colgado
  `_res_change_busy`, por lo que EMEET no cambiaba tamaño y
  `_verify_resolution` lanzaba `IndexError` al cambiar de cámara). Fix
  (commit `0bd1ec9`): `mpv_supports_drawtext()` con caché; si falta, no se
  incluye drawtext en `_vf_chain` y el timestamp se estampa en la foto con
  OpenCV (en vídeo lo estampa ffmpeg del sistema al convertir); guarda de
  índice/índice actual en `_verify_resolution` y reset de `_res_change_busy`
  en `_on_device_changed`. Verificado en fuente: timestamp ON + integrada
  480p foto 640×480; EMEET 1080p60 foto 1920×1080; 720p60 foto 1280×720 y
  vídeo 720p `yuv420p/tv` válido; 0 errores en log. CI run 51873392484.
- **Dos bugs más de la matriz EMEET (2026-12-25, commits `28cd80b` panel y
  `abdd38e` engine):**
  1. **H.265 roto al convertir:** con códec H.265 (`libx265`) el engine ponía
     `-tag:v avc1` → ffmpeg «Tag avc1 incompatible with output codec id
     (hev1)» → fallaba el MP4 y el panel caía al reintento H.264 **sin
     filtros** (perdía timestamp/efecto/zoom y el H.265). Fix: `hvc1` si
     `encoder.starts_with("hevc") || encoder.contains("265")` (engine) y
     fallback Python; test añadido. Verificado: `hevc, hvc1` válido.
  2. **MKV vacío intermitente (591 B, «Grabación vacía»)** con la genérica
     720p y otras: `--framedrop=vo --video-sync=display-desync
     --video-latency-hacks=yes` en mpv 0.42 con `vo=gpu`+`--wid` hacían que
     `stream-record` escribiera solo cabecera (1ª grabación bien, siguientes
     vacías; con `--vo=null` 8/8). Fix: quitar esos tres flags (se mantiene
     caché mínima de baja latencia). Bucle de 8 grabaciones: 8/8 (antes 1/8).
  3. **IR (formato `gray`) con MKV vacío siempre:** con `vo=gpu`/`gpu-next`
     el stream-record de mpv 0.42 no escribe paquetes para la cámara IR
     (587 B); con `--vo=x11` (software, trivial a 640×360@15) graba 6.4 MB
     fiables. Fix (`19fdd84`): `--vo=x11` solo cuando `CAM_INPUT_FORMAT ==
     "gray"`; resto de cámaras siguen con `vo=gpu` (x11vk/x11egl).
     **Matriz final AppImage (run 51877714422, commit `19fdd84`): 34/34 OK** —
     integrada 1080p/480p, genérica 720p15/480p25, IR 360p15, EMEET
     4K30/1080p60/720p60/480p30 y Kinect: foto + vídeo H.265 (`hevc`)
     `yuv420p/tv` validados con timestamp ON, 0 restos y 0 WARNING/ERROR.
     Botones Kinect en la AppImage: `panel_visible/botones_visibles=false`
     con integrada, `true` con Kinect; `kinect tilt 0→up 7→7→up→12→up 100→27→
     down 100→−27→tilt 0`; 0 errores. `dist/` actualizado (x86_64 194 MB /
     aarch64 172 MB del CI 51877714422), ambos verificados por dentro.
- **Release v2.13.0 (2026-12-25):** bump `VERSION=v2.13.0`, README
  reescrito (Rust `bior-cam-engine`, CLI `bior-cam-ctl`, Kinect completo,
  tabla de cámaras compatibles, correcciones, ajustes), `CHANGELOG.md` nuevo,
  AppStream con release 2.13.0, workflow de release con notas automáticas,
  descripción/topics de GitHub actualizados; commit `29e7623`, tag `v2.13.0`
  → CI run 51882123565 construye y publica GitHub Release con x86_64/aarch64.
- **Fix desfase/arranque EMEET 4K + UI (v2.13.1, 2026-12-25):** visor con
  `--video-sync=desync` (sin `framedrop`/`latency-hacks`), verificación de
  fotogramas reales (`video-params` + `time-pos`) tras cada `launch_mpv` con
  reinicio automático de mpv (3 intentos), espera de fin del grupo mpv y
  liberación de V4L2 antes de reabrir, guard `_video_ready` para foto/grabación
  (GUI/CLI), conversión sin notificaciones de error repetidas, etiquetas
  `_clean_camera_label()` y colores semánticos. Auditoría hardware real: 2 loops
  × EMEET 4K H.264/H.265 + IR + genérica HD con foto/vídeo: **38/38 OK**, 10 MP4
  válidos, 0 notificaciones de error, 0 restos, 0 procesos; arranque inicial
  EMEET 4K ~4.1 s. Commit `2cddf4e`, tag `v2.13.1` → CI run 51902688348
  **success**; Release v2.13.1 con assets `Biro-Cam-x86_64.AppImage`
  (202,942,968 B) y `Biro-Cam-aarch64.AppImage` (179,681,800 B), notas en
  español; `dist/` actualizado y launcher reinstalado; smoke AppImage x86_64
  v2.13.1 OK (EMEET 4K ~5.6 s, H.265 4K, foto 4K, 0 restos).
- **Presentación (docs, commit `74f6e3b`):** integradas ilustraciones 05 Kinect
  y 06 grabación atómica + callout origen 15-jun-2026 (RGA) en slide 2, PDF
  regenerado; creado guion plano para Gemini
  `docs/B.I.O.R._Cam_v2.13.0_Presentacion_Texto_Gemini.md`; KB NotebookLM
  actualizada en `para_notebooklm/01_NOTEBOOKLM_KNOWLEDGE_BASE.md`. Pendiente:
  revisión editorial con Gemini y propuesta de bloques v2.9 (entregada a Carlos,
  sin editar aún el deck).
- **v2.13.2 (2026-12-25):** fix del guard `_video_ready` que bloqueaba `bior-cam-ctl record start` con Xbox 360 Kinect (ahora solo aplica a cámaras mpv; Kinect foto 640×488 y vídeo H.264 640×480 `yuv420p` OK). Matriz completa AppImage x86_64 v2.13.2: **108/108 OK** en 23 modos UVC (EMEET 10, FHD 8, IR 1, genérica HD 4) — cambio de formato + foto con dimensiones exactas + vídeo `yuv420p` en cada modo; 23 notificaciones de éxito, 0 críticas, 0 ERROR, 0 restos. Commit `6e2a268`, tag `v2.13.2`, CI run 51903698470 success; Release v2.13.2 con ambos assets (mismos tamaños 202,942,968 / 179,681,800 B, hashes nuevos), notas en español; `dist/` y launcher actualizados. Sin formatos eliminados.
- **v2.13.3 (2026-12-25):** micrófono Kinect NUI Audio con helper nativo `kinect-audio` bundleado (WAV 16 kHz mono crudo de 4 micrófonos; `cancelled` no sirve para ENF); opción de micrófono en app solo si Kinect+helper; firmware `audios.bin` local en `~/.libfreenect/` (no en repo/AppImage); ENF tools banda ±0.5 Hz y resultados reales (integrada ok 14.40 dB 59.9655 Hz; genérica ok 24.73 dB 59.9644 Hz; Kinect ok 17.05 dB 60.0186 Hz; EMEET insufficient 0.27). Commit `ad7b98b`, tag `v2.13.3`, CI run 51911724547 success; Release v2.13.3 assets 202,947,064 / 179,685,896 B; AppImage x86_64 verificada Kinect+micro Kinect → MP4 `hevc` 640×480 + AAC 16 kHz mono y ENF `ok` 14.85 dB; `kinect-audio` presente, `audios.bin` ausente, rpath `$ORIGIN/../lib`; `dist/` y lanzador actualizados. Genérica 349c:3307 no enumerada al cierre (se vio 6 s a las 23:18 y se desconectó): prueba pendiente al reconectar.
- **v2.13.4 (2026-12-26):** análisis ENF opt-in integrado en app y motor Rust (`src/enf.rs`, FFT radix-2 propia, paridad exacta con tools/enf). Casilla persistente + `bior-cam-ctl enf on|off|status`; hook no bloqueante tras publicar MP4, retiene WAV con timeout 60 s y borra al terminar; estado `ENF: ok X dB · cob Y` / `señal insuficiente` / `sin audio` / `error`; fallo ENF no afecta MP4 ni notificaciones. Verificado fuente y AppImage x86_64 v2.13.4 (Kinect+mic Kinect 15 s: MP4 `hevc`+AAC intacto, sidecar `pre_aac_wav` ok cobertura 0.67 SNR 11.54 dB; en fuente 1.0/16.06 dB; 0 críticas; WAV borrado); Rust vs Python idénticos en 6 casos; `cargo test` 10/10; tools 8/8. Commit engine `f290f6c`; panel commit `0b0c8fd`, tag `v2.13.4`; CI run 51914634260 builds OK (release job colgado, cancelado; release creado manualmente con artifacts de CI); assets x86_64 203,041,272 B / aarch64 179,767,816 B; `dist/` y lanzador actualizados; rpath limpio.
- **v2.13.5 (2026-12-26):** botón `📄 Abrir reporte ENF` tras análisis correcto (genera `<video>.enf.html` con `enf_report.py` bundleado en `usr/share/biro-cam/enf_report.py` y lo abre) + `bior-cam-ctl enf report` headless; `enf status` con `report_ready`. Verificado fuente y AppImage x86_64 v2.13.5 (Kinect+mic Kinect 15 s: MP4 `hevc`+AAC intacto, sidecar cov 1.0 SNR 13.01 dB, reporte HTML OK, WAV borrado, 0 críticas). Commit `0fdce90`, tag `v2.13.5`, CI run 51916680925 success (release también); assets x86_64 203,049,464 B / aarch64 179,771,912 B; `dist/` y lanzador actualizados. Genérica 349c:3307 sigue sin enumerarse; pendiente al reconectar.
