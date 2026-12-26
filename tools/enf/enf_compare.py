#!/usr/bin/env python3
"""Comparación cruzada ENF entre dos sidecars .enf.json (fase 2).

Mide correlación cruzada y desfase temporal entre dos grabaciones que se
suponen simultáneas o solapadas. No prueba autenticidad ni sincronía absoluta:
solo compara las trazas normalizadas de frecuencia extraídas por enf_analyze.py.

Convención de signo:
  lag_s > 0  =>  la traza de B está retrasada respecto a A en `lag_s`
                 (hay que adelantar B ese tiempo para alinearla con A).
  Implementación: r(lag) = corr(A(t), B(t + lag)).
"""
from __future__ import annotations

import argparse
import json
import math
import os
from datetime import datetime, timezone

import numpy as np

SCHEMA_VERSION = "1.0"
TOOL_NAME = "bior-enf-compare"
TOOL_VERSION = "0.1.0"


def _utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _load_series(doc: dict):
    t, f = [], []
    for row in doc.get("series") or []:
        if isinstance(row, (list, tuple)) and len(row) >= 2:
            if row[0] is not None and row[1] is not None:
                try:
                    t.append(float(row[0]))
                    f.append(float(row[1]))
                except (TypeError, ValueError):
                    continue
    return np.asarray(t, dtype=float), np.asarray(f, dtype=float)


def _detrend(t: np.ndarray, y: np.ndarray) -> np.ndarray:
    if len(t) < 2:
        return y - (np.mean(y) if len(y) else 0.0)
    coef = np.polyfit(t, y, 1)
    trend = coef[0] * t + coef[1]
    return y - trend


def _corr(a: np.ndarray, b: np.ndarray) -> float | None:
    if len(a) < 3 or len(b) < 3 or len(a) != len(b):
        return None
    sa = float(np.std(a))
    sb = float(np.std(b))
    if sa <= 1e-15 or sb <= 1e-15:
        return None
    r = float(np.mean((a - np.mean(a)) * (b - np.mean(b))) / (sa * sb))
    if not math.isfinite(r):
        return None
    return max(-1.0, min(1.0, r))


def compare_docs(doc_a: dict, doc_b: dict, path_a: str, path_b: str,
                 max_lag_s: float = 30.0, min_samples: int = 5) -> dict:
    out = {
        "schema_version": SCHEMA_VERSION,
        "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
        "generated_at": _utc_now(),
        "inputs": {
            "a": {"path": os.path.abspath(path_a),
                  "tool": (doc_a.get("tool") or {}).get("name"),
                  "version": (doc_a.get("tool") or {}).get("version"),
                  "status": doc_a.get("status"),
                  "input_sha256": (doc_a.get("input") or {}).get("sha256")},
            "b": {"path": os.path.abspath(path_b),
                  "tool": (doc_b.get("tool") or {}).get("name"),
                  "version": (doc_b.get("tool") or {}).get("version"),
                  "status": doc_b.get("status"),
                  "input_sha256": (doc_b.get("input") or {}).get("sha256")},
        },
        "status": "error",
        "nominal_hz": doc_a.get("nominal_hz"),
        "nominal_hz_match": (doc_a.get("nominal_hz") == doc_b.get("nominal_hz")),
        "max_correlation": None,
        "lag_s": None,
        "lag_convention": "lag_s > 0: B retrasada respecto a A; r(lag)=corr(A(t), B(t+lag))",
        "overlap_s": None,
        "dt_s": None,
        "n_samples_overlap": 0,
        "raw_correlation_at_best_lag": None,
        "peak_prominence_outside_2s": None,
        "notes": [
            "Correlación cruzada de trazas de frecuencia normalizadas; no es una prueba de autenticidad ni de sincronía absoluta.",
            "Requiere que ambas trazas tengan señal ENF suficiente y solapamiento temporal real.",
        ],
    }
    ta, fa = _load_series(doc_a)
    tb, fb = _load_series(doc_b)
    if len(ta) < min_samples or len(tb) < min_samples:
        out["status"] = "insufficient_overlap"
        out["reason"] = "una o ambas trazas no tienen suficientes ventanas válidas"
        return out
    if doc_a.get("nominal_hz") != doc_b.get("nominal_hz"):
        out["status"] = "error"
        out["reason"] = ("nominal_hz distinto entre sidecars: "
                         f"{doc_a.get('nominal_hz')} vs {doc_b.get('nominal_hz')}")
        return out
    # Rejilla temporal común en el solapamiento
    start = max(float(ta.min()), float(tb.min()))
    end = min(float(ta.max()), float(tb.max()))
    if end - start <= 0:
        out["status"] = "insufficient_overlap"
        out["reason"] = "sin solapamiento temporal entre las series"
        return out
    dta = float(np.median(np.diff(ta))) if len(ta) > 1 else 1.0
    dtb = float(np.median(np.diff(tb))) if len(tb) > 1 else 1.0
    dt = max(0.1, min(dta, dtb))
    n = int(math.floor((end - start) / dt)) + 1
    if n < min_samples:
        out["status"] = "insufficient_overlap"
        out["reason"] = "solapamiento demasiado corto para muestrear"
        return out
    grid = start + np.arange(n, dtype=float) * dt
    # Interpolación solo dentro del rango válido de cada serie
    ga = np.interp(grid, ta, fa)
    gb = np.interp(grid, tb, fb)
    da = _detrend(grid, ga)
    db = _detrend(grid, gb)
    max_k = int(round(max_lag_s / dt))
    max_k = max(1, min(max_k, n - min_samples))
    lags, corrs, raw_corrs = [], [], []
    for k in range(-max_k, max_k + 1):
        if k >= 0:
            if n - k < min_samples:
                continue
            aa, bb = da[:n - k], db[k:]
            ra, rb = ga[:n - k], gb[k:]
        else:
            if n + k < min_samples:
                continue
            aa, bb = da[-k:], db[:n + k]
            ra, rb = ga[-k:], gb[:n + k]
        r = _corr(aa, bb)
        if r is None:
            continue
        lags.append(k * dt)
        corrs.append(r)
        raw_corrs.append(_corr(ra, rb) or 0.0)
    if not corrs:
        out["status"] = "insufficient_overlap"
        out["reason"] = "no se pudo calcular correlación (varianza nula o muestras insuficientes)"
        return out
    lags_arr = np.asarray(lags)
    corrs_arr = np.asarray(corrs)
    best_idx = int(np.argmax(corrs_arr))
    best_lag = float(lags_arr[best_idx])
    best_corr = float(corrs_arr[best_idx])
    outside = np.abs(lags_arr - best_lag) > 2.0
    second = float(np.max(corrs_arr[outside])) if np.any(outside) else None
    out.update({
        "status": "ok",
        "reason": None,
        "max_correlation": round(best_corr, 6),
        "lag_s": round(best_lag, 4),
        "overlap_s": round(end - start, 4),
        "dt_s": round(dt, 4),
        "n_samples_overlap": int(n),
        "raw_correlation_at_best_lag": round(float(raw_corrs[best_idx]), 6),
        "peak_prominence_outside_2s": round(best_corr - second, 6) if second is not None else None,
        "best_lag_samples": int(round(best_lag / dt)),
        "method": {
            "interpolation": "linear on common grid",
            "detrend": "per-series linear least squares over overlap",
            "correlation": "Pearson on detrended normalized frequency series",
            "lag_range_s": [-max_lag_s, max_lag_s],
            "min_samples": int(min_samples),
        },
    })
    return out


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Comparación cruzada ENF entre dos sidecars JSON.")
    p.add_argument("a", help="Sidecar .enf.json A")
    p.add_argument("b", help="Sidecar .enf.json B")
    p.add_argument("--out", default=None, help="JSON de salida; '-' para stdout; por defecto stdout")
    p.add_argument("--max-lag-s", type=float, default=30.0)
    p.add_argument("--min-samples", type=int, default=5)
    args = p.parse_args(argv)
    try:
        doc_a = json.load(open(args.a, encoding="utf-8"))
        doc_b = json.load(open(args.b, encoding="utf-8"))
    except Exception as exc:
        res = {"schema_version": SCHEMA_VERSION, "tool": {"name": TOOL_NAME, "version": TOOL_VERSION},
               "generated_at": _utc_now(), "status": "error", "error": str(exc)}
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 2
    res = compare_docs(doc_a, doc_b, args.a, args.b,
                       max_lag_s=args.max_lag_s, min_samples=args.min_samples)
    payload = json.dumps(res, ensure_ascii=False, indent=2, allow_nan=False)
    if args.out == "-" or args.out is None:
        print(payload)
    else:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(payload + "\n")
        print(f"ENF compare {os.path.basename(args.a)} vs {os.path.basename(args.b)}: "
              f"status={res.get('status')} r={res.get('max_correlation')} lag_s={res.get('lag_s')}")
        print(f"out: {args.out}")
    return 0 if res.get("status") in ("ok", "insufficient_overlap") else 2


if __name__ == "__main__":
    raise SystemExit(main())
