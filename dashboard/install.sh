#!/bin/bash
# Puts Tidy Dashboard on a Raspberry Pi you already have (or updates it):
#   curl -fsSL https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main/dashboard/install.sh | sudo bash
# To take it off again, put   -s remove   after   bash
main() {
  set -euo pipefail
  [ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
  local D=/usr/lib/tidyos/dashboard A=/etc/xdg/autostart/tidy-dashboard.desktop M=/usr/share/applications/tidy-dashboard.desktop I=/usr/share/icons/hicolor/128x128/apps/tidyos.png u="${SUDO_USER:-}" r s
  pkill -f "^/usr/bin/python3 $D/tidy_dashboard.py" || true
  if [ "${1:-}" = remove ]; then rm -rf "$D" "$A" "$M"; echo "Tidy Dashboard is off this Pi."; return; fi
  local R="${TIDY_DASHBOARD_FROM:-https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main}" T; T="$(mktemp -d)"; trap "rm -rf '$T'" EXIT
  echo "Getting Tidy Dashboard..."
  curl -fsSL -o "$T/dash.py" "$R/overlay$D/tidy_dashboard.py"; curl -fsSL -o "$T/auto" "$R/overlay$A"; curl -fsSL -o "$T/menu" "$R/overlay$M"; curl -fsSL -o "$T/icon.png" "$R/art/logo-128.png"
  /usr/bin/python3 -c 'import sys; compile(open(sys.argv[1]).read(), "dashboard", "exec")' "$T/dash.py"
  local P="python3-gi python3-gi-cairo gir1.2-gtk-3.0 gir1.2-gtklayershell-0.1 fonts-liberation"
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $P >/dev/null 2>&1 || { apt-get update -qq || true; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq $P >/dev/null; }
  install -d "$D"; install -m 755 "$T/dash.py" "$D/tidy_dashboard.py"; install -Dm 644 "$T/auto" "$A"; install -Dm 644 "$T/menu" "$M"; [ -e "$I" ] || install -Dm 644 "$T/icon.png" "$I"
  # show it now, on the desktop of whoever ran this
  if [ -n "$u" ] && [ "$u" != root ]; then
    r="/run/user/$(id -u "$u")"; s="$(ls "$r" 2>/dev/null | grep -m1 -x 'wayland-[0-9]*' || true)"
    if [ -n "$s" ]; then runuser -u "$u" -- env HOME="$(getent passwd "$u" | cut -d: -f6)" XDG_RUNTIME_DIR="$r" WAYLAND_DISPLAY="$s" DBUS_SESSION_BUS_ADDRESS="unix:path=$r/bus" setsid -f /usr/bin/python3 "$D/tidy_dashboard.py" >/dev/null 2>&1 </dev/null || true; echo "Ready: look at the right side of the desktop."; return; fi
  fi
  echo "Ready. It opens the next time you sign in, or from the menu: Tidy Dashboard."
}
main "$@"
