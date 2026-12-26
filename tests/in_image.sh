#!/bin/bash
# The first start of the image, the way it goes on a Pi: the setup user's desktop starts Tidy Setup by itself.
echo "systemd: $(systemctl is-system-running)"; systemctl --failed --no-legend --plain | head; . /etc/os-release; echo "$PRETTY_NAME"; df -h / | tail -1
W=rpi-first-boot-wizard; cat /etc/pip.conf; chromium --version 2>&1 | tail -1
echo "---- how Raspberry Pi OS ends its own setup"; cat /usr/bin/cancel-rename /usr/lib/userconf-pi/userconf-service 2>/dev/null | head -90; cat /etc/xdg/labwc/autostart
mkdir -p /opt/dt; printf 'Raspberry Pi 5 Model B Rev 1.0' > /opt/dt/model; printf 'raspberrypi,5-model-b\0brcm,bcm2712' > /opt/dt/compatible; chmod -R a+rX /opt/dt
shot() {  # shot USER NAME SECONDS [COMMAND]: a screen with no monitor, drawn in memory; COMMAND runs inside the session
  local uid; uid=$(id -u $1); mkdir -p /run/user/$uid; chown $1 /run/user/$uid; chmod 700 /run/user/$uid; rm -rf /run/user/$uid/wayland-*
  local e="HOME=$(getent passwd $1 | cut -d: -f6) USER=$1 XDG_RUNTIME_DIR=/run/user/$uid WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 XDG_CURRENT_DESKTOP=labwc:wlroots XDG_SESSION_TYPE=wayland LANG=en_US.UTF-8 XDG_MENU_PREFIX=rpd- XDG_CONFIG_DIRS=/etc/xdg"
  printf '#!/bin/bash\nsleep 1; wlr-randr --output HEADLESS-1 --custom-mode 1920x1080\n%s\n' "${4:-true}" > /tmp/$2.sh; chmod 755 /tmp/$2.sh
  setsid runuser -u $1 -- env $e dbus-run-session -- labwc -C /etc/xdg/labwc -s /tmp/$2.sh >/opt/test/$2.log 2>&1 & local p=$!
  sleep "$3"; runuser -u $1 -- env $e WAYLAND_DISPLAY=wayland-0 grim /tmp/$2.png; cp /tmp/$2.png /opt/test/
  [ "${5:-}" = keep ] || { pkill -u $1 labwc; sleep 2; pkill -u $1 -f 'labwc|pcmanfm|wf-panel|chromium'; sleep 1; }; echo "## $2"; tail -5 /opt/test/$2.log
}
KB='N: Name="Keyboard"\nB: KEY=1000000000007 ff9f207ac14057ff febeffdfffefffff fffffffffffffffe\n\n'; mkdir -p /etc/tidyos; printf "$KB" > /etc/tidyos/test-inputs
# Chromium's own sandbox can't start inside a container, and there's no graphics chip here
mkdir -p /etc/chromium.d; echo 'export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox --disable-gpu"' > /etc/chromium.d/zz-test
shot $W setup-welcome 60 true keep
tail -5 /tmp/tidy-setup-browser.log | cut -c1-200
ps aux | grep -E "setupd|chromium" | grep -v grep | cut -c1-150 | head -5; tail -5 /tmp/tidy-setup.log
pkill -f setupd.py; pkill -u $W labwc; sleep 3; rm -rf /run/tidy-setup
python3 -c 'import sys; sys.path.insert(0, "/usr/lib/tidyos"); import phone; assert phone.inputs()[0] and "svg" in phone.qr("x"); phone.bt_tool().bt_pair; print("phone parts ok")'; command -v dnsmasq nmcli
RPI_PORTAL_DT=/opt/dt python3 /usr/lib/tidyos/setupd.py >/opt/test/setupd.log 2>&1 &
for _ in $(seq 40); do [ -s /run/tidy-setup/url ] && break; sleep .5; done
python3 /opt/test/drive_setup.py
echo "---- what it left behind"
id charles; getent shadow charles | cut -c1-12; ls /etc/sudoers.d; cat /etc/timezone /etc/hostname; grep LAYOUT /etc/default/keyboard; grep autologin-user= /etc/lightdm/lightdm.conf; cat /etc/systemd/system/getty@tty1.service.d/autologin.conf
find /home/charles/Desktop -maxdepth 1 | sort; ls "/home/charles/Desktop/Pi Tools" /home/charles/Desktop/Apps | tr '\n' ';'; find /home/charles ! -user charles | head; ls /opt
G="/home/charles/Desktop/Games/Install OpenArena.desktop"; [ ! -e /usr/games/openarena ] && [ -x "$G" ] && [ -e /home/charles/.local/share/applications/tidy-get-openarena.desktop ] && [ -e "$(grep ^Icon= "$G" | cut -d= -f2)" ] && runuser -u charles -- env HOME=/home/charles "$(grep ^Exec= "$G" | cut -d= -f2)" </dev/null | grep -q "No internet yet" && [ -x "$G" ] && echo "OpenArena button: ok"
echo "---- after a restart"; /usr/lib/tidyos/cleanup.sh; echo "cleanup $?"; getent passwd $W || echo "setup user is gone"; ls /etc/sudoers.d; systemctl is-enabled tidy-cleanup userconfig
for p in 8080 8780 8790 8775 8070 8470 8410; do printf "port %s: " $p; curl -s -m 4 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:$p/; done
systemctl restart tidy-finder; sleep 3; curl -s -m 5 http://127.0.0.1:8465/about; echo; curl -s -m 4 -o /dev/null -w 'Tidy Finder: %{http_code}\n' http://127.0.0.1:8465/; systemctl --failed --no-legend --plain
shot charles desktop 30
for s in tidyos pro computer; do shot charles dashboard-$s 34 "sleep 14; /usr/bin/python3 /usr/lib/tidyos/dashboard/tidy_dashboard.py --style $s & sleep 5; pgrep -f tidy_dashboard.py >/dev/null && touch /tmp/dash-$s"; [ -e /tmp/dash-$s ] && echo "Dashboard $s: ok"; done; rm -f /home/charles/.config/tidyos/dashboard.json
shot charles menu 34 'sleep 22; wfpanelctl smenu menu'
shot charles tidyos-pro 70 'sleep 12; /usr/lib/tidyos/tidyos-pro-open.sh'
curl -s -m 4 -o /dev/null -w 'TidyOS Pro: %{http_code}\n' http://127.0.0.1:8480/; tail -5 /home/charles/.cache/tidyos-pro.log
shot charles portal 45 'sleep 10; for f in ~/Desktop/Pi*Portal.desktop; do sh -c "$(grep -m1 ^Exec= "$f" | cut -d= -f2-)"; done'
grep -n '   !' -B6 /var/log/tidy-setup.log | cut -c1-240 | head -120
