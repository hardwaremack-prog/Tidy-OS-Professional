#!/bin/bash
# The "Install OpenArena" icon. The game is too big to fit on the card, so this gets it with the Installer Portal.
# When it's in, this icon goes away and OpenArena's own icon is there instead.
P="$HOME/.local/share/rpi-installer/portal/portal.py"; G=/usr/games/openarena
D="$(xdg-user-dir DESKTOP 2>/dev/null)"; D="${D:-$HOME/Desktop}"
tidy() { rm -f "$D/Games/Install OpenArena.desktop" "$HOME/.local/share/applications/tidy-get-openarena.desktop"; }
stop() { echo; echo "  $1"; echo; read -r -p "  Press Enter to close. " _; exit "${2:-1}"; }
echo; echo "  OpenArena: a free, fast arena shooter. It downloads about 420 MB, once."; echo
if [ ! -x "$G" ]; then
  [ -f "$P" ] || stop "The Installer Portal isn't on this Pi, so this can't install it."
  curl -sI -m 15 -o /dev/null http://deb.debian.org/ || stop "No internet yet. Connect to Wi-Fi from the top right of the screen, then click this again."
  [ "$(df --output=avail -k / | tail -1)" -gt 1500000 ] || stop "Not enough room. It needs about 1.5 GB free."
  python3 "$P" --install openarena
  [ -x "$G" ] || stop "It didn't finish. Click the icon again to have another try."
  tidy; stop "OpenArena is in. Open it from the Games folder or the menu. Have fun!" 0
fi
[ -e "$D/Games/OpenArena.desktop" ] || python3 "$P" --install openarena
tidy; stop "OpenArena is already on this Pi. Open it from the Games folder or the menu." 0
