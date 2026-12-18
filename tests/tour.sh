#!/bin/bash
# Photographs the desktop, apps and games of a finished image (see tests/in_image.sh for how the screen works).
set -uo pipefail
cd "$(dirname "$0")/.."; W="$PWD/work"; mkdir -p shots; T=$W/t; sudo mkdir -p "$T"
truncate -s +4G "$W/tidy.img"; printf ', +\n' | sfdisk -q -N 2 "$W/tidy.img"
L="$(sudo losetup -Pf --show "$W/tidy.img")"; sudo e2fsck -fp "${L}p2"; sudo resize2fs "${L}p2" 2>&1 | tail -1
sudo mount "${L}p2" "$T"; sudo mount "${L}p1" "$T/boot/firmware"; sudo rm -f "$T/etc/systemd/system/display-manager.service"
sudo mkdir -p "$T/opt/test"; sudo cp tests/drive_setup.py "$T/opt/test/"
{ sed -n '/^mkdir -p \/opt\/dt/p;/^shot() {/,/^}/p' tests/in_image.sh; cat <<'X'
mkdir -p /etc/chromium.d; echo 'export CHROMIUM_FLAGS="$CHROMIUM_FLAGS --no-sandbox --use-angle=swiftshader --enable-unsafe-swiftshader --ignore-gpu-blocklist"' > /etc/chromium.d/zz-test
RPI_PORTAL_DT=/opt/dt python3 /usr/lib/tidyos/setupd.py >/opt/test/setupd.log 2>&1 &
for _ in $(seq 40); do [ -s /run/tidy-setup/url ] && break; sleep .5; done
python3 /opt/test/drive_setup.py | tail -1; pkill -f setupd.py; /usr/lib/tidyos/cleanup.sh
ls /home/charles/Desktop/*/ | head -150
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
for g in "Sammy the Snake 3D" "Dusk Glider" "Dead Mall Arena LAN" "Sim Fish" "Fernlight Hollow" "Checkers 3D" "Deep Drill"; do shot charles "g-$(echo "${g// /-}" | tr A-Z a-z)" 80 "$(go "$g")"; done
X
} | sudo tee "$T/opt/test/tour.sh" >/dev/null
sudo systemd-nspawn -q -D "$T" --machine=tidy --private-network --boot >nspawn.log 2>&1 &
for _ in $(seq 90); do sudo systemd-run -q -M tidy --wait --pipe /bin/true 2>/dev/null && break; sleep 2; done
sudo systemd-run -q -M tidy --wait --pipe /bin/bash /opt/test/tour.sh
sudo cp "$T"/opt/test/*.png shots/; sudo chown -R "$USER" shots; sudo machinectl terminate tidy; true
