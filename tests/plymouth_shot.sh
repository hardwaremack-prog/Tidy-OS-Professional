#!/bin/bash
# Draws the start-up and shutdown screens in a virtual window:  tests/plymouth_shot.sh boot out.png
Xvfb :77 -screen 0 ${3:-1920x1080}x24 >/dev/null 2>&1 & X=$!; sleep 1; export DISPLAY=:77
plymouthd --mode=$1 --no-daemon --kernel-command-line="splash plymouth.ignore-serial-consoles" --debug --debug-file=/tmp/ply.log >/dev/null 2>&1 & P=$!; sleep 2
plymouth show-splash; sleep 1
for u in systemd-journald.service systemd-udevd.service boot-firmware.mount systemd-timesyncd.service dbus.service NetworkManager.service wpa_supplicant.service avahi-daemon.service cups.service bluetooth.service theshelf.service tidy-oled.service rpi500-web.service lightdm.service; do plymouth update --status="$u"; sleep .15; done
sleep 1; import -window root "$2"; plymouth quit; sleep 1; kill $P $X 2>/dev/null
