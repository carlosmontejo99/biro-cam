#!/usr/bin/env python3
"""Analizador ENF (Electric Network Frequency) — prototipo B.I.O.R. Cam.

Extrae la traza de frecuencia de la red eléctrica (nominal 60 Hz en México)
a partir del audio de una grabación local (WAV PCM o MP4/MKV con AAC) usando
SOLO NumPy + ffmpeg/ffprobe del sistema. No requiere SciPy ni red.

Filosofía (tomada del rigor metrológico de Bioinformatica_Metodologias):
  - Métricas explícitas y trazables; nada de «autenticidad» inventada.
  - Sin base histórica local de la red mexicana NO se estiman fechas.
  - Baja señal => estado explícito `insufficient_signal`.
  - Sin pista de audio => estado explícito `no_audio` y salida limpia.
  - Posibles saltos => `discontinuities` marcadas como anomalías a revisar,
    nunca como prueba definitiva de edición.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np

SCHEMA_VERSION = "1.0"
TOOL_NAME = "bior-enf-analyze"
TOOL_VERSION = "0.1.0"
DEFAULT_NOMINAL_HZ = 60.0
DEFAULT_HARMONIC_MULTIPLIERS = (1.0, 2.0, 3.0, 4.0)  # 60, 120, 180, 240 Hz
DEFAULT_FS_ANALYSIS = 1000.0
DEFAULT_WINDOW_S = 10.0
DEFAULT_HOP_S = 1.0
DEFAULT_BAND_HZ = 1.0
DEFAULT_SNR_MIN_DB = 10.0
DEFAULT_MIN_COVERAGE = 0.5
DEFAULT_JUMP_MIN_HZ = 0.005
DEFAULT_PHASE_JUMP_MIN_RAD = 1.0
DEFAULT_ROBUST_Z = 6.0


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _round_or_none(value, digits=6):
    if value is None:
        return None
    try:
        f = float(value)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(f):
        return None
    return round(f, digits)


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_media(path: str) -> dict:
    """Lee metadatos básicos con ffprobe. Devuelve dict con streams/format."""
    cmd = ["ffprobe", "-v", "error", "-print_format", "json",
           "-show_format", "-show_streams", path]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise RuntimeError(f"ffprobe falló: {r.stderr.strip()[:300]}")
    try:
        data = json.loads(r.stdout or "{}")
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"ffprobe devolvió JSON inválido: {exc}") from exc
    streams = data.get("streams") or []
    fmt = data.get("format") or {}
    audio_streams = [s for s in streams if s.get("codec_type") == "audio"]
    audio = audio_streams[0] if audio_streams else None
    duration = None
    for candidate in (fmt.get("duration"),
                      (audio or {}).get("duration"),
                      next((s.get("duration") for s in streams if s.get("duration")), None)):
        try:
            if candidate is not None and float(candidate) > 0:
                duration = float(candidate)
                break
        except (TypeError, ValueError):
            continue
    return {
        "format_name": fmt.get("format_name"),
        "duration_s": duration,
        "has_audio": bool(audio_streams),
        "audio_streams": len(audio_streams),
        "audio_codec": (audio or {}).get("codec_name"),
        "audio_sample_rate": int(audio["sample_rate"]) if audio and audio.get("sample_rate") else None,
        "audio_channels": int(audio["channels"]) if audio and audio.get("channels") else None,
    }


def decode_mono(path: str, fs_analysis: float) -> np.ndarray:
    """Decodifica SOLO audio a mono float32 al fs de análisis (decimación con
    el remuestreador de ffmpeg; no se decodifica el vídeo con `-vn`)."""
    cmd = [
        "ffmpeg", "-nostdin", "-v", "error", "-i", path,
        "-vn", "-map", "0:a:0", "-ac", "1", "-ar", str(int(round(fs_analysis))),
        "-f", "f32le", "pipe:1",
    ]
    r = subprocess.run(cmd, capture_output=True, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg (audio) falló: {r.stderr.decode('utf-8', 'replace').strip()[:300]}")
    if not r.stdout:
        return np.zeros(0, dtype=np.float64)
    return np.frombuffer(r.stdout, dtype="<f4").astype(np.float64)


def _parabolic_peak(freqs: np.ndarray, power: np.ndarray, k: int, df: float) -> float:
    """Refinamiento sub-bin por interpolación parabólica sobre log-potencia."""
    n = len(power)
    if k <= 0 or k >= n - 1:
        return float(freqs[k])
    eps = 1e-20
    y0 = math.log(float(power[k - 1]) + eps)
    y1 = math.log(float(power[k]) + eps)
    y2 = math.log(float(power[k + 1]) + eps)
    denom = y0 - 2.0 * y1 + y2
    if abs(denom) < 1e-12:
        delta = 0.0
    else:
        delta = 0.5 * (y0 - y2) / denom
        delta = max(-0.5, min(0.5, delta))
    return float(freqs[k] + delta * df)


def _estimate_harmonic(seg_det: np.ndarray, w: np.ndarray, freqs: np.ndarray,
                       power: np.ndarray, t_rel: np.ndarray, h: float,
                       band_hz: float, window_s: float, snr_min_db: float,
                       df: float) -> dict:
    """Estima pico, SNR y fase para un armónico en una ventana."""
    lo = int(np.searchsorted(freqs, h - band_hz, side="left"))
    hi = int(np.searchsorted(freqs, h + band_hz, side="right"))
    if hi - lo < 7 or lo < 1 or hi >= len(freqs):
        return {"valid": False, "reason": "banda_insuficiente", "harmonic_hz": h}
    local = power[lo:hi]
    k = lo + int(np.argmax(local))
    edge = (k <= lo + 2) or (k >= hi - 1 - 2)
    f_peak = _parabolic_peak(freqs, power, k, df)
    # Ruido: bins de la banda fuera del lóbulo principal del pico.
    exclude_hz = min(band_hz * 0.8, max(2.5 / window_s, 4.0 * df))
    band_freqs = freqs[lo:hi]
    band_power = power[lo:hi]
    noise_mask = np.abs(band_freqs - f_peak) > exclude_hz
    n_noise = int(np.count_nonzero(noise_mask))
    if n_noise < 4:
        return {"valid": False, "reason": "ruido_insuficiente", "harmonic_hz": h,
                "freq_hz": _round_or_none(f_peak), "snr_db": None, "edge": bool(edge)}
    noise_mean = float(np.mean(band_power[noise_mask]))
    if not math.isfinite(noise_mean) or noise_mean <= 0:
        return {"valid": False, "reason": "ruido_invalido", "harmonic_hz": h,
                "freq_hz": _round_or_none(f_peak), "snr_db": None, "edge": bool(edge)}
    int_hw = max(2.0 / window_s, 2.0 * df)
    int_lo = int(np.searchsorted(freqs, f_peak - int_hw, side="left"))
    int_hi = int(np.searchsorted(freqs, f_peak + int_hw, side="right"))
    int_lo = max(lo, int_lo)
    int_hi = min(hi, int_hi)
    n_int = max(1, int_hi - int_lo)
    line_power = float(np.sum(power[int_lo:int_hi]))
    noise_power = noise_mean * n_int
    ratio = max(line_power / max(noise_power, 1e-30), 1e-12)
    snr_db = 10.0 * math.log10(ratio)
    # Fase de la línea al inicio de la ventana (proyección compleja con t_rel=0
    # en el inicio de la ventana). Para ventanas consecutivas la fase esperada
    # avanza 2*pi*f*dt, de modo que los residuales detectan saltos de fase.
    c = np.sum(seg_det * w * np.exp(-2j * np.pi * f_peak * t_rel))
    phase_rad = float(np.angle(c))
    valid = (not edge) and (snr_db >= snr_min_db)
    reason = None
    if edge:
        reason = "pico_en_borde_de_banda"
    elif snr_db < snr_min_db:
        reason = "snr_bajo_umbral"
    return {
        "valid": valid,
        "reason": reason,
        "harmonic_hz": h,
        "freq_hz": f_peak,
        "snr_db": snr_db,
        "edge": bool(edge),
        "phase_rad": phase_rad,
        "n_noise_bins": n_noise,
    }


def _moving_block_bootstrap_ci(values: np.ndarray, block_len: int = 3,
                               n_boot: int = 1000, seed: int = 12345) -> list:
    """IC 95% exploratorio de la mediana por bootstrap de bloques móviles
    (las ventanas solapadas están autocorrelacionadas; no bootstrap iid)."""
    v = np.asarray(values, dtype=float)
    n = len(v)
    if n < 5:
        return [None, None]
    block_len = max(1, min(block_len, n))
    rng = np.random.default_rng(seed)
    blocks = [v[i:i + block_len] for i in range(0, n - block_len + 1)]
    if not blocks:
        return [None, None]
    stats = []
    for _ in range(n_boot):
        picks = []
        while sum(len(p) for p in picks) < n:
            picks.append(blocks[int(rng.integers(0, len(blocks)))])
        sample = np.concatenate(picks)[:n]
        stats.append(float(np.median(sample)))
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return [_round_or_none(lo, 6), _round_or_none(hi, 6)]


def _detect_discontinuities(windows: list, harmonics: list, nominal_hz: float,
                            hop_s: float, snr_min_db: float,
                            jump_min_hz: float, phase_min_rad: float,
                            robust_z: float, window_s: float = 10.0) -> list:
    """Detecta saltos bruscos de frecuencia o fase por armónico y los agrupa.

    Estrictamente son anomalías para revisión manual; no prueban edición.
    """
    raw = []
    hop_s = max(hop_s, 1e-6)
    for h in harmonics:
        hkey = str(int(round(h))) if float(h).is_integer() else str(h)
        points = []
        for i, wdw in enumerate(windows):
            est = (wdw.get("harmonic_estimates") or {}).get(hkey) or {}
            if not est.get("valid"):
                continue
            points.append({
                "i": i,
                "t": float(wdw["t_seg"]),
                "f_hz": float(est["freq_hz"]),
                "f_norm": float(est["freq_hz"]) / (h / nominal_hz),
                "snr": float(est["snr_db"]),
                "phase": float(est.get("phase_rad", 0.0)),
            })
        if len(points) < 3:
            continue
        # Solo pares de ventanas consecutivas (misma resolución temporal).
        pairs = []
        for p1, p2 in zip(points, points[1:]):
            if p2["i"] == p1["i"] + 1:
                pairs.append((p1, p2))
        if len(pairs) < 2:
            continue
        dfs = np.array([b["f_norm"] - a["f_norm"] for a, b in pairs], dtype=float)
        med_df = float(np.median(dfs))
        mad_df = float(np.median(np.abs(dfs - med_df)))
        sigma_df = 1.4826 * mad_df
        thr_df = max(jump_min_hz, robust_z * sigma_df)
        for (a, b), dfv in zip(pairs, dfs):
            if abs(dfv) > thr_df and abs(dfv) >= jump_min_hz:
                raw.append({
                    "kind": "frequency_jump",
                    "t_seg": 0.5 * (a["t"] + b["t"]),
                    "t_prev": a["t"],
                    "t_next": b["t"],
                    "harmonic_hz": h,
                    "jump_hz": float(dfv),
                    "threshold_hz": float(thr_df),
                    "robust_sigma_hz": float(sigma_df),
                    "from_hz": a["f_norm"],
                    "to_hz": b["f_norm"],
                    "snr_prev_db": a["snr"],
                    "snr_next_db": b["snr"],
                })
        # Residual de fase: diferencia de fase entre centros menos la esperada
        # por la frecuencia instantánea del armónico.
        phase_res = []
        for a, b in pairs:
            dt = b["t"] - a["t"]
            if dt <= 0:
                continue
            expected = 2.0 * math.pi * 0.5 * (a["f_hz"] + b["f_hz"]) * dt
            dphi = math.atan2(
                math.sin(b["phase"] - a["phase"]),
                math.cos(b["phase"] - a["phase"]),
            )
            res = math.atan2(math.sin(dphi - expected), math.cos(dphi - expected))
            phase_res.append((a, b, res))
        if len(phase_res) >= 2:
            vals = np.array([r for _, _, r in phase_res], dtype=float)
            med_p = float(np.median(vals))
            mad_p = float(np.median(np.abs(vals - med_p)))
            sigma_p = 1.4826 * mad_p
            thr_p = max(phase_min_rad, robust_z * sigma_p)
            for (a, b, res) in phase_res:
                if abs(res) > thr_p and abs(res) >= phase_min_rad:
                    raw.append({
                        "kind": "phase_jump",
                        "t_seg": 0.5 * (a["t"] + b["t"]),
                        "t_prev": a["t"],
                        "t_next": b["t"],
                        "harmonic_hz": h,
                        "phase_residual_rad": float(res),
                        "threshold_rad": float(thr_p),
                        "robust_sigma_rad": float(sigma_p),
                        "snr_prev_db": a["snr"],
                        "snr_next_db": b["snr"],
                    })
    # Agrupar por tipo y proximidad temporal (misma anomalía en varios armónicos)
    raw.sort(key=lambda x: (x["kind"], x["t_seg"]))
    grouped = []
    # El suavizado de una ventana STFT reparte la transición en varias ventanas;
    # agrupamos por episodio (resolución temporal ~ventana/2).
    tol = max(hop_s * 1.5, window_s * 0.5, 0.25)
    for item in raw:
        if grouped and grouped[-1]["kind"] == item["kind"] \
                and abs(item["t_seg"] - grouped[-1]["t_seg_center"]) <= tol:
            g = grouped[-1]
            g["entries"].append(item)
            ts = [e["t_seg"] for e in g["entries"]]
            g["t_seg_center"] = float(np.mean(ts))
            g["t_seg_min"] = float(min(ts))
            g["t_seg_max"] = float(max(ts))
            g["harmonics_hz"] = sorted({e["harmonic_hz"] for e in g["entries"]})
            g["support_harmonics"] = len(g["harmonics_hz"])
            if item["kind"] == "frequency_jump":
                g["jump_hz_max_abs"] = max(abs(e["jump_hz"]) for e in g["entries"])
            else:
                g["phase_residual_rad_max_abs"] = max(
                    abs(e["phase_residual_rad"]) for e in g["entries"])
        else:
            entry = {
                "kind": item["kind"],
                "t_seg_center": item["t_seg"],
                "t_seg_min": item["t_seg"],
                "t_seg_max": item["t_seg"],
                "harmonics_hz": [item["harmonic_hz"]],
                "support_harmonics": 1,
                "review_only": True,
                "note": "Posible discontinuidad para revisar; no es prueba definitiva de edición.",
                "entries": [item],
            }
            if item["kind"] == "frequency_jump":
                entry["jump_hz_max_abs"] = abs(item["jump_hz"])
            else:
                entry["phase_residual_rad_max_abs"] = abs(item["phase_residual_rad"])
            grouped.append(entry)
    out = []
    for g in grouped:
        g["t_seg_center"] = _round_or_none(g["t_seg_center"], 4)
        g["t_seg_min"] = _round_or_none(g["t_seg_min"], 4)
        g["t_seg_max"] = _round_or_none(g["t_seg_max"], 4)
        g["harmonics_hz"] = [float(x) for x in g["harmonics_hz"]]
        out.append(g)
    return out


def analyze_file(path: str, args) -> dict:
    input_path = os.path.abspath(path)
    out = {
        "schema_version": SCHEMA_VERSION,
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "generated_at": _utc_now(),
        "input": {
            "path": input_path,
            "size_bytes": os.path.getsize(input_path) if os.path.exists(input_path) else None,
            "sha256": _sha256_file(input_path) if os.path.exists(input_path) else None,
        },
        "source_stage": "encoded_media",
        "status": "error",
        "nominal_hz": float(args.nominal_hz),
        "harmonics_hz": [float(h) for h in args.harmonics],
        "harmonic_used": None,
        "snr_db": None,
        "coverage_ratio": 0.0,
        "discontinuities": [],
        "series": [],
        "series_harmonic_hz": [],
        "per_harmonic": {},
        "windows": [],
        "analysis_params": {
            "fs_analysis_hz": float(args.fs_analysis),
            "window_s": float(args.window_s),
            "hop_s": float(args.hop_s),
            "band_hz": float(args.band_hz),
            "snr_min_db": float(args.snr_min_db),
            "min_coverage": float(args.min_coverage),
            "jump_min_hz": float(args.jump_min_hz),
            "phase_jump_min_rad": float(args.phase_jump_min_rad),
            "robust_z": float(args.robust_z),
            "window_function": "hann",
            "frequency_refinement": "parabolic_log_power",
            "snr_db_definition": "10*log10(P_line_window/(noise_psd_per_bin*n_bins_in_line_window)); Hann; +-max(2/T,2*df)",
            "freq_normalization": "freq_hz(serie)=f_peak(harmonic)/(harmonic/nominal_hz)",
            "time_reference": "window_center",
        },
        "limitations": [
            "Sin una base histórica local de la frecuencia de la red mexicana no se estima fecha ni autenticidad.",
            "Las discontinuidades son anomalías candidatas para revisión manual y no prueban edición.",
            "ENF visual (parpadeo de luz a 120 Hz) no está implementado en esta fase.",
            "Audio comprimido (AAC/MP3), micrófonos con HPF/AGC o equipos en batería lejos de la red pueden dar SNR bajo o insufficient_signal.",
            "La medición de frecuencia puede verse afectada por la deriva del reloj de muestreo del dispositivo.",
        ],
    }
    if not os.path.exists(input_path):
        out["status"] = "error"
        out["error"] = "archivo no existe"
        return out
    try:
        meta = probe_media(input_path)
    except Exception as exc:
        out["status"] = "error"
        out["error"] = str(exc)
        return out
    out["input"].update(meta)
    stage = args.stage
    if stage == "auto":
        ext = os.path.splitext(input_path)[1].lower()
        codec = (meta.get("audio_codec") or "").lower()
        stage = "pre_aac_wav" if (ext == ".wav" and codec.startswith("pcm_")) else "encoded_media"
    out["source_stage"] = stage
    if not meta.get("has_audio"):
        out["status"] = "no_audio"
        out["reason"] = "el archivo no contiene pista de audio"
        out["coverage_ratio"] = 0.0
        return out
    fs = float(args.fs_analysis)
    max_h = max(args.harmonics)
    if max_h + args.band_hz >= fs / 2.0:
        out["status"] = "error"
        out["error"] = (f"fs_analysis={fs} insuficiente para armónico {max_h} Hz "
                        f"(Nyquist={fs/2}); sube --fs-analysis")
        return out
    try:
        samples = decode_mono(input_path, fs)
    except Exception as exc:
        out["status"] = "error"
        out["error"] = str(exc)
        return out
    duration = len(samples) / fs if fs > 0 else 0.0
    out["input"]["decoded_duration_s"] = _round_or_none(duration, 4)
    out["input"]["analysis_samples"] = int(len(samples))
    W = int(round(args.window_s * fs))
    H = max(1, int(round(args.hop_s * fs)))
    if len(samples) < W or W <= 0:
        out["status"] = "insufficient_signal"
        out["reason"] = "too_short"
        out["coverage_ratio"] = 0.0
        return out
    starts = list(range(0, len(samples) - W + 1, H))
    total_windows = len(starts)
    out["total_windows"] = total_windows
    # Ventana Hann y rejilla FFT (zero-padding para interpolación sub-bin)
    w = np.hanning(W)
    if float(np.sum(w)) == 0:
        w = np.ones(W)
    t_rel = (np.arange(W, dtype=float)) / fs
    nfft = 1 << int(np.ceil(np.log2(max(32768, 8 * W))))
    freqs = np.fft.rfftfreq(nfft, d=1.0 / fs)
    df = float(freqs[1] - freqs[0]) if len(freqs) > 1 else 0.0
    windows = []
    for start in starts:
        seg = samples[start:start + W]
        seg_det = seg - float(np.mean(seg))
        xw = seg_det * w
        X = np.fft.rfft(xw, n=nfft)
        power = X.real * X.real + X.imag * X.imag
        t_center = (start + (W - 1) / 2.0) / fs
        estimates = {}
        for h in args.harmonics:
            est = _estimate_harmonic(seg_det, w, freqs, power, t_rel, float(h),
                                     float(args.band_hz), float(args.window_s),
                                     float(args.snr_min_db), df)
            key = str(int(round(h))) if float(h).is_integer() else str(h)
            estimates[key] = {
                "harmonic_hz": float(h),
                "freq_hz": _round_or_none(est.get("freq_hz"), 6),
                "snr_db": _round_or_none(est.get("snr_db"), 3),
                "phase_rad": _round_or_none(est.get("phase_rad"), 6),
                "valid": bool(est.get("valid", False)),
                "edge": bool(est.get("edge", False)),
                "reason": est.get("reason"),
            }
        valid_opts = [(est["snr_db"], float(h), est) for h, est in
                      ((float(k), estimates[k]) for k in estimates)
                      if est["valid"] and est["snr_db"] is not None]
        if valid_opts:
            best_snr, best_h, best_est = max(valid_opts, key=lambda x: x[0])
            mult = best_h / args.nominal_hz if args.nominal_hz else 1.0
            freq_norm = best_est["freq_hz"] / mult if mult > 0 else None
            wdw = {
                "t_seg": _round_or_none(t_center, 4),
                "valid": True,
                "reason": None,
                "best_harmonic_hz": float(best_h),
                "freq_hz": _round_or_none(freq_norm, 6),
                "snr_db": _round_or_none(best_snr, 3),
                "harmonic_estimates": estimates,
            }
        else:
            wdw = {
                "t_seg": _round_or_none(t_center, 4),
                "valid": False,
                "reason": "sin_armonico_sobre_umbral",
                "best_harmonic_hz": None,
                "freq_hz": None,
                "snr_db": None,
                "harmonic_estimates": estimates,
            }
        windows.append(wdw)
    valid_windows = [wdw for wdw in windows if wdw["valid"]]
    coverage = len(valid_windows) / total_windows if total_windows else 0.0
    out["coverage_ratio"] = _round_or_none(coverage, 4)
    out["valid_windows"] = len(valid_windows)
    out["windows"] = windows
    # Serie principal [t_seg, freq_hz_normalizada, snr_db]; null donde no hay señal.
    series = []
    series_h = []
    for wdw in windows:
        if wdw["valid"]:
            series.append([wdw["t_seg"], wdw["freq_hz"], wdw["snr_db"]])
            series_h.append(wdw["best_harmonic_hz"])
        else:
            series.append([wdw["t_seg"], None, None])
            series_h.append(None)
    out["series"] = series
    out["series_harmonic_hz"] = series_h
    # Estadísticas por armónico (transparencia + heatmap)
    per_harmonic = {}
    best_counts = {}
    for h in args.harmonics:
        hkey = str(int(round(h))) if float(h).is_integer() else str(h)
        rows = []
        for wdw in windows:
            est = (wdw.get("harmonic_estimates") or {}).get(hkey) or {}
            if est.get("valid") and est.get("snr_db") is not None and est.get("freq_hz") is not None:
                rows.append((wdw["t_seg"], est["freq_hz"], est["snr_db"]))
        if rows:
            mult = float(h) / args.nominal_hz if args.nominal_hz else 1.0
            fnorm = [r[1] / mult for r in rows] if mult > 0 else []
            per_harmonic[hkey] = {
                "harmonic_hz": float(h),
                "valid_windows": len(rows),
                "median_snr_db": _round_or_none(np.median([r[2] for r in rows]), 3),
                "median_freq_hz": _round_or_none(np.median(fnorm), 6) if fnorm else None,
                "median_freq_harmonic_scale_hz": _round_or_none(np.median([r[1] for r in rows]), 6),
                "series": [[r[0], _round_or_none(r[1] / mult if mult > 0 else None, 6),
                            _round_or_none(r[2], 3)] for r in rows],
            }
        else:
            per_harmonic[hkey] = {
                "harmonic_hz": float(h), "valid_windows": 0,
                "median_snr_db": None, "median_freq_hz": None,
                "median_freq_harmonic_scale_hz": None, "series": [],
            }
    out["per_harmonic"] = per_harmonic
    # Armónico usado: el que más veces resultó "mejor" (desempate por SNR mediana)
    for wdw in valid_windows:
        best_counts[wdw["best_harmonic_hz"]] = best_counts.get(wdw["best_harmonic_hz"], 0) + 1
    if best_counts:
        harmonic_used = sorted(
            best_counts.items(),
            key=lambda kv: (kv[1], per_harmonic.get(
                str(int(round(kv[0]))) if float(kv[0]).is_integer() else str(kv[0]), {}
            ).get("median_snr_db") or -999.0),
            reverse=True,
        )[0][0]
        out["harmonic_used"] = float(harmonic_used)
    if valid_windows:
        out["snr_db"] = _round_or_none(np.median([wdw["snr_db"] for wdw in valid_windows]), 3)
        freqs_valid = np.array([wdw["freq_hz"] for wdw in valid_windows], dtype=float)
        med = float(np.median(freqs_valid))
        mad = float(np.median(np.abs(freqs_valid - med)))
        out["summary"] = {
            "valid_windows": len(valid_windows),
            "total_windows": total_windows,
            "median_freq_hz": _round_or_none(med, 6),
            "freq_mad_hz": _round_or_none(mad, 6),
            "freq_min_hz": _round_or_none(float(np.min(freqs_valid)), 6),
            "freq_max_hz": _round_or_none(float(np.max(freqs_valid)), 6),
            "freq_range_hz": _round_or_none(float(np.max(freqs_valid) - np.min(freqs_valid)), 6),
            "block_bootstrap_ci95_hz": _moving_block_bootstrap_ci(freqs_valid),
            "bootstrap_note": "IC 95% exploratorio por bootstrap de bloques móviles (bloque=3 ventanas, 1000 réplicas); no es una fecha ni prueba de autenticidad.",
        }
    else:
        out["summary"] = {
            "valid_windows": 0, "total_windows": total_windows,
            "median_freq_hz": None, "freq_mad_hz": None,
            "freq_min_hz": None, "freq_max_hz": None,
            "freq_range_hz": None, "block_bootstrap_ci95_hz": [None, None],
            "bootstrap_note": None,
        }
    if valid_windows and coverage >= float(args.min_coverage):
        out["status"] = "ok"
        out["reason"] = None
        out["discontinuities"] = _detect_discontinuities(
            windows, args.harmonics, float(args.nominal_hz), float(args.hop_s),
            float(args.snr_min_db), float(args.jump_min_hz),
            float(args.phase_jump_min_rad), float(args.robust_z),
        )
    else:
        out["status"] = "insufficient_signal"
        out["reason"] = ("low_snr_or_coverage" if valid_windows
                         else "sin_ventanas_validas")
        out["discontinuities"] = []
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Analizador ENF (60 Hz México) para audio de grabaciones locales — prototipo NumPy.")
    p.add_argument("input", help="Archivo WAV/MP4/MKV/etc. con audio")
    p.add_argument("--out", default=None,
                   help="Sidecar JSON de salida (por defecto <input>.enf.json; '-' para stdout)")
    p.add_argument("--nominal-hz", type=float, default=DEFAULT_NOMINAL_HZ,
                   help="Frecuencia nominal de la red (defecto 60.0 Hz México)")
    p.add_argument("--harmonics", default=None,
                   help="Armónicos absolutos en Hz separados por coma; por defecto nominal*1,2,3,4")
    p.add_argument("--stage", choices=("auto", "pre_aac_wav", "encoded_media"), default="auto",
                   help="Etiqueta de origen del audio (auto: WAV PCM => pre_aac_wav)")
    p.add_argument("--fs-analysis", type=float, default=DEFAULT_FS_ANALYSIS,
                   help="Frecuencia de muestreo mono tras decimar (defecto 1000 Hz)")
    p.add_argument("--window-s", type=float, default=DEFAULT_WINDOW_S,
                   help="Ventana STFT en segundos (defecto 10 s; rango sugerido 5-20 s)")
    p.add_argument("--hop-s", type=float, default=DEFAULT_HOP_S,
                   help="Salto entre ventanas en segundos (defecto 1 s)")
    p.add_argument("--band-hz", type=float, default=DEFAULT_BAND_HZ,
                   help="Semiancho de banda alrededor de cada armónico (defecto ±1.0 Hz)")
    p.add_argument("--snr-min-db", type=float, default=DEFAULT_SNR_MIN_DB,
                   help="Umbral de SNR por ventana para considerarla válida (defecto 6 dB)")
    p.add_argument("--min-coverage", type=float, default=DEFAULT_MIN_COVERAGE,
                   help="Cobertura mínima de ventanas válidas para status ok (defecto 0.5)")
    p.add_argument("--jump-min-hz", type=float, default=DEFAULT_JUMP_MIN_HZ,
                   help="Salto mínimo de frecuencia para candidato a discontinuidad (defecto 0.005 Hz)")
    p.add_argument("--phase-jump-min-rad", type=float, default=DEFAULT_PHASE_JUMP_MIN_RAD,
                   help="Residual de fase mínimo para candidato a discontinuidad (defecto 1.0 rad)")
    p.add_argument("--robust-z", type=float, default=DEFAULT_ROBUST_Z,
                   help="Umbral robusto (median+MAD) para anomalías (defecto 6)")
    p.add_argument("--quiet", action="store_true", help="No imprimir resumen en stdout")
    return p


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.harmonics:
        try:
            args.harmonics = [float(x.strip()) for x in args.harmonics.split(",") if x.strip()]
        except ValueError:
            parser.error("--harmonics debe ser lista de números separados por coma")
    else:
        args.harmonics = [args.nominal_hz * m for m in DEFAULT_HARMONIC_MULTIPLIERS]
    if not args.harmonics or any(h <= 0 for h in args.harmonics):
        parser.error("los armónicos deben ser positivos")
    if args.window_s < 1.0:
        parser.error("--window-s debe ser >= 1.0 s")
    if args.hop_s <= 0:
        parser.error("--hop-s debe ser > 0")
    if args.band_hz <= 0:
        parser.error("--band-hz debe ser > 0")
    if args.fs_analysis < 100.0:
        parser.error("--fs-analysis debe ser >= 100 Hz")
    default_out = os.path.abspath(args.input) + ".enf.json"
    out_path = None if args.out == "-" else (args.out or default_out)
    result = analyze_file(args.input, args)
    payload = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False)
    if args.out == "-":
        print(payload)
    else:
        with open(out_path, "w", encoding="utf-8") as fh:
            fh.write(payload + "\n")
        if not args.quiet:
            print(f"ENF {os.path.basename(args.input)}: status={result.get('status')} "
                  f"coverage={result.get('coverage_ratio')} harmonic_used={result.get('harmonic_used')} "
                  f"snr_db={result.get('snr_db')} discontinuities={len(result.get('discontinuities', []))}")
            print(f"sidecar: {out_path}")
    # Códigos de salida: 0 para ok/insufficient_signal/no_audio; 2 para error de archivo/decodificación
    return 2 if result.get("status") == "error" else 0


if __name__ == "__main__":
    raise SystemExit(main())
