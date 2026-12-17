#!/bin/bash
# What is inside the current Raspberry Pi OS image (so Tidy OS changes the right files)
set +e
df -h /; nproc; free -g | head -2
curl -fsSLI https://downloads.raspberrypi.com/raspios_arm64_latest | grep -i '^location\|^content-length'
curl -fsSLI https://downloads.raspberrypi.com/raspios_full_arm64_latest | grep -i '^location\|^content-length'
curl -fsSL -o os.img.xz https://downloads.raspberrypi.com/raspios_arm64_latest && xz -dT0 os.img.xz
ls -l os.img; L=$(sudo losetup -Pf --show os.img); lsblk -f $L; sudo mkdir -p /mnt/r; sudo mount ${L}p2 /mnt/r; sudo mount ${L}p1 /mnt/r/boot/firmware
cd /mnt/r; R="sudo chroot /mnt/r"
s(){ echo; echo "######## $*"; }
s boot; ls boot/firmware; cat boot/firmware/cmdline.txt; cat boot/firmware/config.txt; df -h /mnt/r; cat etc/fstab
s cloudinit; cat boot/firmware/user-data boot/firmware/meta-data boot/firmware/network-config 2>/dev/null | head -60; ls etc/cloud etc/cloud/cloud.cfg.d
s firstboot; cat usr/lib/raspberrypi-sys-mods/firstboot; ls usr/lib/raspberrypi-sys-mods usr/lib/userconf-pi
s wizard; sudo cat etc/lightdm/lightdm.conf | grep -v '^#' | grep .; cat etc/xdg/autostart/piwiz.desktop; sudo ls etc/sudoers.d; sudo cat etc/sudoers.d/*; grep -v nologin etc/passwd; cat usr/lib/userconf-pi/userconf; cat usr/bin/cancel-rename
s units; ls etc/systemd/system etc/systemd/system/*.wants; systemctl --root=/mnt/r is-enabled userconfig ssh lightdm cloud-init rpi-resize-swap-file regenerate_ssh_host_keys
s panel; ls -R etc/xdg/wf-panel-pi etc/xdg/labwc etc/xdg/pcmanfm etc/xdg/menus etc/xdg/lxsession 2>/dev/null; cat etc/xdg/wf-panel-pi/* 2>/dev/null; cat etc/xdg/labwc/autostart etc/xdg/labwc/environment; cat etc/xdg/labwc/rc.xml | head -80; ls etc/xdg/labwc-greeter; cat etc/lightdm/pi-greeter.conf; for f in $(find etc/xdg/pcmanfm -type f); do echo "-- $f"; cat $f; done
s menus; cat etc/xdg/menus/*pi-app* etc/xdg/menus/rpd* 2>/dev/null | head -120; ls usr/share/desktop-directories | head -40; dpkg --root=/mnt/r -L wf-panel-pi | grep -v locale | head -60
s themes; ls usr/share/themes usr/share/icons usr/share/plymouth/themes usr/share/rpd-wallpaper usr/share/rpi-wallpaper; find usr/share/themes/PiX* -maxdepth 3 | head -60; cat usr/share/themes/PiXtrix/labwc/themerc usr/share/themes/PiXtrix/openbox-3/themerc 2>/dev/null; find usr/share/icons -name 'start-here*' -o -name 'rpi-logo*' -o -name 'raspberry-pi-logo*' | head; cat usr/share/icons/PiXtrix/index.theme | head -20
s gtk; find usr/share/themes -name '*.css' | xargs wc -l; cat usr/share/themes/PiXtrix/gtk-3.0/gtk.css | head -150; find etc/skel etc/gtk-3.0 etc/xdg/gtk* etc/dconf usr/share/glib-2.0/schemas -name '*override*' -o -path '*skel*' -type f | head -20; cat usr/share/glib-2.0/schemas/*rpd*override usr/share/glib-2.0/schemas/*raspberry*override 2>/dev/null
s plymouth; cat usr/share/plymouth/themes/pix/*.script etc/plymouth/plymouthd.conf; ls usr/share/plymouth/themes/pix; ls usr/lib/aarch64-linux-gnu/plymouth
s packages; $R dpkg-query -W -f='${Package}\n' | tr '\n' ' '
s order; grep -n "do_boot_order()" -A75 usr/bin/raspi-config; grep -n "do_boot_behaviour()" -A75 usr/bin/raspi-config
s release; cat etc/os-release etc/rpi-issue etc/issue; uname -r; ls boot lib/modules
cd /; sudo cp -L /etc/resolv.conf /mnt/r/etc/resolv.conf.ci 2>/dev/null
s sizes; $R du -xsh /usr /opt /var 2>/dev/null
