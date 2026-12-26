/*
 * kinect-audio — captura del arreglo de 4 micrófonos del Xbox 360 Kinect
 * (NUI Audio) usando libfreenect y lo guarda como WAV PCM 16-bit mono 16 kHz.
 *
 * Uso:
 *   kinect-audio --out /ruta/audio.wav [--duration seg] [--firmware-dir DIR] [--shift N]
 *
 * - --duration 0 (defecto): graba hasta SIGINT/SIGTERM (la app lo detiene así).
 * - --shift N (defecto 10): ganancia digital fija dividiendo la mezcla cruda
 *   de los 4 micrófonos (int32) entre 2^N, con saturación a int16. Evita AGC
 *   y recorta solo si hay sobrecarga. No usa la salida "cancelled" de
 *   libfreenect, que suprime el zumbido de red y es casi silenciosa.
 * - --firmware-dir DIR: define LIBFREENECT_FIRMWARE_PATH antes de init.
 *   Si no se indica, libfreenect busca audios.bin en $HOME/.libfreenect/,
 *   $LIBFREENECT_FIRMWARE_PATH, ./, /usr/local/share/libfreenect y
 *   /usr/share/libfreenect (el firmware no se redistribuye con B.I.O.R. Cam).
 *
 * Salida: WAV PCM mono 16 kHz 16-bit; cabecera actualizada al cerrar.
 */
#include <libfreenect.h>
#include <libfreenect_audio.h>

#include <errno.h>
#include <math.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

static FILE *g_wav = NULL;
static volatile sig_atomic_t g_stop = 0;
static volatile unsigned long long g_samples = 0;
static int g_shift = 10;
static char g_error[512] = "";

static void on_signal(int sig) {
    (void)sig;
    g_stop = 1;
}

static double mono_seconds(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + (double)ts.tv_nsec / 1e9;
}

static void write_u32_le(unsigned char *p, uint32_t v) {
    p[0] = (unsigned char)(v & 0xff);
    p[1] = (unsigned char)((v >> 8) & 0xff);
    p[2] = (unsigned char)((v >> 16) & 0xff);
    p[3] = (unsigned char)((v >> 24) & 0xff);
}

static void write_u16_le(unsigned char *p, uint16_t v) {
    p[0] = (unsigned char)(v & 0xff);
    p[1] = (unsigned char)((v >> 8) & 0xff);
}

static int write_wav_header(FILE *f) {
    unsigned char h[44];
    memset(h, 0, sizeof(h));
    memcpy(h + 0, "RIFF", 4);
    write_u32_le(h + 4, 0);             /* se actualiza al cerrar */
    memcpy(h + 8, "WAVE", 4);
    memcpy(h + 12, "fmt ", 4);
    write_u32_le(h + 16, 16);           /* PCM fmt chunk size */
    write_u16_le(h + 20, 1);            /* PCM linear */
    write_u16_le(h + 22, 1);            /* mono */
    write_u32_le(h + 24, 16000);        /* sample rate */
    write_u32_le(h + 28, 32000);        /* byte rate = 16000 * 2 */
    write_u16_le(h + 32, 2);            /* block align */
    write_u16_le(h + 34, 16);           /* bits per sample */
    memcpy(h + 36, "data", 4);
    write_u32_le(h + 40, 0);            /* data size, se actualiza al cerrar */
    return fwrite(h, 1, sizeof(h), f) == sizeof(h) ? 0 : -1;
}

static void finalize_wav(FILE *f) {
    if (!f) return;
    unsigned char b[4];
    uint32_t data_bytes = (uint32_t)(g_samples * 2ULL);
    if (data_bytes > 0xFFFFFFFFu - 36u) data_bytes = 0xFFFFFFFFu - 36u;
    if (fseek(f, 4, SEEK_SET) == 0) {
        write_u32_le(b, data_bytes + 36u);
        fwrite(b, 1, 4, f);
    }
    if (fseek(f, 40, SEEK_SET) == 0) {
        write_u32_le(b, data_bytes);
        fwrite(b, 1, 4, f);
    }
    fflush(f);
    fclose(f);
}

static int16_t sat16(int64_t v) {
    if (v > 32767) return (int16_t)32767;
    if (v < -32768) return (int16_t)-32768;
    return (int16_t)v;
}

static void audio_in_cb(freenect_device *dev, int num_samples,
                        int32_t *mic1, int32_t *mic2, int32_t *mic3, int32_t *mic4,
                        int16_t *cancelled, void *unknown) {
    (void)dev;
    (void)cancelled;   /* salida con supresión de ruido: casi silenciosa */
    (void)unknown;
    if (!g_wav || num_samples <= 0) return;
    int16_t *out = (int16_t *)malloc((size_t)num_samples * sizeof(int16_t));
    if (!out) return;
    int64_t div = (int64_t)1 << g_shift;
    for (int i = 0; i < num_samples; i++) {
        int64_t s = ((int64_t)mic1[i] + (int64_t)mic2[i] +
                     (int64_t)mic3[i] + (int64_t)mic4[i]) / 4;
        out[i] = sat16(s / div);
    }
    if (g_wav) {
        size_t n = fwrite(out, sizeof(int16_t), (size_t)num_samples, g_wav);
        g_samples += (unsigned long long)n;
    }
    free(out);
}

static void usage(const char *prog) {
    fprintf(stderr,
            "uso: %s --out <archivo.wav> [--duration seg] [--firmware-dir DIR] [--shift N]\n",
            prog);
}

int main(int argc, char **argv) {
    const char *out_path = NULL;
    const char *firmware_dir = NULL;
    double duration = 0.0;
    g_shift = 10;
    for (int i = 1; i < argc; i++) {
        if (strcmp(argv[i], "--out") == 0 && i + 1 < argc) {
            out_path = argv[++i];
        } else if (strcmp(argv[i], "--duration") == 0 && i + 1 < argc) {
            duration = atof(argv[++i]);
        } else if (strcmp(argv[i], "--firmware-dir") == 0 && i + 1 < argc) {
            firmware_dir = argv[++i];
        } else if (strcmp(argv[i], "--shift") == 0 && i + 1 < argc) {
            g_shift = atoi(argv[++i]);
        } else if (strcmp(argv[i], "--help") == 0 || strcmp(argv[i], "-h") == 0) {
            usage(argv[0]);
            return 0;
        } else {
            fprintf(stderr, "argumento desconocido: %s\n", argv[i]);
            usage(argv[0]);
            return 2;
        }
    }
    if (!out_path) {
        usage(argv[0]);
        return 2;
    }
    if (g_shift < 0) g_shift = 0;
    if (g_shift > 24) g_shift = 24;
    if (firmware_dir) {
        setenv("LIBFREENECT_FIRMWARE_PATH", firmware_dir, 1);
    }
    signal(SIGINT, on_signal);
    signal(SIGTERM, on_signal);

    freenect_context *ctx = NULL;
    freenect_device *dev = NULL;
    if (freenect_init(&ctx, NULL) < 0 || !ctx) {
        fprintf(stderr, "kinect-audio: freenect_init() falló\n");
        return 3;
    }
    freenect_set_log_level(ctx, FREENECT_LOG_ERROR);
    freenect_select_subdevices(ctx, (freenect_device_flags)FREENECT_DEVICE_AUDIO);
    int nr = freenect_num_devices(ctx);
    if (nr < 1) {
        fprintf(stderr, "kinect-audio: no se detecta Xbox 360 Kinect (NUI Audio)\n");
        freenect_shutdown(ctx);
        return 4;
    }
    if (freenect_open_device(ctx, &dev, 0) < 0 || !dev) {
        fprintf(stderr,
                "kinect-audio: no se pudo abrir NUI Audio. Verifica permisos udev "
                "(packaging/install_kinect_udev.sh) y el firmware audios.bin en "
                "~/.libfreenect/ (packaging/install_kinect_audio_firmware.sh)\n");
        freenect_shutdown(ctx);
        return 5;
    }
    g_wav = fopen(out_path, "wb");
    if (!g_wav) {
        fprintf(stderr, "kinect-audio: no se pudo crear %s: %s\n", out_path, strerror(errno));
        freenect_close_device(dev);
        freenect_shutdown(ctx);
        return 6;
    }
    if (write_wav_header(g_wav) != 0) {
        fprintf(stderr, "kinect-audio: no se pudo escribir cabecera WAV\n");
        fclose(g_wav);
        g_wav = NULL;
        freenect_close_device(dev);
        freenect_shutdown(ctx);
        return 6;
    }
    freenect_set_audio_in_callback(dev, audio_in_cb);
    if (freenect_start_audio(dev) < 0) {
        fprintf(stderr,
                "kinect-audio: freenect_start_audio() falló (¿firmware audios.bin ausente?)\n");
        finalize_wav(g_wav);
        g_wav = NULL;
        freenect_close_device(dev);
        freenect_shutdown(ctx);
        return 7;
    }
    double t0 = mono_seconds();
    while (!g_stop) {
        struct timeval tv;
        tv.tv_sec = 0;
        tv.tv_usec = 100000;
        int r = freenect_process_events_timeout(ctx, &tv);
        if (r < 0) {
            fprintf(stderr, "kinect-audio: error de eventos USB (%d)\n", r);
            break;
        }
        if (duration > 0.0 && (mono_seconds() - t0) >= duration) break;
    }
    freenect_stop_audio(dev);
    freenect_close_device(dev);
    freenect_shutdown(ctx);
    finalize_wav(g_wav);
    g_wav = NULL;
    if (g_samples == 0) {
        fprintf(stderr, "kinect-audio: no se recibieron muestras de audio\n");
        return 8;
    }
    (void)g_error;
    return 0;
}
