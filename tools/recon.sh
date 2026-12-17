#!/bin/bash
set +e
curl -fsSL -o os.img.xz https://downloads.raspberrypi.com/raspios_arm64_latest && xz -dT0 os.img.xz
L=$(sudo losetup -Pf --show os.img); sudo mkdir -p /mnt/r; sudo mount ${L}p2 /mnt/r; sudo mount ${L}p1 /mnt/r/boot/firmware
cd /mnt/r
s(){ echo; echo "######## $*"; }
s user; grep -E ':1000:' etc/passwd etc/group; sudo cat etc/sudoers; ls -la home var/lib/userconf-pi; ls etc/chromium etc/chromium.d usr/share/chromium 2>/dev/null; cat etc/chromium/master_preferences
s colours; cat usr/share/themes/PiXtrix/gtk-3.0/gtk-colours.css; cat usr/share/themes/PiXtrix/index.theme usr/share/themes/PiXtrix/gtk-3.0/settings.ini; ls usr/share/themes/PiXtrix usr/share/themes/PiXtrix/*
s panelcss; grep -n -i "panel\|taskbar\|smenu\|launcher" usr/share/themes/PiXtrix/gtk-3.0/*.css | head -60
s panelstrings; strings usr/bin/wf-panel-pi usr/lib/aarch64-linux-gnu/wf-panel-pi/*.so usr/lib/aarch64-linux-gnu/wf-panel-pi/libsmenu* | grep -i "\.css\|start-here\|icon_size\|position\|rpd-applications\|set_name\|rpi\|smenu\|monitor" | sort -u | head -60; find usr -name '*smenu*'
s smenu; for f in $(find usr/lib -name '*smenu*.so'); do strings $f | grep -i "start-here\|\.menu\|directory\|shutdown\|run\|icon" | head -40; done
s directories; head -50 usr/share/desktop-directories/rpd-{applications,help,settings}.directory
s resize; cat usr/lib/systemd/system/rpi-resize.service; find usr -name '*resize*' | grep -v share/doc | head; cat usr/share/initramfs-tools/scripts/local-premount/*resize* usr/share/initramfs-tools/scripts/*/*resize* 2>/dev/null | head -90
s x; cat etc/xdg/lxsession/rpd-x/desktop.conf etc/xdg/lxsession/rpd-x/autostart; cat etc/cloud/cloud.cfg.d/99_raspberry-pi.cfg; cat etc/apt/sources.list.d/*
s pk2; sudo chroot . dpkg-query -W -f='${Package}\n' | grep -v '^lib' | tr '\n' ' '
cd -; sudo tar czf theme.tgz -C /mnt/r usr/share/themes/PiXtrix etc/xdg/wf-panel-pi etc/xdg/labwc etc/xdg/labwc-greeter etc/xdg/menus/rpd-applications.menu usr/share/desktop-directories; sudo chown $USER theme.tgz
