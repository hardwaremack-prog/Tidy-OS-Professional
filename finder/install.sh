#!/bin/bash
# Puts Tidy Finder on a Raspberry Pi you already have:
#   curl -fsSL https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main/finder/install.sh | sudo bash
# To take it off again, put   -s remove   after   bash
main() {
  set -euo pipefail
  [ "$(id -u)" = 0 ] || { echo "Run it with sudo."; exit 1; }
  local D=/usr/lib/tidyos/finder U=/etc/systemd/system/tidy-finder.service
  if [ "${1:-}" = remove ]; then
    systemctl disable --now tidy-finder 2>/dev/null || true; rm -rf "$D" "$U"; systemctl daemon-reload; echo "Tidy Finder is off this Pi."; return
  fi
  local R="${TIDY_FINDER_FROM:-https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main}" T; T="$(mktemp -d)"; trap "rm -rf '$T'" EXIT
  echo "Getting Tidy Finder..."
  curl -fsSL -o "$T/tidy_finder.py" "$R/overlay/usr/lib/tidyos/finder/tidy_finder.py"
  curl -fsSL -o "$T/finder.html" "$R/overlay/usr/lib/tidyos/finder/finder.html"
  curl -fsSL -o "$T/icon.png" "$R/overlay/usr/share/tidyos/logo.png"
  curl -fsSL -o "$T/unit" "$R/overlay/usr/lib/systemd/system/tidy-finder.service"
  python3 -c 'import sys; compile(open(sys.argv[1]).read(), "finder", "exec")' "$T/tidy_finder.py"
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq avahi-daemon avahi-utils ieee-data >/dev/null 2>&1 || { apt-get update -qq || true; DEBIAN_FRONTEND=noninteractive apt-get install -y -qq avahi-daemon avahi-utils ieee-data >/dev/null || echo "Some extras didn't install, so tidy-finder.local or makers' names may be missing."; }
  install -d "$D"; install -m 644 "$T/tidy_finder.py" "$T/finder.html" "$T/icon.png" "$D/"; install -m 644 "$T/unit" "$U"
  systemctl daemon-reload; systemctl enable -q tidy-finder; systemctl restart tidy-finder
  for _ in $(seq 20); do curl -fs -m 2 http://127.0.0.1:8465/ >/dev/null && ok=1 && break; sleep .5; done
  [ "${ok:-}" ] || { echo "It didn't start. To see why: journalctl -u tidy-finder"; exit 1; }
  echo; echo "Ready. On your phone, on the same Wi-Fi, open:"; echo "   http://tidy-finder.local:8465"; echo "or http://$(hostname -I | cut -d' ' -f1):8465"
}
main "$@"
