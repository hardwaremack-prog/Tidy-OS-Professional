#!/bin/bash
# Builds TidyOS Pro as an ordinary Linux program for the Pi:  tidyos-pro/build.sh TIDY_PRO_PLUS_DIR OUT_FILE
set -uo pipefail
SRC="$(readlink -f "$1")"; OUT="$(readlink -m "$2")"; cd "$(dirname "$0")"; B="${BUILD:-/tmp/tidyos-pro-build}"; mkdir -p "$B/src"
rsync -a --delete "$SRC/source/TidyOSPro/" "$B/src/app/"; rsync -a --delete "$SRC/libraries/FabGL/src/" "$B/src/fabgl/" || exit 1
python3 patch.py "$B/src" || exit 1
INC="${MORE_INC:-} -I$PWD/shim -I$B/src/fabgl -I$B/src/app"
FL="-std=gnu++2a -O2 -g1 -fpermissive -w -fno-strict-aliasing -DTIDYOS_HTML5 -DTIDYOS_P4 -DTIDY_ALL_APPS=1 -DFABGL_EMULATED_NO=1 -include $PWD/shim/prefix.h"
skip='p4_board|p4_es8311|p4_seriallog|vga_s3|clone|crashlog|usbfiles|oled\.cpp|led\.cpp|vgacontroller|update\.cpp'
ls "$B"/src/app/*.cpp "$B"/src/fabgl/*.cpp "$B"/src/fabgl/*/*.cpp "$PWD"/shim/*.cpp | grep -vE "/($skip)" > "$B/list"
grep -E "/oled\.cpp|/led\.cpp|/clone|/crashlog|/update|/usbfiles|/rf_engine" <(ls "$B"/src/app/*.cpp) | grep -E "${EXTRA:-^$}" >> "$B/list"
xargs -P"$(nproc)" -I{} sh -c 'o="'$B'/$(echo {} | md5sum | cut -c1-8)-$(basename {}).o"; [ "$o" -nt {} ] && [ -z "$ALL" ] || g++ '"$FL $INC"' -c {} -o "$o" 2>"$o.err" || { echo "FAIL {}"; grep -E "error|undefined" "$o.err" | head -${ERRS:-6}; rm -f "$o"; }' < "$B/list"
objs=$(sed 's/$//' "$B/list" | while read -r f; do echo "$B/$(echo "$f" | md5sum | cut -c1-8)-$(basename "$f").o"; done)
W=$(for f in fopen opendir stat lstat mkdir rename unlink remove rmdir open access statvfs truncate utime settimeofday setenv; do printf ' -Wl,--wrap=%s' $f; done)
g++ -o "$OUT" $objs $W ${MORE_LIB:-} -lmbedtls -lmbedx509 -lmbedcrypto -lssl -lcrypto -lsqlite3 -ljpeg -lz -lpthread 2>"$B/link.err" || { echo "LINK"; grep -oE "undefined reference to .*|multiple definition of .*" "$B/link.err" | sort | uniq -c | sort -rn | head -${ERRS:-60}; exit 1; }
ls -l "$OUT"
