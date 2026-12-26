#!/usr/bin/env python3
"""Genera un reporte HTML autocontenido (SVG inline, sin JS externo) a partir
de un sidecar .enf.json de enf_analyze.py.

Gráficas útiles, no decorativas:
  1) Traza temporal de frecuencia normalizada (Hz) con ventanas válidas y
     discontinuidades candidatas marcadas.
  2) Heatmap tiempo × armónico de SNR (dB), con tooltips por celda.
  3) Tabla de estadísticas por armónico + resumen QC + procedencia.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
from datetime import datetime, timezone

SCHEMA_VERSION = "1.0"
TOOL_NAME = "bior-enf-report"
TOOL_VERSION = "0.1.0"


def _esc(x) -> str:
    return html.escape(str(x), quote=True)


def _fmt(x, nd=4):
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, (int, float)):
        if isinstance(x, float) and not math.isfinite(x):
            return "—"
        s = f"{x:.{nd}f}"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return s
    return _esc(x)


def _color_for_snr(snr: float, vmin: float, vmax: float) -> str:
    """Paleta secuencial azul -> teal -> ámbar para SNR (bajo -> alto)."""
    if snr is None:
        return "#d7dde8"
    rng = max(vmax - vmin, 1e-9)
    u = max(0.0, min(1.0, (snr - vmin) / rng))
    stops = [(0.0, (233, 238, 247)), (0.25, (191, 219, 254)),
             (0.5, (94, 234, 212)), (0.75, (250, 204, 21)),
             (1.0, (180, 83, 9))]
    for (p1, c1), (p2, c2) in zip(stops, stops[1:]):
        if u <= p2:
            f = (u - p1) / max(p2 - p1, 1e-9)
            rgb = [round(c1[i] + (c2[i] - c1[i]) * f) for i in range(3)]
            return "#%02x%02x%02x" % tuple(rgb)
    return "#b45309"


def _svg_freq_chart(doc: dict, width=920, height=340) -> str:
    series = doc.get("series") or []
    pts = [(r[0], r[1]) for r in series if isinstance(r, list) and len(r) >= 2
           and r[0] is not None and r[1] is not None]
    nominal = float(doc.get("nominal_hz") or 60.0)
    if not pts:
        return ('<svg viewBox="0 0 %d 120" width="100%%" role="img" aria-label="Sin serie válida">'
                '<rect x="0" y="0" width="%d" height="120" fill="#f4f7fb"/>'
                '<text x="50%%" y="62" text-anchor="middle" fill="#64748b" font-family="sans-serif" font-size="14">'
                'Sin ventanas válidas de ENF para graficar</text></svg>' % (width, width))
    ts = [float(t) for t, _ in pts]
    fs = [float(f) for _, f in pts]
    tmin, tmax = min(ts), max(ts)
    if tmax - tmin < 1e-9:
        tmax = tmin + 1.0
    fmin, fmax = min(fs), max(fs)
    span = max(fmax - fmin, 0.01)
    pad = max(span * 0.15, 0.003)
    ymin, ymax = fmin - pad, fmax + pad
    if ymax - ymin < 0.02:
        c = 0.5 * (ymin + ymax)
        ymin, ymax = c - 0.01, c + 0.01
    ml, mr, mt, mb = 74, 22, 18, 42
    pw, ph = width - ml - mr, height - mt - mb
    def sx(t):
        return ml + (float(t) - tmin) / (tmax - tmin) * pw
    def sy(f):
        return mt + (ymax - float(f)) / (ymax - ymin) * ph
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Traza de frecuencia ENF">']
    parts.append(f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>')
    # grid horizontal/vertical
    for i in range(5):
        yv = ymin + (ymax - ymin) * i / 4.0
        y = sy(yv)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#e2e8f0" stroke-width="1"/>')
        parts.append(f'<text x="{ml-8}" y="{y+4:.1f}" text-anchor="end" font-family="monospace" font-size="11" fill="#475569">{yv:.4f}</text>')
    nt = 5
    for i in range(nt + 1):
        tv = tmin + (tmax - tmin) * i / nt
        x = sx(tv)
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ph}" stroke="#eef2f7" stroke-width="1"/>')
        parts.append(f'<text x="{x:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="monospace" font-size="11" fill="#475569">{tv:.1f}</text>')
    # nominal line
    if ymin <= nominal <= ymax:
        y = sy(nominal)
        parts.append(f'<line x1="{ml}" y1="{y:.1f}" x2="{ml+pw}" y2="{y:.1f}" stroke="#94a3b8" stroke-dasharray="5 4" stroke-width="1.2"/>')
        parts.append(f'<text x="{ml+pw-4}" y="{y-6:.1f}" text-anchor="end" font-family="sans-serif" font-size="11" fill="#64748b">nominal {nominal:g} Hz</text>')
    # discontinuity bands
    for d in doc.get("discontinuities") or []:
        t0, t1 = d.get("t_seg_min"), d.get("t_seg_max")
        center = d.get("t_seg_center")
        if center is None:
            continue
        x = sx(center)
        color = "#dc2626" if d.get("kind") == "frequency_jump" else "#7c3aed"
        parts.append(f'<line x1="{x:.1f}" y1="{mt}" x2="{x:.1f}" y2="{mt+ph}" stroke="{color}" stroke-width="1.6" stroke-dasharray="4 3"/>')
        parts.append(f'<text x="{x+4:.1f}" y="{mt+12}" font-family="sans-serif" font-size="10" fill="{color}">{_esc(d.get("kind"))}</text>')
    # series path broken on gaps
    segs = []
    cur = []
    prev_t = None
    for t, f in zip(ts, fs):
        if prev_t is not None and (float(t) - prev_t) > 2.5 * (float(ts[1] - ts[0]) if len(ts) > 1 else 1.0):
            if cur:
                segs.append(cur); cur = []
        cur.append((float(t), float(f)))
        prev_t = float(t)
    if cur:
        segs.append(cur)
    for seg in segs:
        if len(seg) == 1:
            x, y = sx(seg[0][0]), sy(seg[0][1])
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="3.2" fill="#0f766e"/>')
        else:
            dpath = "M " + " L ".join(f"{sx(t):.1f} {sy(f):.1f}" for t, f in seg)
            parts.append(f'<path d="{dpath}" fill="none" stroke="#0f766e" stroke-width="2"/>')
            for t, f in seg:
                parts.append(f'<circle cx="{sx(t):.1f}" cy="{sy(f):.1f}" r="2.4" fill="#0f766e"><title>t={t:.3f}s · f={f:.6f} Hz</title></circle>')
    parts.append(f'<text x="{ml + pw/2:.1f}" y="{height-6}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#334155">tiempo (s) · ventana {doc.get("analysis_params", {}).get("window_s", "?")} s</text>')
    parts.append(f'<text x="16" y="{mt + ph/2:.1f}" transform="rotate(-90 16 {mt + ph/2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#334155">frecuencia normalizada (Hz)</text>')
    parts.append("</svg>")
    return "".join(parts)


def _svg_snr_heatmap(doc: dict, width=920) -> str:
    harmonics = doc.get("harmonics_hz") or []
    windows = doc.get("windows") or []
    if not harmonics or not windows:
        return ('<svg viewBox="0 0 920 100" width="100%" role="img" aria-label="Heatmap vacío">'
                '<rect width="920" height="100" fill="#f4f7fb"/>'
                '<text x="460" y="54" text-anchor="middle" fill="#64748b" font-family="sans-serif" font-size="14">'
                'Sin ventanas para heatmap de SNR</text></svg>')
    rows = len(harmonics)
    ml, mr, mt, mb = 78, 100, 22, 42
    cw = width - ml - mr
    cell_w = cw / max(len(windows), 1)
    cell_h = 34
    ph = rows * cell_h
    height = mt + ph + mb
    vals = []
    for wdw in windows:
        for h in harmonics:
            hkey = str(int(round(h))) if float(h).is_integer() else str(h)
            est = (wdw.get("harmonic_estimates") or {}).get(hkey) or {}
            if est.get("snr_db") is not None:
                vals.append(float(est["snr_db"]))
    if vals:
        vmin = min(min(vals), 0.0)
        vmax = max(max(vals), 12.0)
    else:
        vmin, vmax = 0.0, 12.0
    parts = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" aria-label="Heatmap SNR por armónico y tiempo">']
    parts.append(f'<rect width="{width}" height="{height}" fill="#ffffff"/>')
    t_first = windows[0].get("t_seg", 0.0) or 0.0
    t_last = windows[-1].get("t_seg", 0.0) or 0.0
    for r, h in enumerate(harmonics):
        hkey = str(int(round(h))) if float(h).is_integer() else str(h)
        y = mt + r * cell_h
        parts.append(f'<text x="{ml-8}" y="{y + cell_h/2 + 4:.1f}" text-anchor="end" font-family="monospace" font-size="11" fill="#334155">{_fmt(h, 0)} Hz</text>')
        for c, wdw in enumerate(windows):
            est = (wdw.get("harmonic_estimates") or {}).get(hkey) or {}
            snr = est.get("snr_db")
            x = ml + c * cell_w
            fill = _color_for_snr(snr, vmin, vmax)
            t = wdw.get("t_seg")
            freqs = est.get("freq_hz")
            valid = bool(est.get("valid"))
            stroke = "#0f172a" if valid else "#cbd5e1"
            parts.append(
                f'<rect x="{x:.2f}" y="{y}" width="{max(cell_w, 0.5):.2f}" height="{cell_h}" '
                f'fill="{fill}" stroke="{stroke}" stroke-width="0.5">'
                f'<title>{_fmt(h, 0)} Hz · t={_fmt(t, 2)} s · SNR={_fmt(snr, 2)} dB · '
                f'f={_fmt(freqs, 4)} Hz · válida={_fmt(valid)}</title></rect>')
    # axes: time labels
    n_lab = max(2, min(6, len(windows)))
    if t_last > t_first:
        for i in range(n_lab + 1):
            frac = i / n_lab
            x = ml + frac * cw
            tv = t_first + (t_last - t_first) * frac
            parts.append(f'<text x="{x:.1f}" y="{mt+ph+18}" text-anchor="middle" font-family="monospace" font-size="11" fill="#475569">{tv:.1f}</text>')
    # color bar
    cb_x = ml + cw + 22
    cb_w = 14
    steps = 40
    for i in range(steps):
        frac = i / (steps - 1)
        snr_v = vmin + (vmax - vmin) * frac
        y = mt + ph - (i + 1) / steps * ph
        parts.append(f'<rect x="{cb_x}" y="{y:.2f}" width="{cb_w}" height="{ph/steps + 0.6:.2f}" fill="{_color_for_snr(snr_v, vmin, vmax)}"/>')
    parts.append(f'<rect x="{cb_x}" y="{mt}" width="{cb_w}" height="{ph}" fill="none" stroke="#94a3b8" stroke-width="1"/>')
    parts.append(f'<text x="{cb_x + cb_w + 6}" y="{mt + 8}" font-family="monospace" font-size="10" fill="#334155">{vmax:.1f} dB</text>')
    parts.append(f'<text x="{cb_x + cb_w + 6}" y="{mt + ph}" font-family="monospace" font-size="10" fill="#334155">{vmin:.1f} dB</text>')
    parts.append(f'<text x="{ml + cw/2:.1f}" y="{height-6}" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#334155">tiempo (s) · celda = ventana × armónico</text>')
    parts.append(f'<text x="16" y="{mt + ph/2:.1f}" transform="rotate(-90 16 {mt + ph/2:.1f})" text-anchor="middle" font-family="sans-serif" font-size="12" fill="#334155">armónico</text>')
    parts.append("</svg>")
    return "".join(parts)


def build_report(doc: dict) -> str:
    title = f"B.I.O.R. Cam · ENF · {os.path.basename(((doc.get('input') or {}).get('path')) or 'grabación')}"
    status = doc.get("status")
    status_color = {"ok": "#15803d", "insufficient_signal": "#b45309",
                    "no_audio": "#64748b", "error": "#b91c1c"}.get(status, "#475569")
    summary = doc.get("summary") or {}
    ci = summary.get("block_bootstrap_ci95_hz") or [None, None]
    cards = [
        ("Estado", _fmt(status), f"motivo: {_fmt(doc.get('reason'))}"),
        ("Nominal", f"{_fmt(doc.get('nominal_hz'))} Hz", "red eléctrica México = 60 Hz"),
        ("Armónico usado", f"{_fmt(doc.get('harmonic_used'))} Hz", "mejor SNR normalizado a 60 Hz"),
        ("SNR mediana", f"{_fmt(doc.get('snr_db'), 2)} dB", "ventanas válidas"),
        ("Cobertura", _fmt(doc.get("coverage_ratio"), 3),
         f"{summary.get('valid_windows', 0)}/{summary.get('total_windows', 0)} ventanas"),
        ("Frecuencia mediana", f"{_fmt(summary.get('median_freq_hz'), 5)} Hz",
         f"MAD {_fmt(summary.get('freq_mad_hz'), 5)} Hz"),
        ("IC 95% bootstrap", f"[{_fmt(ci[0], 5)}, {_fmt(ci[1], 5)}] Hz",
         "exploratorio, bloques móviles"),
        ("Discontinuidades", str(len(doc.get("discontinuities") or [])),
         "anomalías para revisar, no prueba de edición"),
    ]
    cards_html = "".join(
        f'<div class="card"><div class="k">{_esc(k)}</div><div class="v">{_esc(v)}</div>'
        f'<div class="s">{_esc(s)}</div></div>' for k, v, s in cards)
    per_rows = []
    for hkey, ph in (doc.get("per_harmonic") or {}).items():
        per_rows.append(
            "<tr>"
            f"<td>{_esc(ph.get('harmonic_hz', hkey))} Hz</td>"
            f"<td>{_esc(ph.get('valid_windows', 0))}</td>"
            f"<td>{_fmt(ph.get('median_snr_db'), 2)}</td>"
            f"<td>{_fmt(ph.get('median_freq_hz'), 6)}</td>"
            f"<td>{_fmt(ph.get('median_freq_harmonic_scale_hz'), 6)}</td>"
            "</tr>")
    per_html = "".join(per_rows) or '<tr><td colspan="5">Sin datos por armónico</td></tr>'
    disc_rows = []
    for d in doc.get("discontinuities") or []:
        kind = d.get("kind")
        metric = (f"Δf={_fmt(d.get('jump_hz_max_abs'), 5)} Hz" if kind == "frequency_jump"
                  else f"Δφ={_fmt(d.get('phase_residual_rad_max_abs'), 3)} rad")
        disc_rows.append(
            "<tr>"
            f"<td>{_esc(kind)}</td>"
            f"<td>{_fmt(d.get('t_seg_min'), 2)} – {_fmt(d.get('t_seg_max'), 2)} s</td>"
            f"<td>{', '.join(_fmt(h, 0) + ' Hz' for h in (d.get('harmonics_hz') or []))}</td>"
            f"<td>{_esc(metric)}</td>"
            f"<td>solo revisión</td>"
            "</tr>")
    disc_html = "".join(disc_rows) or '<tr><td colspan="5">Sin anomalías candidatas</td></tr>'
    params = doc.get("analysis_params") or {}
    params_html = "".join(
        f"<tr><td><code>{_esc(k)}</code></td><td>{_esc(json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v)}</td></tr>"
        for k, v in params.items())
    inp = doc.get("input") or {}
    prov = [
        ("Archivo", inp.get("path")),
        ("SHA-256", inp.get("sha256")),
        ("Tamaño", inp.get("size_bytes")),
        ("Duración", inp.get("duration_s")),
        ("Códec audio", inp.get("audio_codec")),
        ("Sample rate original", inp.get("audio_sample_rate")),
        ("Canales originales", inp.get("audio_channels")),
        ("source_stage", doc.get("source_stage")),
        ("generado", doc.get("generated_at")),
        ("herramienta", f"{doc.get('tool', {}).get('name')} {doc.get('tool', {}).get('version')}"),
    ]
    prov_html = "".join(f"<tr><td>{_esc(k)}</td><td><code>{_esc(v)}</code></td></tr>" for k, v in prov if v is not None)
    limits = "".join(f"<li>{_esc(x)}</li>" for x in (doc.get("limitations") or []))
    freq_svg = _svg_freq_chart(doc)
    heat_svg = _svg_snr_heatmap(doc)
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(title)}</title>
<style>
:root {{ --ink:#0f172a; --muted:#475569; --line:#dbe3ee; --bg:#f4f7fb; --card:#ffffff; --teal:#0f766e; --amber:#b45309; --violet:#6d28d9; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; padding:28px; background:var(--bg); color:var(--ink); font-family:"Segoe UI",system-ui,-apple-system,sans-serif; }}
header {{ max-width:1180px; margin:0 auto 18px; display:flex; flex-wrap:wrap; gap:12px; justify-content:space-between; align-items:flex-end; }}
h1 {{ margin:0; font-size:22px; letter-spacing:-.01em; }}
.badge {{ display:inline-block; padding:4px 10px; border-radius:999px; color:#fff; background:{status_color}; font-weight:700; font-size:13px; }}
.sub {{ color:var(--muted); font-size:13px; }}
main {{ max-width:1180px; margin:0 auto; }}
.grid {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(255px,1fr)); gap:12px; margin:14px 0 18px; }}
.card {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }}
.card .k {{ font-size:11px; text-transform:uppercase; letter-spacing:.07em; color:var(--muted); }}
.card .v {{ font-family:ui-monospace,monospace; font-size:20px; font-weight:700; margin:4px 0; }}
.card .s {{ font-size:11px; color:var(--muted); }}
.panel {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:16px; margin:14px 0; }}
.panel h2 {{ margin:0 0 8px; font-size:16px; }}
.note {{ background:#fff7ed; border:1px solid #fed7aa; color:#7c2d12; border-radius:10px; padding:10px 14px; font-size:13px; margin:14px 0; }}
table {{ border-collapse:collapse; width:100%; font-size:13px; }}
th, td {{ border-bottom:1px solid var(--line); padding:7px 8px; text-align:left; vertical-align:top; }}
th {{ color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:.05em; }}
code {{ font-family:ui-monospace,monospace; font-size:12px; background:#eef3f9; padding:1px 4px; border-radius:4px; word-break:break-all; }}
ul {{ margin:6px 0 0 18px; color:var(--muted); font-size:13px; }}
footer {{ max-width:1180px; margin:18px auto 0; color:var(--muted); font-size:12px; }}
</style>
</head>
<body>
<header>
  <div><h1>Análisis ENF · B.I.O.R. Cam</h1>
  <div class="sub">{_esc(inp.get('path'))}</div></div>
  <div><span class="badge">{_esc(status)}</span></div>
</header>
<main>
<div class="grid">{cards_html}</div>
<div class="note"><strong>Alcance:</strong> análisis de la traza de frecuencia de red eléctrica (60 Hz nominal en México) en audio local. <strong>No</strong> estima fechas ni autenticidad sin una base histórica local explícita; las discontinuidades son anomalías candidatas para revisión manual. ENF visual (120 Hz por parpadeo) no está incluido.</div>
<div class="panel"><h2>1 · Traza de frecuencia normalizada (armónico con mejor SNR por ventana)</h2>{freq_svg}</div>
<div class="panel"><h2>2 · Heatmap tiempo × armónico · SNR (dB)</h2>{heat_svg}
<div class="sub">Cada celda es una ventana; borde oscuro = ventana válida (supera umbral SNR). El color muestra la SNR estimada del armónico, útil para ver cuál línea sostiene la señal a lo largo del tiempo.</div></div>
<div class="panel"><h2>3 · Resumen por armónico</h2>
<table><thead><tr><th>Armónico</th><th>Ventanas válidas</th><th>SNR mediana (dB)</th><th>Frec. mediana norma (Hz)</th><th>Frec. mediana armónico (Hz)</th></tr></thead><tbody>{per_html}</tbody></table></div>
<div class="panel"><h2>4 · Discontinuidades candidatas (solo revisión)</h2>
<table><thead><tr><th>Tipo</th><th>Ventana temporal</th><th>Armónicos</th><th>Métrica máxima</th><th>Interpretación</th></tr></thead><tbody>{disc_html}</tbody></table></div>
<div class="panel"><h2>5 · Parámetros de análisis</h2>
<table><tbody>{params_html}</tbody></table></div>
<div class="panel"><h2>6 · Procedencia y trazabilidad</h2>
<table><tbody>{prov_html}</tbody></table>
<h2 style="margin-top:14px">Limitaciones</h2><ul>{limits}</ul></div>
</main>
<footer>Generado por {_esc(TOOL_NAME)} {_esc(TOOL_VERSION)} · {_esc(datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"))} · B.I.O.R. · sin recursos externos</footer>
</body>
</html>
"""


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Genera reporte HTML+SVG de un sidecar ENF.")
    p.add_argument("sidecar", help="Archivo .enf.json")
    p.add_argument("--out", default=None, help="Salida .html (defecto: reemplaza .enf.json por .enf.html)")
    args = p.parse_args(argv)
    try:
        doc = json.load(open(args.sidecar, encoding="utf-8"))
    except Exception as exc:
        print(f"error leyendo {args.sidecar}: {exc}")
        return 2
    out = args.out or (args.sidecar[:-9] + ".enf.html" if args.sidecar.endswith(".enf.json") else args.sidecar + ".html")
    html_text = build_report(doc)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write(html_text)
    print(f"reporte: {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
