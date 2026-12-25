#!/bin/bash
# Runs inside the Raspberry Pi OS image and turns it into Tidy OS.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive LC_ALL=C.UTF-8
VER="$1"; BASE="$2"; S=/usr/share/tidyos
step() { echo; echo "=== $*"; }
printf '#!/bin/sh\nexit 101\n' > /usr/sbin/policy-rc.d; chmod +x /usr/sbin/policy-rc.d      # don't start services while building

step "Packages"
apt-get update -qq
for p in $(grep -v '^#' /tmp/build/packages.txt); do apt-cache show "$p" >/dev/null 2>&1 || { echo "!! no package called $p"; bad=1; }; done; [ -z "${bad:-}" ]
apt-get install -y --no-install-recommends $(grep -v '^#' /tmp/build/packages.txt) 2>&1 | tail -3
for s in mdadm mdcheck_start.timer mdcheck_continue.timer mdmonitor-oneshot.timer smartmontools podman-auto-update.timer podman.socket; do systemctl disable "$s" >/dev/null 2>&1 || true; done
systemctl --global disable fluidsynth.service >/dev/null 2>&1 || true

step "Python parts"
python3 -m pip download -q -d $S/wheels pip setuptools wheel "meshtastic>=2.3" "pyserial>=3.5" "flask>=2.2" "customtkinter>=5.2" "netmiko>=4.3" pytesseract sounddevice "pyrtlsdr==0.2.93"
python3 -m pip config --global set global.find-links $S/wheels >/dev/null; cat /etc/pip.conf; python3 -m pip config list >/dev/null
ls $S/wheels | wc -l

step "The Shelf's parts"
mkdir -p /tmp/shelf && tar xzf $S/bundle/the-shelf.tar.gz -C /tmp/shelf --strip-components=1
( cd /tmp/shelf && n=install; [ -f package-lock.json ] && n=ci; npm $n --omit=dev --no-audit --no-fund --cache $S/npm-cache 2>&1 | tail -3 )
rm -rf /tmp/shelf; du -sh $S/npm-cache

step "TidyOS Pro"
dpkg-query -W -f='${Package}\n' | sort > /tmp/before
apt-get install -y --no-install-recommends $(cat /tmp/build/tidyos-pro/packages.txt) 2>&1 | tail -1
BUILD=/tmp/build/pro ALL=1 bash /tmp/build/tidyos-pro/build.sh /tmp/build/Tidy-Pro-Plus /usr/lib/tidyos/tidyos-pro; strip /usr/lib/tidyos/tidyos-pro; rm -rf /tmp/build/pro
ldd /usr/lib/tidyos/tidyos-pro | awk '/=> \//{print $3}' | while read -r f; do dpkg -S "$(readlink -f "$f")" 2>/dev/null || dpkg -S "${f#/lib}" ; done | cut -d: -f1 | sort -u > /tmp/need; tr '\n' ' ' < /tmp/need; echo
apt-mark manual $(cat /tmp/need) >/dev/null
dpkg-query -W -f='${Package}\n' | sort | comm -13 /tmp/before - | grep -vxFf /tmp/need > /tmp/extra || true
[ -s /tmp/extra ] && apt-get purge -y $(cat /tmp/extra) 2>&1 | tail -1
if ldd /usr/lib/tidyos/tidyos-pro | grep "not found"; then echo "!! TidyOS Pro lost a library"; exit 1; fi
rm -f /tmp/before /tmp/need /tmp/extra; ls -l /usr/lib/tidyos/tidyos-pro

step "Name"
dpkg-divert --local --rename --add /usr/lib/os-release >/dev/null
sed -e "s/^PRETTY_NAME=.*/PRETTY_NAME=\"Tidy OS Professional $VER\"/" -e '/^HOME_URL/d;/^SUPPORT_URL/d;/^BUG_REPORT_URL/d' /usr/lib/os-release.distrib > /usr/lib/os-release
cat >> /usr/lib/os-release <<X
VARIANT="Tidy OS Professional"
VARIANT_ID=tidyos
HOME_URL="https://github.com/hardwaremack-prog/Tidy-OS-Professional"
X
printf 'Tidy OS Professional %s \\n \\l\n\n' "$VER" > /etc/issue
sed -i "s/@VERSION@/$VER/; s/@BASE@/$BASE/" $S/about.json
printf '\nTidy OS Professional %s\nBuilt on Raspberry Pi OS and Debian.\n\n' "$VER" > /etc/motd

step "Look"
T=/usr/share/themes; cp -r $T/PiXtrix $T/TidyOS; sed -i 's/PiXtrix/TidyOS/g' $T/TidyOS/index.theme
c() { sed -i -E "s/^(@define-color $1 ).*/\1$2;/" $T/TidyOS/gtk-3.0/gtk-colours.css; grep -q "^@define-color $1 $2;" $T/TidyOS/gtk-3.0/gtk-colours.css || { echo "theme color $1 is gone"; exit 1; }; }
c bar_bg_color '#0055aa'; c bar_fg_color '#ffffff'; c theme_selected_bg_color '#0055aa'; c theme_selected_fg_color '#ffffff'
c theme_bg_color '#f4f7fb'; c theme_fg_color '#12233a'; c theme_text_color '#12233a'; c borders '#b3c3d6'; c scrollbar_active '#0055aa'; c theme_unfocused_bg_color '#e8eef6'
cat $S/theme/extra.css >> $T/TidyOS/gtk-3.0/gtk-colours.css
R=$T/TidyOS/openbox-3/themerc
r() { grep -q "^$1:" $R || { echo "title bar setting $1 is gone"; exit 1; }; sed -i "s|^$1:.*|$1: $2|" $R; }
r window.active.title.bg.color '#0055aa'; r window.active.label.text.color '#ffffff'; r window.active.border.color '#0055aa'; r window.inactive.title.bg.color '#dbe6f3'
r menu.items.active.bg.color '#0055aa'; r menu.items.active.text.color '#ffffff'
I=/usr/share/icons/TidyOS; mkdir -p $I/scalable/places
{ printf '[Icon Theme]\nName=TidyOS\nComment=Tidy OS Professional\nInherits=PiXtrix,AdwaitaLegacy,Adwaita\nDirectories='; d=""; for s in 16 24 32 48 96; do d="$d${s}x$s/places,"; done; echo "${d}scalable/places"
  for s in 16 24 32 48 96; do printf '\n[%sx%s/places]\nContext=Places\nSize=%s\nType=Fixed\n' $s $s $s; done; printf '\n[scalable/places]\nContext=Places\nSize=48\nMinSize=8\nMaxSize=512\nType=Scalable\n'; } > $I/index.theme
for s in 16 24 32 48 96; do mkdir -p $I/${s}x$s/places; cp $S/theme/menu-$s.png $I/${s}x$s/places/start-here.png; done
cp $S/theme/menu.svg $I/scalable/places/start-here.svg; gtk-update-icon-cache -q $I || true
for s in 64 128 256; do mkdir -p /usr/share/icons/hicolor/${s}x$s/apps; cp $S/theme/logo-$s.png /usr/share/icons/hicolor/${s}x$s/apps/tidyos.png; done
gtk-update-icon-cache -q /usr/share/icons/hicolor || true
cp -r $I/../PiXtrix/cursors $I/cursors 2>/dev/null || true
sed "s/PiXtrix/TidyOS/; s/^cursor-theme='TidyOS'/cursor-theme='PiXtrix'/" /usr/share/glib-2.0/schemas/10_rpd-wayland-core.gschema.override > /usr/share/glib-2.0/schemas/90_tidyos.gschema.override
printf "[org.gnome.desktop.interface]\ncursor-theme='PiXtrix'\nfont-name='Nunito Sans Light 12'\ngtk-theme='TidyOS'\nicon-theme='TidyOS'\n" > /usr/share/glib-2.0/schemas/90_tidyos.gschema.override
glib-compile-schemas /usr/share/glib-2.0/schemas
sed -i '0,/<name>PiXtrix<\/name>/s//<name>TidyOS<\/name>/' /etc/xdg/labwc/rc.xml; grep -q '<name>TidyOS' /etc/xdg/labwc/rc.xml
sed -i 's/^XKB_DEFAULT_LAYOUT=.*/XKB_DEFAULT_LAYOUT=us/' /etc/xdg/labwc/environment
[ -f /etc/xdg/labwc-greeter/rc.xml ] && sed -i 's/<name>PiXtrix</<name>TidyOS</' /etc/xdg/labwc-greeter/rc.xml
[ -f /etc/xdg/lxsession/rpd-x/desktop.conf ] && sed -i -E 's#^(sNet/(ThemeName|IconThemeName)=).*#\1TidyOS#' /etc/xdg/lxsession/rpd-x/desktop.conf
for f in /etc/xdg/pcmanfm/default/{desktop,wizard}-items-*.conf; do
  sed -i -e 's#^wallpaper=.*#wallpaper=/usr/share/tidyos/wallpaper.jpg#; s/^wallpaper_mode=.*/wallpaper_mode=crop/; s/^desktop_bg=.*/desktop_bg=#0055aa/; s/^desktop_fg=.*/desktop_fg=#ffffff/; s/^desktop_shadow=.*/desktop_shadow=#002a5c/' $f; done
sed -i -e 's#^wallpaper=.*#wallpaper=/usr/share/tidyos/wallpaper.jpg#; s#^default-user-image=.*#default-user-image=/usr/share/tidyos/logo.png#; s/^gtk-theme-name=.*/gtk-theme-name=TidyOS/; s/^gtk-icon-theme-name=.*/gtk-icon-theme-name=TidyOS/; s/^desktop_bg=.*/desktop_bg=#00550055aaaa/' /etc/lightdm/pi-greeter.conf
mkdir -p /etc/xdg/libfm; [ -f /etc/xdg/libfm/libfm.conf ] && { grep -q quick_exec /etc/xdg/libfm/libfm.conf || sed -i 's/^\[config\]/[config]\nquick_exec=1/' /etc/xdg/libfm/libfm.conf; }

grep -rIl renderer-accessibility /etc/chromium* /usr/bin/chromium* /usr/lib/chromium*/*.sh 2>/dev/null || true
step "Ctrl+Alt+B for Bluetooth"
bash /tmp/build/bluetooth.sh

step "Tidy Finder"
systemctl enable tidy-finder.service

step "Menu"
M=/etc/xdg/menus/rpd-applications.menu
python3 - "$M" <<'P'
import sys
p = sys.argv[1]; s = open(p).read(); a = "\t<Menu>\n\t\t<Name>AudioVideo</Name>"
assert s.count(a) == 1
open(p, "w").write(s.replace(a, "\t<Menu>\n\t\t<Name>Tidy</Name>\n\t\t<Directory>tidyos.directory</Directory>\n\t\t<Include>\n\t\t\t<Category>X-Tidy</Category>\n\t\t</Include>\n\t</Menu>\n\n" + a))
P
printf '[Desktop Entry]\nType=Directory\nName=Tidy\nComment=Your apps, updates and the Task Manager\nIcon=tidyos\n' > /usr/share/desktop-directories/tidyos.directory

step "Start-up and shutdown"
plymouth-set-default-theme tidyos
B=/boot/firmware
sed -i -E 's/ quiet\b//; s/$/ loglevel=5 logo.nologo/' $B/cmdline.txt; grep -q splash $B/cmdline.txt
sed -i '0,/^dtparam=audio=on/s//# Tidy OS draws its own start-up screen\ndisable_splash=1\n\n&/' $B/config.txt; grep -q disable_splash $B/config.txt
update-initramfs -u -k all 2>&1 | tail -3
cat $B/cmdline.txt; ls -la $B/initramfs*; lsinitramfs $B/initramfs_2712 | grep -c tidyos

step "First start"
dpkg-divert --local --rename --divert /usr/share/tidyos/piwiz.desktop --add /etc/xdg/autostart/piwiz.desktop >/dev/null
printf '[Desktop Entry]\nType=Application\nName=Tidy Setup\nExec=/usr/lib/tidyos/setup.sh\n' > /etc/xdg/autostart/piwiz.desktop
echo "America/New_York" > /etc/timezone; ln -sf /usr/share/zoneinfo/America/New_York /etc/localtime
sed -i 's/^# *en_US.UTF-8 UTF-8/en_US.UTF-8 UTF-8/' /etc/locale.gen; locale-gen >/dev/null; update-locale LANG=en_US.UTF-8
sed -i 's/^XKBLAYOUT=.*/XKBLAYOUT="us"/' /etc/default/keyboard
echo tidy-pi > /etc/hostname; sed -i 's/\braspberrypi\b/tidy-pi/' /etc/hosts
python3 -m py_compile /usr/lib/tidyos/setupd.py /usr/lib/tidyos/finder/tidy_finder.py /usr/lib/tidyos/dashboard/tidy_dashboard.py $S/portal/portal.py

step "Tidy up"
rm -f /usr/sbin/policy-rc.d /etc/machine-id /var/lib/dbus/machine-id; : > /etc/machine-id
apt-get clean; rm -rf /var/lib/apt/lists/* /tmp/build /root/.cache /root/.npm /var/log/*.log /var/log/apt/*
du -xsh / 2>/dev/null; du -sh $S/* | sort -h | tail -5
