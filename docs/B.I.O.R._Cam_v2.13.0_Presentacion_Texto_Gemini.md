# B.I.O.R. Cam v2.13.0 — Guion de presentación (texto plano para revisión de redacción con Gemini)

> Contexto para Gemini: revisa y mejora la redacción en español (clara, directa, con energía, sin inventar datos técnicos ni cambiar cifras). Mantén el orden de 11 diapositivas. Devuelve por diapositiva: (a) textos visibles de la diapositiva y (b) guion hablado de 15–25 s.

## Diapositiva 1 — Portada
**Kicker:** Presentación · 25 de diciembre de 2026
**Título:** B.I.O.R. Cam v2.13.0
**Subtítulo:** Multi-cámara UVC + Xbox 360 Kinect, núcleo en Rust y control total por CLI. Una sola app para EMEET S600, integrada FHD/IR, genéricas y Kinect — en laptop y Orange Pi.
**Badges:** Rust · bior-cam-engine · CLI 100 % · bior-cam-ctl · Kinect RGB/IR/Depth · 5 cámaras probadas
**Firma:** MC Carlos Montejo Dávila · B.I.O.R.
**Narración:** Bueno, esto es B.I.O.R. Cam versión dos punto trece. Cinco cámaras, un núcleo en Rust, control total por línea de comandos y Kinect completo. Lo que empezó como una app para la EMEET S600 ahora es una suite multi-cámara para laptop y Orange Pi. Vamos directo al grano.

## Diapositiva 2 — El reto y la solución
**Kicker:** Por qué existe
**Título:** El reto y la solución
**El problema:** Las apps genéricas piden YUYV sin comprimir y saturan el bus USB. En RK3588, GStreamer rockchipmpp despierta el bug RGA > 4 GB y tumba el kernel. Cada cámara trae formatos, resoluciones y controles distintos. Kinect necesita libfreenect y permisos udev; el mpv de Flatpak rompía el IPC.
**La solución B.I.O.R. Cam:** MJPEG forzado + visor mpv por software (sin RGA). Núcleo Rust que entiende V4L2, modos, controles y medios. Selector multi-cámara con rutas estables by-id/by-path. Kinect por libfreenect bundleado + CLI 100 % vía socket JSON.
**Origen · 15-jun-2026:** GNOME Snapshot con el plugin rockchipmpp disparó el bug del RGA > 4 GB al segundo disparo y colgó el kernel de la Orange Pi; ese día nació B.I.O.R. Cam.
**Narración:** El problema era claro: las apps de cámara normales piden vídeo sin comprimir, saturan el USB y en la Orange Pi despiertan el bug del RGA que tumba el kernel. Y encima cada cámara habla distinto. La solución: MJPEG, decodificación por software en mpv, lógica propia en Rust y un selector que se adapta a cada cámara.

## Diapositiva 3 — Cámaras compatibles y probadas
**Kicker:** Multi-cámara real
**Título:** Cámaras compatibles y probadas
**Tabla:** EMEET SmartCam S600 (328f:00ad) 4K30·1440p30·1080p60·720p60·480p30·360p60; Integrada FHD Shinetech (3277:0051) 1080p30·720p30·600p30·480p30…; Integrada IR (3277:0051) gray 640×360@15; Genérica HD UVC (349c:3307) 720p15·800×480@20·640×480@25·320p25; Xbox 360 Kinect (045e:02ae) RGB 640×480·IR·profundidad·Split·PiP; OBS Virtual Camera no capturable (se ignora).
**Nota:** Cualquier webcam UVC Linux con MJPG/YUYV/GREY funciona: el motor autodetecta formato y modos. Los nodos no capturables o redundantes (como el nodo gspca y10b del Kinect) se filtran. Rutas estables by-id/by-path: no importa la numeración /dev/videoN.
**Narración:** Mira la compatibilidad real. La EMEET S600 nos da cuatro K a treinta, mil cuatrocientos cuarenta a treinta, mil ochenta a sesenta, setecientos veinte a sesenta y cuatrocientos ochenta. La integrada entrega Full HD y su cámara infrarroja. La genérica va de setecientos veinte a quince hasta cuatrocientos ochenta. Y el Kinect da color, infrarrojo y profundidad. Cualquier webcam UVC con MJPG, YUYV o gris también entra.

## Diapositiva 4 — Núcleo Rust: bior-cam-engine
**Kicker:** El corazón de procesos
**Título:** Núcleo Rust: bior-cam-engine
**Datos:** ~940 KB binario · ~1 400 líneas Rust · 10 tests unitarios · ~5 MB RSS · 5–80 ms
**Cámaras y controles:** devices · modes · controls · get · set · mics · doctor
**Medios:** probe · validate (ffprobe, ancho/alto, píxel, audio) · convert atómico · photo headless
**Grabación y control:** record atómico validado · ctl cliente del socket · alias bior-cam-ctl
**Nota:** El panel delega en el engine con fallback Python equivalente en cada punto: si el binario falta, todo sigue funcionando. El pipeline valida con ffprobe antes de publicar (*.procesando.mp4 → rename atómico) y garantiza yuv420p + rango TV.
**Repositorio:** github.com/carlosmontejo99/bior-cam-engine
**Narración:** El corazón de los procesos está en Rust: bior cam engine. Menos de un megabyte, mil cuatrocientas líneas, diez pruebas y unos cinco megas por consulta. Enumera cámaras por identidad, detecta modos, controla V4L2, valida con ffprobe, convierte y graba de forma atómica. Y si falta, el panel cae a Python sin romper nada.

## Diapositiva 5 — Control CLI al 100 %: bior-cam-ctl
**Kicker:** Todo el panel por línea de comandos
**Título:** Control CLI al 100 %: bior-cam-ctl
**Ejemplos:** status · device "EMEET" · resolution 2 · photo · record start/stop · zoom 25 · scan qr start · kinect up 5 · quit
**Socket JSON local:** $XDG_RUNTIME_DIR/bior-cam-ctl-<uid>.sock · permisos 0600 · una línea JSON por petición.
**Todo el panel:** Estado, dispositivos, resolución, V4L2, foto, grabar, zoom, efectos, espejo, rejilla, timestamp, bitrate, micro, códec, duración, presets, escáner QR/documentos, seguridad y Kinect.
**Cliente en Rust:** bior-cam-ctl es alias de bior-cam-engine ctl; cualquier lenguaje puede hablar el socket directamente.
**Narración:** Y ahora sí: control total por línea de comandos con bior cam ctl. El panel abre un socket JSON local y desde terminal o desde cualquier script cambias de cámara, resolución, tomas foto, grabas, ajustas zoom, lanzas el escáner o mueves el Kinect. Todo lo que ves en la ventana se maneja por CLI.

## Diapositiva 6 — Kinect Xbox 360 completo
**Kicker:** Plug and play con libfreenect
**Título:** Kinect Xbox 360 completo
**Libfreenect bundleado:** libfreenect 0.7.5 + freenect.so compilados en el entorno y dentro de la AppImage. Regla udev incluida: 045e:02ad / 02ae / 02b0 → 0666. Si faltan permisos, la app avisa claro antes de fallar.
**5 vistas en vivo:** Color (RGB) · Infrarrojo (IR) · Profundidad · Dividido (Split) · Miniatura (PiP). La vista IR/profundidad funciona incluso en oscuridad total.
**Motor ±27° · solo Kinect:** Slider de inclinación y botones ▲ Subir / ▼ Bajar (±5°) dentro del panel Kinect. Con otra cámara seleccionada, todo el bloque y los botones desaparecen.
**LED · tracking · foto · vídeo:** LED frontal (0–6), tracking corporal NPU/GPU, fotos con el frame de la vista activa, grabación Kinect en H.264/H.265 y CLI kinect up/down/tilt/led/view/snapshot.
**Nota:** El nodo V4L2 gspca redundante del Kinect (formato y10b) se oculta: Kinect va siempre por libfreenect.
**Narración:** Kinect completo: compilamos libfreenect y lo metimos en la AppImage. Vistas color, infrarrojo, profundidad, dividida y miniatura. Motor de inclinación con botones subir y bajar que solo aparecen cuando eliges Kinect. LED, seguimiento corporal, fotos y grabación. Una regla udev y listo: plug and play.

## Diapositiva 7 — Grabación y conversión robustas
**Kicker:** Cero archivos rotos
**Título:** Grabación y conversión robustas
**Publicación atómica:** Grabación temporal → validación con ffprobe (vídeo, duración, audio si se pidió, píxel) → *.procesando.mp4 → rename atómico. Si falla, se conservan MKV/WAV.
**Códecs correctos:** H.264 (libx264 / h264_rkmpp) con tag avc1; H.265 (libx265 / hevc_rkmpp) con tag hvc1. Bitrate configurable y audio AAC 48 kHz.
**Universal en reproductores:** Siempre yuv420p + -color_range tv + +faststart: las MJPEG full-range ya no salen yuvj420p.
**Timestamp sin sustos:** Si mpv trae drawtext, se quema en el visor; si no (flatpak 0.42), se detecta, se omite del vf y la foto se estampa con OpenCV mientras el vídeo lo lleva por ffmpeg.
**EMEET:** el engine autodetecta input_format (MJPG > YUYV > GREY). Sin eso, ffmpeg negociaba YUYV y la EMEET caía silenciosamente a 640×480.
**Narración:** Grabar ya no es una lotería. Todo pasa por un archivo temporal que se valida con ffprobe antes de publicarse atómicamente. H.264 y H.265 salen con su etiqueta correcta, siempre en yuv420p con rango televisión, listos para cualquier reproductor. El timestamp se quema en la foto o en el vídeo, aunque el mpv de Flatpak no tenga drawtext.

## Diapositiva 8 — Cacería de bugs y correcciones
**Kicker:** Encontrados con hardware real
**Título:** Cacería de bugs y correcciones
**Arranque, red y mpv:** App no abría: .desktop apuntaba a AppImage inexistente → lanzador + dist reconstruido. Errores silenciosos → log rotativo + excepthook. mpv flatpak 0.42 sin IPC al reproducir → bin/mpv por bwrap manual, runtime real 26.08 y GL NVIDIA del driver. Fuga de mpv huérfano (~290 MB) al cerrar → sesión propia + killpg.
**Medios, Kinect y cámaras:** MJPEG full-range → yuvj420p; corregido con -color_range tv. H.265 con tag avc1 → fallaba y caía a H.264; corregido a hvc1. Timestamp ON + mpv sin drawtext tumbaba mpv → detección + estampado OpenCV. MKV vacío intermitente → quitados flags framedrop/video-sync/latency-hacks. IR (gray) vacía → --vo=x11 solo para IR. EMEET siempre 640×480 → input_format MJPG automático. Kinect Split 488 vs 480, cierre con MKV huérfano, IndexError en verify_resolution → resueltos.
**Narración:** Y esta ronda fue una cacería de bugs. La app que no abría desde el menú, la EMEET que caía a seiscientos cuarenta por cuatrocientos ochenta, el H.265 que ponía la etiqueta equivocada, el mpv de Flatpak que se colgaba con IPC, la grabación que dejaba un MKV vacío, la cámara infrarroja que no grababa, la fuga de casi trescientos megas al cerrar. Todo encontrado probando hardware real y todo corregido.

## Diapositiva 9 — Verificación real
**Kicker:** Resultados medidos, no promesas
**Título:** Verificación real
**AppImage final 34/34:** Integrada 1080p/480p · genérica 720p15/480p25 · IR 360p15 · EMEET 4K30/1080p60/720p60/480p30 · Kinect RGB. Fotos y vídeos H.265 hevc yuv420p/tv con timestamp ON.
**Engine Rust 14/14 + 10/10:** 14/14 en cámaras UVC/IR/Kinect gspca y 10/10 en EMEET con dimensiones reales (3840×2160, 2560×1440, 1920×1080@60, 1280×720@60, 640×480).
**Botones Kinect 0 → 7 → 12 → 27:** Ocultos con integrada; visibles solo con Kinect. up 100 → 27, down 100 → −27, tilt 0 → 0. 0 errores y 0 restos.
**Salud del sistema:** 0 WARNING/ERROR en bior-cam.log · 0 procesos residuales tras quit · journalctl -k sin errores ni resets USB/uvcvideo · CI verde en x86_64 y aarch64 · AppImages 194 MB x86_64 / 172 MB aarch64.
**Narración:** Los números no mienten. Treinta y cuatro de treinta y cuatro pruebas en la AppImage final con cinco cámaras, foto y vídeo en H.265 con timestamp. Catorce de catorce en el engine y diez de diez en la EMEET con dimensiones reales. Los botones del Kinect mueven el motor de siete a doce a veintisiete y menos veintisiete. Cero errores en el log, cero procesos colgados y el registro del kernel limpio.

## Diapositiva 10 — Instalación y uso
**Kicker:** De cero a cámara en un minuto
**Título:** Instalación y uso
**Pasos:** bash packaging/install_desktop.sh · Kinect (una vez, con sudo): bash packaging/install_kinect_udev.sh · biro-cam · bior-cam-ctl status/device/resolution/photo.
**Dónde queda todo:** AppImages en dist/ (x86_64 194 MB · aarch64 172 MB) · lanzador ~/.local/bin/biro-cam · ajustes ~/.config/BIOR/BiroCam.conf · log ~/.local/share/bior-cam/bior-cam.log.
**Laptop y Orange Pi:** Laptop validada 100 %. Orange Pi: copiar Biro-Cam-aarch64.AppImage del release y ejecutar el instalador; el engine ARM también va incluido.
**Repos y release:** github.com/carlosmontejo99/biro-cam · tag v2.13.0 · motor en github.com/carlosmontejo99/bior-cam-engine · DOI 10.5281/zenodo.21304061.
**Narración:** Instalar es simple: bajas la AppImage del release, ejecutas el instalador de menú y, si usas Kinect, aplicas la regla udev una vez. En la laptop ya está lista; para la Orange Pi tienes el binario aarch64 en la carpeta dist. Y si quieres automatizar, el mismo release incluye el engine y el cliente CLI.

## Diapositiva 11 — Cierre y próximos pasos
**Kicker:** Listo y publicado
**Título:** Cierre y próximos pasos
**Hecho:** Multi-cámara real, núcleo Rust, CLI 100 %, Kinect completo, grabación atómica y bugs corregidos. Release v2.13.0 publicado con AppImage x86_64 y aarch64.
**Siguiente:** Desplegar y probar la AppImage aarch64 en la Orange Pi; conectar cámaras nuevas y revisar matriz; seguir puliendo lo que aparezca.
**Recursos:** github.com/carlosmontejo99/biro-cam · github.com/carlosmontejo99/bior-cam-engine · CHANGELOG.md · _INDICE.md · DOI.
**Firma:** B.I.O.R. Cam v2.13.0 · 25 de diciembre de 2026 · MC Carlos Montejo Dávila · «las ideas ya no se archivan: se ejecutan».
**Narración:** En resumen: B.I.O.R. Cam dos punto trece está lista, publicada en GitHub con su release, su documentación y su núcleo Rust. Siguientes pasos: llevar la AppImage a la Orange Pi, seguir probando cámaras y pulir lo que salga. Gracias por acompañarme en esta presentación.
