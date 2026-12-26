#!/usr/bin/env python3
"""Pruebas del prototipo ENF: señales sintéticas con verdad conocida,
controles negativos (ruido, corto, sin audio), discontinuidad sintética y compare.

Ejecutar:
  python3 tools/enf/test_enf.py
"""
from __future__ import annotations

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ANALYZE = os.path.join(HERE, "enf_analyze.py")
COMPARE = os.path.join(HERE, "enf_compare.py")
REPORT = os.path.join(HERE, "enf_report.py")
FS = 48000


def write_wav(path: str, signal: np.ndarray, fs: int = FS) -> None:
    data = np.clip(signal, -1.0, 1.0)
    pcm = (data * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(fs)
        w.writeframes(pcm.tobytes())


def synth_harmonics(f_inst: np.ndarray, fs: int = FS,
                    amps=(0.015, 0.035, 0.015, 0.008),
                    phases=(0.3, 1.1, 2.0, 0.7),
                    noise=0.006, seed=7) -> np.ndarray:
    """Genera suma de armónicos k*f_inst(t) con fase integrada exacta."""
    phase_fund = 2.0 * math.pi * np.cumsum(f_inst) / fs
    sig = np.zeros_like(phase_fund)
    for k, (a, p) in enumerate(zip(amps, phases), start=1):
        sig += a * np.sin(k * phase_fund + p)
    rng = np.random.default_rng(seed)
    sig += noise * rng.standard_normal(len(sig))
    return sig


def run_analyze(args: list, expect_rc=0) -> dict:
    r = subprocess.run([sys.executable, ANALYZE, *args, "--quiet"],
                       capture_output=True, text=True, timeout=180)
    if r.returncode != expect_rc:
        raise AssertionError(f"analyze rc={r.returncode} esperado {expect_rc}\nstdout={r.stdout}\nstderr={r.stderr}")
    return r


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def test_constant_frequency_and_schema(tmp: str):
    dur = 36.0
    t = np.arange(int(dur * FS)) / FS
    f0 = 60.030
    sig = synth_harmonics(np.full_like(t, f0))
    wav = os.path.join(tmp, "const60.wav")
    write_wav(wav, sig)
    r = run_analyze([wav, "--nominal-hz", "60", "--window-s", "10", "--hop-s", "1"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "ok", f"{doc.get('status')} / {doc.get('reason')}"
    assert doc["source_stage"] == "pre_aac_wav"
    assert doc["nominal_hz"] == 60.0
    assert doc["harmonic_used"] == 120.0, doc["harmonic_used"]  # armónico sintético más fuerte
    assert doc["coverage_ratio"] >= 0.8, doc["coverage_ratio"]
    assert doc["snr_db"] is not None and doc["snr_db"] >= 10.0, doc["snr_db"]
    med = doc["summary"]["median_freq_hz"]
    assert abs(med - f0) < 0.002, f"mediana {med} vs {f0}"
    # Serie: ventanas válidas tienen 3 elementos y freqs finitas
    valid_rows = [row for row in doc["series"] if row[1] is not None]
    assert len(valid_rows) == doc["valid_windows"] and valid_rows
    assert all(abs(row[1] - f0) < 0.01 for row in valid_rows)
    assert doc["discontinuities"] == []
    assert doc["per_harmonic"]
    assert "block_bootstrap_ci95_hz" in doc["summary"]
    return doc


def test_fm_tracking(tmp: str):
    dur = 40.0
    t = np.arange(int(dur * FS)) / FS
    f0 = 60.0 + 0.020 * np.sin(2.0 * math.pi * t / 20.0)
    sig = synth_harmonics(f0, amps=(0.020, 0.045, 0.020, 0.010), noise=0.005)
    wav = os.path.join(tmp, "fm60.wav")
    write_wav(wav, sig)
    run_analyze([wav, "--window-s", "5", "--hop-s", "0.5"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "ok", doc.get("status")
    rows = [r for r in doc["series"] if r[1] is not None]
    assert len(rows) >= 10
    times = np.array([r[0] for r in rows])
    freqs = np.array([r[1] for r in rows])
    # La frecuencia estimada es un promedio ponderado de la ventana; comparar
    # contra la frecuencia real suavizada con la misma ventana Hann.
    win_s = 5.0
    start = np.clip(times - win_s / 2.0, 0, dur - win_s)
    w = np.hanning(int(win_s * FS))
    tgrid = np.arange(len(w)) / FS
    truth = []
    for s in start:
        idx0 = int(round(s * FS))
        seg = f0[idx0:idx0 + len(w)]
        truth.append(float(np.sum(seg * w) / np.sum(w)))
    truth = np.array(truth)
    corr = float(np.corrcoef(freqs, truth)[0, 1])
    rmse = float(np.sqrt(np.mean((freqs - truth) ** 2)))
    assert corr > 0.9, f"correlación FM {corr:.3f}"
    assert rmse < 0.004, f"RMSE FM {rmse:.5f} Hz"
    return doc, corr, rmse


def test_splice_discontinuity(tmp: str):
    dur = 36.0
    n = int(dur * FS)
    t = np.arange(n) / FS
    splice_t = 18.0
    # Primer tramo: 60.010 Hz; segundo: 60.055 Hz con fase reiniciada (corte).
    n1 = int(splice_t * FS)
    f1 = np.full(n1, 60.010)
    f2 = np.full(n - n1, 60.055)
    s1 = synth_harmonics(f1, phases=(0.3, 1.1, 2.0, 0.7), noise=0.0, seed=3)
    s2 = synth_harmonics(f2, phases=(2.4, 0.2, 1.7, 2.9), noise=0.0, seed=4)
    rng = np.random.default_rng(11)
    sig = np.concatenate([s1, s2]) + 0.004 * rng.standard_normal(n)
    wav = os.path.join(tmp, "splice.wav")
    write_wav(wav, sig)
    run_analyze([wav, "--window-s", "6", "--hop-s", "0.5",
                 "--jump-min-hz", "0.004", "--phase-jump-min-rad", "0.8"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "ok", doc.get("status")
    dis = doc["discontinuities"]
    assert dis, "no detectó discontinuidad sintética"
    near = [d for d in dis if abs(d["t_seg_center"] - splice_t) <= 6.0]
    assert near, f"discontinuidades lejos de {splice_t}s: {[d['t_seg_center'] for d in dis]}"
    assert any(d["kind"] in ("frequency_jump", "phase_jump") for d in near)
    assert all(d.get("review_only") is True for d in near)
    return doc


def test_noise_negative(tmp: str):
    dur = 20.0
    n = int(dur * FS)
    rng = np.random.default_rng(5)
    sig = 0.005 * rng.standard_normal(n)  # sin línea de red
    wav = os.path.join(tmp, "noise.wav")
    write_wav(wav, sig)
    run_analyze([wav, "--window-s", "5", "--hop-s", "1"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "insufficient_signal", doc["status"]
    assert doc["coverage_ratio"] <= 0.25, doc["coverage_ratio"]
    assert doc["discontinuities"] == []
    return doc


def test_short_clip(tmp: str):
    t = np.arange(int(2.0 * FS)) / FS
    sig = 0.05 * np.sin(2 * math.pi * 60 * t)
    wav = os.path.join(tmp, "short.wav")
    write_wav(wav, sig)
    run_analyze([wav, "--window-s", "5", "--hop-s", "1"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "insufficient_signal"
    assert doc["reason"] == "too_short", doc.get("reason")
    assert doc["series"] == []
    return doc


def test_no_audio(tmp: str):
    mp4 = os.path.join(tmp, "noaudio.mp4")
    cmd = ["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi",
           "-i", "testsrc=size=160x120:rate=5", "-t", "2", "-an",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", mp4]
    r = subprocess.run(cmd, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    run_analyze([mp4], expect_rc=0)
    doc = load(mp4 + ".enf.json")
    assert doc["status"] == "no_audio", doc
    assert doc["series"] == [] and doc["discontinuities"] == []
    return doc


def test_nominal_50(tmp: str):
    dur = 24.0
    t = np.arange(int(dur * FS)) / FS
    f0 = 50.020
    sig = synth_harmonics(np.full_like(t, f0))  # 50.02, 100.04, 150.06, 200.08 Hz
    wav = os.path.join(tmp, "nominal50.wav")
    write_wav(wav, sig)
    run_analyze([wav, "--nominal-hz", "50", "--window-s", "8", "--hop-s", "1"])
    doc = load(wav + ".enf.json")
    assert doc["status"] == "ok", doc.get("status")
    assert doc["harmonic_used"] in (50.0, 100.0, 150.0, 200.0)
    med = doc["summary"]["median_freq_hz"]
    assert abs(med - 50.02) < 0.004, med
    return doc


def test_compare_and_report(tmp: str, doc_a: dict):
    # Construir B como A retrasada d=3 s: B(t)=A(t-d) => timestamps de B = t+d
    d = 3.0
    doc_b = json.loads(json.dumps(doc_a))
    doc_b["series"] = [[(row[0] + d if row[0] is not None else None), row[1],
                        row[2] if len(row) > 2 else None] for row in doc_a["series"]]
    doc_b["input"] = dict(doc_a.get("input") or {})
    doc_b["input"]["path"] = "/tmp/synthetic_delayed.enf.json"
    path_a = os.path.join(tmp, "cmp_a.enf.json")
    path_b = os.path.join(tmp, "cmp_b.enf.json")
    json.dump(doc_a, open(path_a, "w", encoding="utf-8"))
    json.dump(doc_b, open(path_b, "w", encoding="utf-8"))
    out = os.path.join(tmp, "cmp.json")
    r = subprocess.run([sys.executable, COMPARE, path_a, path_b, "--out", out],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    res = load(out)
    assert res["status"] == "ok", res
    assert abs(res["lag_s"] - d) < 1.0, res
    assert res["max_correlation"] > 0.9, res["max_correlation"]
    # Reporte HTML
    html_path = os.path.join(tmp, "report.html")
    r = subprocess.run([sys.executable, REPORT, path_a, "--out", html_path],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr
    txt = open(html_path, encoding="utf-8").read()
    assert "<svg" in txt and "Heatmap" in txt and "limitaciones" in txt.lower()
    assert "http://" not in txt and "https://" not in txt
    return res


def main():
    tmp = tempfile.mkdtemp(prefix="enf_test_", dir="/tmp/opencode")
    failures = []
    try:
        tests = [
            ("constante 60.03 Hz + esquema JSON", lambda: test_constant_frequency_and_schema(tmp)),
            ("seguimiento FM", lambda: test_fm_tracking(tmp)),
            ("discontinuidad sintética", lambda: test_splice_discontinuity(tmp)),
            ("ruido sin red (negativo)", lambda: test_noise_negative(tmp)),
            ("clip corto", lambda: test_short_clip(tmp)),
            ("sin audio -> no_audio", lambda: test_no_audio(tmp)),
            ("nominal 50 Hz configurable", lambda: test_nominal_50(tmp)),
        ]
        constant_doc = None
        for name, fn in tests:
            try:
                res = fn()
                if name.startswith("constante"):
                    constant_doc = res
                print(f"PASS · {name}")
            except Exception as exc:
                failures.append((name, str(exc)))
                print(f"FAIL · {name}: {exc}")
        try:
            res = test_compare_and_report(tmp, constant_doc)
            print(f"PASS · compare + reporte HTML (r={res['max_correlation']}, lag={res['lag_s']})")
        except Exception as exc:
            failures.append(("compare + reporte HTML", str(exc)))
            print(f"FAIL · compare + reporte HTML: {exc}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\nRESULTADO: {len(failures)} fallos")
    for name, err in failures:
        print(f" - {name}: {err}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
