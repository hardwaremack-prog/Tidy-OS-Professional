#!/bin/bash
# First start: shows Tidy Setup full screen. Runs in the desktop session of the temporary setup user.
sudo -n /usr/bin/python3 /usr/lib/tidyos/setupd.py >/tmp/tidy-setup.log 2>&1 &
for _ in $(seq 120); do [ -s /run/tidy-setup/url ] && break; sleep 0.5; done
url="$(cat /run/tidy-setup/url 2>/dev/null)"
n=0; more=""
while [ -n "$url" ]; do        # if the browser is closed by accident, bring it straight back
    t=$SECONDS
    chromium --kiosk --app="$url" --user-data-dir=/tmp/tidy-setup-browser --no-first-run --no-default-browser-check \
        --password-store=basic --disable-translate --disable-features=Translate --noerrdialogs $more >>/tmp/tidy-setup-browser.log 2>&1
    [ -e /run/tidy-setup/url ] || break
    [ $((SECONDS - t)) -lt 8 ] && n=$((n + 1)); [ $n -ge 3 ] && more="--disable-gpu"      # keeps stopping at once? Try without the graphics chip
    sleep 1
done
