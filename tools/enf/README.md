# ENF · Prototipo B.I.O.R. Cam (Electric Network Frequency)

Analizador **opt-in post-grabación** de la huella de frecuencia de la red
eléctrica en el audio de una grabación local. México: **60 Hz nominal**;
se analizan armónicos **60, 120, 180 y 240 Hz** (configurable con
`--nominal-hz`/`--harmonics`) y se normaliza el armónico con mejor SNR a escala
de 60 Hz.

Implementado en **Python + NumPy únicamente** (sin SciPy ni dependencias
pesadas; ffmpeg/ffprobe del sistema para decodificar solo el audio). Es la
**fase de prototipo/validación en `tools/`**: no toca la validación atómica, el
hilo Qt ni la AppImage.

## Uso

```bash
# Analizar un WAV PCM 48 kHz (pre-AAC) o un MP4/MKV con AAC
python3 tools/enf/enf_analyze.py Video.mp4
# -> Video.mp4.enf.json (por defecto <archivo>.enf.json)

python3 tools/enf/enf_analyze.py grabacion.wav \
  --nominal-hz 60 --window-s 10 --hop-s 1 --band-hz 0.5 \
  --snr-min-db 10 --min-coverage 0.5 --out mi.enf.json

# Reporte HTML autocontenido con SVG (traza + heatmap tiempo × armónico)
python3 tools/enf/enf_report.py mi.enf.json --out mi.enf.html

# Fase 2: comparación cruzada entre dos sidecars
python3 tools/enf/enf_compare.py a.enf.json b.enf.json --out compare.json

# Pruebas con verdad sintética conocida + controles negativos
python3 tools/enf/test_enf.py
```

Requisitos: Python 3 con `numpy` (probado con numpy 1.26.4 y 2.4.2),
`ffmpeg`/`ffprobe` en `PATH`. No requiere red.

## Estados y salida

- `status: "ok"`: cobertura de ventanas válidas ≥ `--min-coverage`.
- `status: "insufficient_signal"`: señal baja o clip demasiado corto
  (`reason: "low_snr_or_coverage"` / `"sin_ventanas_validas"` / `"too_short"`).
  Se reporta honestamente; no se inventan frecuencias ni discontinuidades.
- `status: "no_audio"`: el archivo no contiene pista de audio; sale limpio
  (código 0) y escribe el sidecar con `series: []`.
- `status: "error"`: archivo inexistente/ilegible o error de decodificación
  (código 2).

El sidecar JSON incluye: `schema_version`, `tool`, `generated_at`, `input`
(ruta, tamaño, SHA-256, metadatos ffprobe), `source_stage`
(`pre_aac_wav` para WAV PCM o `encoded_media` para MP4/MKV/AAC),
`nominal_hz`, `harmonics_hz`, `harmonic_used`, `snr_db` (mediana de ventanas
válidas), `coverage_ratio`, `series` (`[t_seg, freq_hz, snr_db]` con `null`
en ventanas sin señal; `freq_hz` normalizada a la fundamental),
`series_harmonic_hz`, `per_harmonic`, `windows` (detalle auditable por ventana
y armónico), `discontinuities` (anomalías candidatas, `review_only: true`),
`summary` (mediana, MAD, rango, IC 95% exploratorio por bootstrap de bloques
móviles), `analysis_params` y `limitations`.

### Definiciones de métricas (explícitas)

- **Decodificación:** solo audio (`-vn`), mono, remuestreado/decimado a
  `fs_analysis=1000 Hz` con el remuestreador de ffmpeg. No se decodifica vídeo.
- **STFT:** ventana Hann, `window_s=10 s`, `hop_s=1 s`, `nfft` con zero-padding
  (≥8× la ventana, mínimo 32768) para interpolar el pico.
- **Pico:** máximo de potencia en `[h - band_hz, h + band_hz]` con
  `band_hz=0.5` (±0.5 Hz; configurable hasta ±1 Hz); refinamiento sub-bin por **interpolación parabólica sobre
  log-potencia**; picos a ≤2 bins del borde de banda se marcan inválidos
  (`edge`).
- **SNR (dB):** `10·log10(P_ventana_linea / (PSD_ruido_por_bin · N_bins))`
  donde el ruido es la media de potencia de la banda fuera del lóbulo principal
  (exclusión `min(0.8·band_hz, max(2.5/T, 4·df))`) y la ventana de línea es
  `±max(2/T, 2·df)` alrededor del pico. Es una SNR de banda integrada, no una
  SNR de pico único.
- **Ventana válida:** `snr_db ≥ snr_min_db` (defecto **10 dB**), sin borde.
  `coverage_ratio = ventanas_válidas / ventanas_totales`.
- **Normalización:** `freq_hz_serie = f_pico_armónico / (armónico / nominal_hz)`;
  `harmonic_used` es el armónico que más veces resultó el de mejor SNR
  (desempate por mediana de SNR). `series` usa el mejor armónico por ventana;
  `per_harmonic` y `windows` conservan todos los armónicos.
- **T_center:** `t_seg` es el centro de la ventana en segundos.
- **Fase:** proyección compleja de la línea al inicio de cada ventana; el
  residual de fase entre ventanas consecutivas descuenta el avance esperado
  `2π·f_media·dt`.
- **Discontinuidades:** detección robusta por armónico (mediana + MAD,
  `robust_z=6`) de saltos de frecuencia (`|Δf| ≥ jump_min_hz=0.005 Hz`) o
  residuales de fase (`|Δφ| ≥ 1.0 rad`); se agrupan episodios dentro de
  `max(1.5·hop, 0.5·ventana)` porque la ventana STFT suaviza la transición, y
  se reportan armónicos de soporte. **Son solo anomalías para revisión manual;
  no prueban edición ni autenticidad.**
- **Bootstrap:** IC 95% exploratorio de la mediana con bootstrap de bloques
  móviles (bloque=3 ventanas, 1000 réplicas, semilla fija) porque las ventanas
  solapadas están autocorrelacionadas; no es una fecha ni un veredicto.

### Convención de `enf compare`

`r(lag) = corr(A(t), B(t + lag))` sobre la rejilla común, con las series
normalizadas y **detrend lineal** por serie en el solapamiento. `lag_s > 0`
significa que la traza de **B está retrasada respecto a A** en ese tiempo (hay
que adelantar B para alinearla). Reporta `max_correlation`, `lag_s`,
`overlap_s`, `n_samples_overlap`, correlación cruda en el mejor lag y
prominencia fuera de ±2 s. No prueba sincronía absoluta ni autenticidad.

## Pruebas y resultados reales (2026-12-25)

`test_enf.py`: **8/8 PASS** con Python 3.12/numpy 1.26 y Python 3.13/numpy 2.4:
- tono sintético 60.03 Hz + 4 armónicos + ruido: mediana 60.0300 Hz, desviación
  ~1e-5 Hz, SNR ~41 dB, `harmonic_used=120 Hz`, cobertura 1.0;
- FM conocida (60 ± 0.02 Hz, periodo 20 s): correlación >0.9 y RMSE <0.004 Hz;
- corte sintético con salto de frecuencia y fase (18 s): detecta episodios
  `frequency_jump` (soporte 4 armónicos, centro ~18.1 s) y `phase_jump`
  (soporte 3 armónicos, centro ~18.25 s), ambos `review_only`;
- ruido blanco sin red: `insufficient_signal`, cobertura ≤0.25, sin
  discontinuidades;
- clip de 2 s: `insufficient_signal` `too_short`;
- MP4 sin audio: `no_audio`, salida limpia;
- nominal 50 Hz configurable: recupera 50.02 Hz;
- `enf_compare` reconstruye retraso sintético de 3.0 s (`r≈0.996`, `lag=3.0`)
  y el reporte HTML se genera autocontenido.

**Grabaciones reales (25 s, WAV PCM 48 kHz estéreo, micrófonos capturados por
ALSA directo — misma señal de micrófono; la app no se modificó):**

| Micrófono | Estado | Cobertura | SNR mediana | Armónico usado | Frecuencia normalizada |
|---|---|---|---|---|---|
| Integrada laptop (PCH ALC285) | `ok` | 1.0 | 14.40 dB | 120 Hz | 59.9655 Hz |
| Genérica HD UVC (mic USB) | `ok` | 1.0 | 24.73 dB | 60 Hz | 59.9644 Hz |
| Kinect Xbox 360 (NUI Audio, mezcla cruda de 4 micrófonos) | `ok` | 1.0 | 17.05 dB | 60 Hz | 60.0186 Hz |
| EMEET SmartCam S600 (ALSA card 3) | `insufficient_signal` | 0.27 (4/15 ventanas) | 12.69 dB en las 4 válidas | — | — |

Los valores de Kinect corresponden a 25 s capturados con el helper nativo
`kinect-audio` (WAV PCM 16 kHz mono 16-bit). El Kinect requiere el firmware
`audios.bin` en `~/.libfreenect/` (extraído localmente de la actualización de
Xbox 360 con `packaging/install_kinect_audio_firmware.sh`; no se redistribuye
en el repo ni en la AppImage). La salida `cancelled` de libfreenect suprime el
zumbido y resultó inservible para ENF; se usa la mezcla cruda de los 4
micrófonos.

K66 USB no estaba conectado durante la prueba. La EMEET muestra una línea débil/intermitente en 60 Hz: con el umbral de
cobertura 0.5 solo 4 de 15 ventanas superan el umbral (cobertura 0.27), así que
se reporta `insufficient_signal` sin forzar detección. En Orange Pi/K66/otras
condiciones de acoplamiento debe repetirse la medición.

## Lo que NO hace (límites honestos)

- **No** usa ni finge una base histórica de la red eléctrica mexicana: no hay
  fechas estimadas ni porcentajes de autenticidad. Sin referencia local
  explícita solo se obtiene traza, cobertura, SNR y anomalías a revisar.
- **No** afirma que un archivo sea real, falso, editado o generado por IA
  (OmniVoice u otra) a partir de ENF; SNR bajo ⇒ `insufficient_signal`.
- **No** implementa ENF visual (parpadeo de luz a 120 Hz): queda para un
  experimento futuro separado (interferencia de anti-flicker 60 Hz,
  iluminación DC y movimiento).
- **No** sustituye peritaje forense ni cadena de custodia; la deriva del reloj
  de muestreo del dispositivo puede desplazar la frecuencia.
- **No** se llama desde el hilo principal de Qt ni bloquea la publicación del
  MP4; en esta fase es un CLI post-grabación. Si se integra en la app, debe ser
  un proceso separado y su fallo no puede afectar la conversión validada.

## Integración futura (no incluida en esta fase)

1. Portar el analizador a `bior-cam-engine` en Rust (`rustfft` o DFT estrecha
   con decimación) como `bior-cam-engine enf analyze|compare`, midiendo impacto
   en tamaño del binario (~942 KB actual) y CPU.
2. Hook opcional en `_poll_conversion` **después** de `os.replace` del MP4: si
   el usuario activa ENF, conservar el WAV `pre_aac_wav` hasta que un
   subproceso desacoplado termine (timeout + limpieza), sin bloquear la UI ni
   la notificación de vídeo listo.
3. Visualización opcional con el reporte HTML/SVG ya incluido; nada de
   gráficos decorativos.

## Rigor tomado de `3. Science_Personal/Bioinformatica_Metodologias`

- Cero hand-waving: cada resultado tiene métrica, ventana y parámetros.
- Delimitación epistemológica: solo se reporta lo medido; `insufficient_signal`
  y `no_audio` son estados de primera clase.
- Trazabilidad total: hash SHA-256, ffprobe, parámetros, detalle por ventana y
  armónico, lista de exclusiones.
- Controles positivos/negativos y matriz decisional (AC vs ruido; sintético con
  corte vs sin corte), doble certificación (frecuencia + fase/soporte
  multi-armónico, que siguen siendo solo indicios para revisión).
- Incertidumbre por bootstrap de bloques móviles en lugar de confianza fingida.

## Integración en la app (v2.13.4)

El panel incluye la casilla opt-in `📡 Análisis ENF (experimental)` y el motor
Rust `bior-cam-engine enf analyze|compare` (`src/enf.rs`) con paridad numérica
con este prototipo. Al publicar el MP4 validado, la app lanza el análisis en un
proceso separado sobre el WAV `pre_aac_wav`, conserva el WAV hasta terminar
(timeout 60 s) y escribe `<video>.enf.json`; el panel muestra el estado ENF y
un fallo de ENF no afecta al MP4 ni a las notificaciones normales. Este script
Python sigue siendo la referencia/oráculo de pruebas y genera el reporte HTML
autocontenido.
