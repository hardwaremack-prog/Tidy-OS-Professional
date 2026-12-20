#!/bin/bash
# Opens Minecraft: Java Edition through Prism Launcher, the free launcher that has a version for the Pi
# (Mojang's own launcher doesn't). The game itself comes from Mojang after you sign in with the account that owns it.
#   play.sh               play; the first time it downloads Prism Launcher (about 100 MB)
#   play.sh --uninstall   removes the launcher, keeps your worlds
here="$(dirname "$(readlink -f "$0")")"
base="${XDG_DATA_HOME:-$HOME/.local/share}/rpi-installer/minecraft"
api="https://api.github.com/repos/PrismLauncher/PrismLauncher/releases/latest"
name="PrismLauncher-Linux-aarch64.AppImage"

if [ "${1:-}" = "--uninstall" ]; then rm -rf -- "$base"; echo "Removed. Your worlds are still in ~/.local/share/PrismLauncher"; exit 0; fi
[ "$(getconf LONG_BIT)$(uname -m)" = 64aarch64 ] || { zenity --error --text "Minecraft needs the 64-bit Raspberry Pi OS." 2>/dev/null; exit 1; }

get() {      # the newest Prism Launcher into $base/new, checked against GitHub's own checksum
    local j t u s
    mkdir -p "$base" && t="$(mktemp -d "$base/dl.XXXXXX")" || return 1
    j="$(curl -fsSL --max-time 30 "$api")" &&
    u="$(jq -r --arg n "$name" '.assets[]|select(.name==$n)|.browser_download_url' <<<"$j")" &&
    s="$(jq -r --arg n "$name" '.assets[]|select(.name==$n)|.digest' <<<"$j")" && [ -n "$u" ] || { rm -rf "$t"; return 1; }
    [ "$(cat "$base/app/.sha" 2>/dev/null)" = "$s" ] && { rm -rf "$t"; touch "$base/checked"; return 0; }
    curl -fL ${QUIET:+-sS} -o "$t/p.AppImage" "$u" && [ "sha256:$(sha256sum "$t/p.AppImage" | cut -d' ' -f1)" = "$s" ] &&
    chmod +x "$t/p.AppImage" && (cd "$t" && ./p.AppImage --appimage-extract >/dev/null) || { rm -rf "$t"; return 1; }
    local d; d="$(find "$t" -maxdepth 2 -name AppRun -printf '%h\n' | head -1)"; [ -n "$d" ] || { rm -rf "$t"; return 1; }
    echo "$s" > "$d/.sha"; rm -rf "$base/new"; mv "$d" "$base/new"; rm -rf "$t"; touch "$base/checked"
}
swap() { if [ -d "$base/new" ]; then rm -rf "$base/app"; mv "$base/new" "$base/app"; fi; }

swap
if [ ! -x "$base/app/AppRun" ]; then
    if [ ! -t 0 ]; then exec x-terminal-emulator -e "bash '$here/play.sh'"; fi
    echo "Getting Prism Launcher, the Minecraft launcher for the Pi (about 100 MB)."
    if ! get; then read -r -p "It didn't finish. Check the internet and open the icon again. Press Enter to close. " _; exit 1; fi
    swap
    echo; echo "Ready. In the window that opens: sign in with the Microsoft account that owns Minecraft: Java Edition,"
    echo "then press Add Instance, pick a version and press Launch."; sleep 4
elif [ -n "$(find "$base/checked" -mtime +7 2>/dev/null)" ]; then      # a newer one is ready for the next time you open it
    (QUIET=1 get >/dev/null 2>&1 &)
fi

# The Pi's graphics can do what Minecraft 1.17 and newer ask for, but report an older number, so Minecraft won't start without this.
if grep -aqi "raspberry pi" /proc/device-tree/model 2>/dev/null; then
    export MESA_GL_VERSION_OVERRIDE=3.3 MESA_GLSL_VERSION_OVERRIDE=330
fi
cd "$HOME" && exec "$base/app/AppRun"
