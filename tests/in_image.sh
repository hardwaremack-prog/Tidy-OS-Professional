#!/bin/bash
echo "systemd: $(systemctl is-system-running)"; systemctl --failed --no-legend --plain | head; . /etc/os-release; echo "$PRETTY_NAME"; df -h / | tail -1
W=rpi-first-boot-wizard
runuser -u $W -- sudo -n /usr/bin/python3 /usr/lib/tidyos/setupd.py >/opt/test/setupd.log 2>&1 &
for _ in $(seq 40); do [ -s /run/tidy-setup/url ] && break; sleep .5; done
shot() {  # shot USER NAME COMMAND: a screen with no monitor, drawn in memory
  local uid; uid=$(id -u $1); mkdir -p /run/user/$uid; chown $1 /run/user/$uid; chmod 700 /run/user/$uid; rm -rf /run/user/$uid/wayland-*
  local e="HOME=$(getent passwd $1 | cut -d: -f6) USER=$1 XDG_RUNTIME_DIR=/run/user/$uid WLR_BACKENDS=headless WLR_LIBINPUT_NO_DEVICES=1 WLR_RENDERER=pixman LIBGL_ALWAYS_SOFTWARE=1 XDG_CURRENT_DESKTOP=labwc:wlroots XDG_SESSION_TYPE=wayland LANG=en_US.UTF-8 XDG_MENU_PREFIX=rpd- XDG_CONFIG_DIRS=/etc/xdg"
  runuser -u $1 -- env $e dbus-run-session -- labwc -C ${4:-/etc/xdg/labwc} -s "$3" >/opt/test/$2.log 2>&1 & local p=$!
  sleep 6; runuser -u $1 -- env $e WAYLAND_DISPLAY=wayland-0 wlr-randr --output HEADLESS-1 --custom-mode 1920x1080 2>&1 | tail -1
  sleep ${5:-22}; runuser -u $1 -- env $e WAYLAND_DISPLAY=wayland-0 wfpanelctl smenu menu 2>/dev/null; [ -n "${6:-}" ] && runuser -u $1 -- env $e WAYLAND_DISPLAY=wayland-0 bash -c "$6" ; sleep 4
  runuser -u $1 -- env $e WAYLAND_DISPLAY=wayland-0 grim /tmp/$2.png; cp /tmp/$2.png /opt/test/; kill $p; sleep 2; pkill -u $1 -f 'labwc|pcmanfm|wf-panel|chromium'; tail -4 /opt/test/$2.log
}
url="$(cat /run/tidy-setup/url)"
shot $W setup-welcome "chromium --kiosk --app=$url --user-data-dir=/tmp/cw --no-first-run --password-store=basic --ozone-platform=wayland --disable-gpu --no-sandbox"
python3 /opt/test/drive_setup.py
echo "---- what it left behind"
id charles; getent passwd 1000; getent shadow charles | cut -c1-12; ls /etc/sudoers.d /usr/local/bin; cat /etc/timezone /etc/hostname; grep LAYOUT /etc/default/keyboard; grep autologin-user= /etc/lightdm/lightdm.conf; ls /etc/xdg/autostart | tr '\n' ' '
find /home/charles/Desktop | sort | head -120; find /home/charles ! -user charles | head
systemctl list-unit-files --state=enabled --no-legend | grep -i "shelf\|tidy\|rpi-app\|rpi[45]00\|poddeck\|pimesh\|ssh"
for p in 8080 8780 8790 8775 8070 8470 8410; do printf "port %s: " $p; curl -s -m 4 -o /dev/null -w '%{http_code}\n' http://127.0.0.1:$p/; done
systemctl --failed --no-legend --plain
shot charles desktop "/usr/bin/pcmanfm-pi & /usr/bin/wf-panel-pi &"
tail -30 /opt/test/setupd.log; grep -n '   !' -B6 /var/log/tidy-setup.log | cut -c1-240 | head -120
