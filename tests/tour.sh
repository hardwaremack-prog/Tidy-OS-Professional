#!/bin/bash
# Photographs the desktop, apps and games of a finished image (see tests/in_image.sh for how the screen works).
set -uo pipefail
cd "$(dirname "$0")/.."; W="$PWD/work"; mkdir -p shots; T=$W/t; sudo mkdir -p "$T"
truncate -s +4G "$W/tidy.img"; printf ', +\n' | sfdisk -q -N 2 "$W/tidy.img"
L="$(sudo losetup -Pf --show "$W/tidy.img")"; sudo e2fsck -fp "${L}p2"; sudo resize2fs "${L}p2" 2>&1 | tail -1
sudo mount "${L}p2" "$T"; sudo mount "${L}p1" "$T/boot/firmware"; sudo rm -f "$T/etc/systemd/system/display-manager.service"
sudo mkdir -p "$T/opt/test"; sudo cp tests/drive_setup.py "$T/opt/test/"
( cd /tmp && apt-get download wtype >/dev/null && dpkg-deb -x wtype_*.deb wt ) && sudo cp /tmp/wt/usr/bin/wtype "$T/opt/test/"      # presses keys
( cd /tmp && apt-get download xdotool libxdo3 >/dev/null && for d in xdotool_*.deb libxdo3_*.deb; do dpkg-deb -x $d xt; done ) && sudo cp /tmp/xt/usr/bin/xdotool /tmp/xt/usr/lib/*/libxdo.so.3 "$T/opt/test/"
if [ "${PATCH:-}" = 1 ]; then sudo cp -r overlay/. "$T/"; ls "$T/usr/sbin/dnsmasq" "$T/usr/lib/python3/dist-packages/qrcode/__init__.py"; sudo cp build/bluetooth.sh "$T/opt/test/"; fi                      # try changes without building a whole image
{ sed -n '/^mkdir -p \/opt\/dt/p;/^shot() {/,/^}/p' tests/in_image.sh; cat <<'X'
KB='N: Name="Keyboard"\nB: KEY=1000000000007 ff9f207ac14057ff febeffdfffefffff fffffffffffffffe\n\n'; mkdir -p /etc/tidyos; printf "$KB" > /etc/tidyos/test-inputs
W=rpi-first-boot-wizard; chmod 755 /opt/test; [ -f /opt/test/bluetooth.sh ] && bash /opt/test/bluetooth.sh
mkdir -p /etc/chromium.d; echo 'export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox --test-type --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist"' > /etc/chromium.d/zz-test
cat > /usr/local/bin/bluetoothctl <<'B'
#!/bin/bash
# a pretend Bluetooth radio with a mouse nearby
L=/tmp/fake-bt; echo "$(id -un) $*" >> $L; chmod 666 $L 2>/dev/null
case "$*" in show) echo "Controller AA:BB:CC:00:11:22 (public)"; echo "	Powered: yes";; "devices Paired") [ -e /tmp/fake-paired ] && echo "Device D4:5E:EC:10:20:30 Bluetooth Mouse";;
 devices) echo "Device D4:5E:EC:10:20:30 Bluetooth Mouse"; echo "Device 7C:1E:52:44:55:66 Bluetooth Keyboard";; *scan*) sleep 3;; info*) echo "	Paired: yes"; echo "	Connected: yes";;
 "") while read -r l; do echo "stdin: $l" >> $L; case "$l" in pair*) touch /tmp/fake-paired; echo "Pairing successful";; trust*) echo "trust succeeded";; connect*) echo "Connection successful";; quit|exit) exit;; esac; done;; *) echo "Changing power on succeeded";; esac
B
chmod 755 /usr/local/bin/bluetoothctl; K='/opt/test/wtype -M ctrl -M alt -k b -m alt -m ctrl'
fresh() { pkill -f tidyos/setup; pkill -u $W; sleep 2; rm -rf /run/tidy-setup /tmp/tidy-setup-browser; }
fresh; shot $W setup-welcome 95 true; tail -5 /tmp/tidy-setup-browser.log /tmp/tidy-setup.log
fresh; shot $W setup-bluetooth 75 "sleep 45; $K"; cat /tmp/fake-bt
fresh; shot $W setup-bluetooth-paired 85 "sleep 45; $K; sleep 14; LD_LIBRARY_PATH=/opt/test /opt/test/xdotool key Down; sleep 1; LD_LIBRARY_PATH=/opt/test /opt/test/xdotool key Return"; tail -8 /tmp/fake-bt
fresh; : > /etc/tidyos/test-inputs; shot $W setup-phone 80 true; cat /tmp/tidy-setup.log; fresh; printf "$KB" > /etc/tidyos/test-inputs
[ -e /opt/test/quick ] && exit 0
RPI_PORTAL_DT=/opt/dt python3 /usr/lib/tidyos/setupd.py >/opt/test/setupd.log 2>&1 &
for _ in $(seq 40); do [ -s /run/tidy-setup/url ] && break; sleep .5; done
python3 /opt/test/drive_setup.py | tail -1; pkill -f setupd.py; /usr/lib/tidyos/cleanup.sh
rm -f /home/charles/.config/autostart/*taskmgr*; grep -n "C-A-b" /etc/xdg/labwc/rc.xml /home/charles/.config/labwc/rc.xml
shot charles t-bluetooth 45 "sleep 18; $K"
go() { echo "sleep 12; f=\"\$(ls ~/Desktop/*/\"$1.desktop\" ~/Desktop/\"$1.desktop\" 2>/dev/null | head -1)\"; echo \"opening \$f\"; gio launch \"\$f\""; }
shot charles t-desktop 30
shot charles t-menu 34 'sleep 22; wfpanelctl smenu menu'
shot charles t-games-folder 35 'sleep 12; pcmanfm ~/Desktop/Games'
shot charles t-taskmgr 45 "$(go 'Task Manager')"
shot charles t-shelf 60 "$(go 'The Shelf')"
shot charles t-portal 45 "$(go 'Pi Installer Portal')"
shot charles t-tidyos-pro 70 'sleep 12; /usr/lib/tidyos/tidyos-pro-open.sh'
shot charles t-office 60 'sleep 12; libreoffice --writer --norestore'
shot charles t-tidy 50 "$(go 'Tidy')"
shot charles t-overdrive 60 "$(go 'Overdrive')"
for g in "Dusk Glider" "Dead Mall Arena LAN" "Sim Fish" "Fernlight Hollow" "Deep Drill" "Blockscape" "Fernlight Frostfall" "Blueprint City"; do shot charles "g-$(echo "${g// /-}" | tr A-Z a-z)" 80 "$(go "$g")"; done
X
} | sudo tee "$T/opt/test/tour.sh" >/dev/null
sudo systemd-nspawn -q -D "$T" --machine=tidy --private-network --boot >nspawn.log 2>&1 &
for _ in $(seq 90); do sudo systemd-run -q -M tidy --wait --pipe /bin/true 2>/dev/null && break; sleep 2; done
[ "${QUICK:-}" = 1 ] && sudo touch "$T/opt/test/quick"
bash tests/phone_test.sh tidy
sudo systemd-run -q -M tidy --wait --pipe /bin/bash /opt/test/tour.sh
sudo cp "$T"/opt/test/*.png shots/; sudo chown -R "$USER" shots; sudo machinectl terminate tidy; true
