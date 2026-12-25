#!/bin/bash
# Instala la regla udev que da acceso al Xbox 360 Kinect (motor, audio y
# cámara: 045e:02ad, 045e:02ae, 045e:02b0) a usuarios normales. Requiere sudo.
# Sin esta regla libfreenect falla con LIBUSB_ERROR_ACCESS.
set -euo pipefail

RULES=/etc/udev/rules.d/90-kinect.rules
CONTENT='# B.I.O.R. Cam · Xbox 360 Kinect (libfreenect)
SUBSYSTEM=="usb", ATTR{idVendor}=="045e", ATTR{idProduct}=="02ad", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="045e", ATTR{idProduct}=="02ae", MODE="0666"
SUBSYSTEM=="usb", ATTR{idVendor}=="045e", ATTR{idProduct}=="02b0", MODE="0666"
'

if [ "$(id -u)" -eq 0 ]; then
    printf '%s' "$CONTENT" > "$RULES"
    udevadm control --reload-rules
    udevadm trigger --subsystem-match=usb --attr-match=idVendor=045e
    echo "✔ Regla instalada en $RULES (y dispositivos re-disparados)"
    exit 0
fi

# Re-ejecuta con sudo pidiendo la contraseña de forma interactiva.
echo "Se necesita sudo para escribir $RULES y recargar udev…"
if command -v pkexec >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    TMP=$(mktemp); printf '%s' "$CONTENT" > "$TMP"
    pkexec bash -c "install -m 644 '$TMP' '$RULES' && udevadm control --reload-rules && udevadm trigger --subsystem-match=usb --attr-match=idVendor=045e"
    rm -f "$TMP"
else
    TMP=$(mktemp); printf '%s' "$CONTENT" > "$TMP"
    sudo install -m 644 "$TMP" "$RULES"
    rm -f "$TMP"
    sudo udevadm control --reload-rules
    sudo udevadm trigger --subsystem-match=usb --attr-match=idVendor=045e
fi
echo "✔ Regla instalada en $RULES"
