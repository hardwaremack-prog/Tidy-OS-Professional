#!/bin/bash
# Starts TidyOS Pro (if it isn't already running) and opens it in its own window.
U=http://localhost:8480
up() { curl -s -m 2 -o /dev/null $U/; }
up || { mkdir -p "$HOME/.cache"; setsid /usr/lib/tidyos/tidyos-pro >"$HOME/.cache/tidyos-pro.log" 2>&1 </dev/null &
        for _ in $(seq 60); do up && break; sleep 0.25; done; }
B="$(command -v chromium || command -v chromium-browser)"
[ -n "$B" ] && exec "$B" --app=$U --class=tidyos-pro
exec xdg-open $U
