#!/bin/bash
# Opens Quake III Arena with the files from your own copy, on ioquake3. No copy? It offers OpenArena, the free game
# made for the same engine.   play.sh --openarena  goes straight to that one.   play.sh --find  looks for the files again.
base="$HOME/.q3a/baseq3"
G=/usr/games
full() { [ "$(stat -Lc %s "$1/pak0.pk3" 2>/dev/null || echo 0)" -gt 400000000 ]; }       # (the demo's is much smaller)
look() { find "$@" -maxdepth 8 -type f -iname pak0.pk3 -ipath '*baseq3*' -size +380M -printf '%h\n' 2>/dev/null | grep -vx "$base" | head -1; }

bring() {
    local from="$1" p n
    mkdir -p "$base"
    for p in "$from"/*.[pP][kK]3; do
        n="$(basename "$p" | tr 'A-Z' 'a-z')"
        cp -n -- "$p" "$base/$n.part" && mv -- "$base/$n.part" "$base/$n" || return 1
    done
    if [ -d "$from/../missionpack" ]; then mkdir -p "$base/../missionpack"; cp -n -- "$from"/../missionpack/*.pk3 "$base/../missionpack/" 2>/dev/null; fi
    full "$base"
}

if [ "${1:-}" = --openarena ]; then exec $G/openarena; fi
if [ "${1:-}" = --find ] || ! full "$base"; then
    from="$(look "$HOME" /media /mnt)"
    while [ -z "$from" ]; do
        a="$(zenity --question --title "Quake III Arena" --width 460 --ok-label "Choose the folder" --cancel-label "Close" --extra-button "Play OpenArena (free)" \
             --text "Quake III needs the files from your own copy (the CD, Steam or GOG).\n\nOn the computer that has it, copy the <b>baseq3</b> folder to a USB stick and plug it into this Pi. On Steam it's in <b>steamapps/common/Quake 3 Arena</b>.\n\nOr play OpenArena, a free game of the same kind.")"; rc=$?
        [ "$a" = "Play OpenArena (free)" ] && exec $G/openarena
        [ $rc -eq 0 ] || exit 0
        d="$(zenity --file-selection --directory --title "The folder with pak0.pk3 in it")" || continue
        from="$(look "$d")"; full "$d" && from="$d"
        [ -n "$from" ] || zenity --error --width 400 --text "There's no full-size pak0.pk3 in that folder."
    done
    bring "$from" | zenity --progress --pulsate --auto-close --no-cancel --title "Quake III Arena" --text "Copying your Quake III files. This is only needed once."
    full "$base" || { zenity --error --text "The files couldn't be copied. Is there 600 MB free?"; exit 1; }
fi
if [ ! -f "$base/pak8.pk3" ]; then
    zenity --warning --width 460 --title "Quake III Arena" --text "Your copy doesn't have the last official update (version 1.32), and the game won't start without it.\n\nGet the patch data from <b>ioquake3.org</b> (Extras, then Patch Data), then put its pak1.pk3 to pak8.pk3 into:\n$base"
    exit 1
fi
exec $G/ioquake3 "$@"
