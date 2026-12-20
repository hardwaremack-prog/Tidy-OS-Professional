#!/bin/bash
# Opens Counter-Strike 1.6 with the files from your own Steam copy. The engine is Xash3D FWGS and the game code is CS16Client,
# both free projects. CS16Client has no ready-made version for the Pi, so the first time this builds it (some minutes).
#   play.sh               play
#   play.sh --build       builds the game code again
#   play.sh --uninstall   removes it all, your copied Counter-Strike files too
here="$(dirname "$(readlink -f "$0")")"
base="${XDG_DATA_HOME:-$HOME/.local/share}/rpi-installer/counter-strike"
COMMIT=95d69f01dfb117605fe0d5e002f592247bf0875f
ENGINE=https://github.com/FWGS/xash3d-fwgs/releases/download/continuous/xash3d-fwgs-linux-arm64.tar.gz

if [ "${1:-}" = --uninstall ]; then rm -rf -- "$base"; echo "Removed."; exit 0; fi
[ "$(getconf LONG_BIT)$(uname -m)" = 64aarch64 ] || { zenity --error --text "Counter-Strike needs the 64-bit Raspberry Pi OS."; exit 1; }

# a Counter-Strike 1.6 folder is "cstrike" next to "valve" (Counter-Strike: Source has no "valve")
look() {
    find "$@" -maxdepth 8 -type d -iname cstrike -not -path "$base/*" 2>/dev/null | while read -r c; do
        if [ -f "$c/liblist.gam" ] && [ -d "$(dirname "$c")/valve" ]; then dirname "$c"; break; fi
    done
}
have_files() { [ -f "$base/game/.copied" ]; }

if ! have_files; then
    from="$(look "$HOME" /media /mnt)"
    while [ -z "$from" ]; do
        zenity --question --title "Counter-Strike 1.6" --width 460 --ok-label "Choose the folder" --cancel-label "Close" \
            --text "Counter-Strike 1.6 needs the files from your own Steam copy.\n\nOn the PC that has it, open <b>steamapps/common/Half-Life</b>, copy the <b>cstrike</b> and <b>valve</b> folders to a USB stick, and plug it into this Pi.\n\nNo copy? <b>AssaultCube</b> is a free game of the same kind. It's in the portal under Games." || exit 0
        d="$(zenity --file-selection --directory --title "The folder that has cstrike and valve in it")" || continue
        from="$(look "$d")"; [ -n "$from" ] || zenity --error --width 400 --text "There's no cstrike folder with a valve folder next to it in there."
    done
    if [ ! -t 0 ]; then exec x-terminal-emulator -e "bash '$here/play.sh'"; fi
    echo "Copying your Counter-Strike files from $from. This is only needed once."
    mkdir -p "$base/game"
    for n in valve cstrike; do
        src="$(find "$from" -maxdepth 1 -type d -iname $n | head -1)"
        mkdir -p "$base/game/$n" && cp -r --no-preserve=mode -- "$src/." "$base/game/$n/" || { read -r -p "The copy didn't finish. Is there 1 GB free? Press Enter to close. " _; exit 1; }
    done
    touch "$base/game/.copied"
fi

build() {
    local w; w="$(mktemp -d "$base/build.XXXXXX")" || return 1
    echo; echo "Getting the Xash3D engine."
    curl -fL -o "$w/e.tgz" "$ENGINE" && mkdir "$w/e" && tar xzf "$w/e.tgz" -C "$w/e" || { rm -rf "$w"; return 1; }
    echo; echo "Building the game code for this Pi. This takes a while, and only happens once."
    git clone -q https://github.com/Velaron/cs16-client "$w/c" && git -C "$w/c" checkout -q "$COMMIT" && git -C "$w/c" submodule update -q --init --recursive &&
    cmake -S "$w/c" -B "$w/b" -DCMAKE_BUILD_TYPE=Release >"$base/build.log" 2>&1 && cmake --build "$w/b" -j"$(nproc)" 2>&1 | tee -a "$base/build.log" | grep --line-buffered '^\[' ; [ "${PIPESTATUS[0]}" = 0 ] &&
    cmake --install "$w/b" --prefix "$w/i" >>"$base/build.log" 2>&1 || { rm -rf "$w"; return 1; }
    local x; x="$(dirname "$(find "$w/e" -type f -name xash3d | head -1)")"
    cp -r "$x/." "$base/game/" && cp -r "$w/i/." "$base/game/" && echo "$COMMIT" > "$base/game/.built"; local r=$?
    rm -rf "$w"; return $r
}
if [ "${1:-}" = --build ] || [ "$(cat "$base/game/.built" 2>/dev/null)" != "$COMMIT" ]; then
    if [ ! -t 0 ]; then exec x-terminal-emulator -e "bash '$here/play.sh' --build"; fi
    if ! build; then read -r -p "That didn't finish. Details are in $base/build.log. Press Enter to close. " _; exit 1; fi
fi
[ "${1:-}" = --build ] && shift
cd "$base/game" && export LD_LIBRARY_PATH="$PWD${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}" && exec ./xash3d -game cstrike "$@"
