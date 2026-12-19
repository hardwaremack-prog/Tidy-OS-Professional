#!/bin/bash
# Makes the Tidy OS image from the newest Raspberry Pi OS. Needs an arm64 Linux machine (GitHub's are free for this):
#   VERSION=1.0 build/build.sh
set -euo pipefail
cd "$(dirname "$0")/.."; HERE=$PWD; W="${WORK:-$HERE/work}"; VER="${VERSION:-1.0}"; mkdir -p "$W" out; R="$W/root"
step() { echo; echo "##### $*"; }
step "Raspberry Pi OS"
url="$(curl -fsSLI -o /dev/null -w '%{url_effective}' https://downloads.raspberrypi.com/raspios_arm64_latest)"; base="$(basename "$url" .img.xz)"
curl -fsSL --retry 3 -o "$W/base.img.xz" "$url"; sum="$(curl -fsSL "$url.sha256" | cut -d' ' -f1)"
echo "$sum  $W/base.img.xz" | sha256sum -c
xz -dT0 "$W/base.img.xz"; IMG="$W/tidy.img"; mv "$W/base.img" "$IMG"
step "Room to work"
truncate -s +5G "$IMG"; printf ', +\n' | sfdisk -q -N 2 "$IMG"
L="$(sudo losetup -Pf --show "$IMG")"; sudo e2fsck -fp "${L}p2" || [ $? -le 1 ]; sudo resize2fs "${L}p2"
done_() { sudo umount -R "$R" 2>/dev/null || true; sudo losetup -d "$L" 2>/dev/null || true; }; trap done_ EXIT
sudo mkdir -p "$R"; sudo mount "${L}p2" "$R"; sudo mount "${L}p1" "$R/boot/firmware"
for m in dev dev/pts proc sys; do sudo mount --bind /$m "$R/$m"; done
step "Apps"
git clone -q --depth 1 https://github.com/hardwaremack-prog/RPi-Installer-Portal "$W/portal"; psha="$(git -C "$W/portal" rev-parse HEAD)"
sudo python3 build/bundle.py "$W/portal" "$R/usr/share/tidyos/bundle"
BASE="$base" python3 tools/changes.py stamp "$W/portal" "$R/usr/share/tidyos/bundle/shas.json" "$W/apps.json"
sudo mkdir -p "$R/usr/share/tidyos/portal"; (cd "$W/portal"; tar c --exclude=.git --exclude=screenshots --exclude=tests .) | sudo tar x --no-same-owner -C "$R/usr/share/tidyos/portal"
printf '{"sha": "%s", "files": []}' "$psha" | sudo tee "$R/usr/share/tidyos/portal/.installed" >/dev/null
sudo cp -r --no-preserve=ownership overlay/. "$R/"; [ -d "$W/extra" ] && sudo cp -r --no-preserve=ownership "$W/extra/." "$R/"
sudo chown -R root:root "$R/usr/lib/tidyos" "$R/usr/share/tidyos"; sudo chmod 755 "$R" "$R/usr" "$R/usr/lib" "$R/usr/share"
step "Tidy OS"
PRO=f3335c1ffbfdcb11c5c8b9bdb5affcc79a44c884      # the TidyOS Pro (3.6.25) these Pi changes were made for
git init -q "$W/pro"; git -C "$W/pro" fetch -q --depth 1 https://github.com/hardwaremack-prog/Tidy-Pro-Plus "$PRO"; git -C "$W/pro" checkout -q FETCH_HEAD
sudo mkdir -p "$R/tmp/build/Tidy-Pro-Plus"; sudo cp -r build/packages.txt build/bluetooth.sh tidyos-pro "$R/tmp/build/"; python3 tools/changes.py packages "$W/portal" | sudo tee -a "$R/tmp/build/packages.txt" >/dev/null; sudo cp -r "$W/pro/source" "$W/pro/libraries" "$R/tmp/build/Tidy-Pro-Plus/"
 sudo cp build/chroot.sh "$R/tmp/chroot.sh"
sudo mv "$R/etc/resolv.conf" "$R/etc/resolv.conf.keep" 2>/dev/null || true; sudo cp -L /etc/resolv.conf "$R/etc/resolv.conf"
sudo chroot "$R" /bin/bash /tmp/chroot.sh "$VER" "$base"
sudo rm -f "$R/etc/resolv.conf" "$R/tmp/chroot.sh"; sudo mv "$R/etc/resolv.conf.keep" "$R/etc/resolv.conf" 2>/dev/null || true
sudo fuser -k "$R" 2>/dev/null || true; sudo sync
for m in sys proc dev/pts dev; do sudo umount -l "$R/$m"; done; sudo fstrim "$R" || true; sudo umount -R "$R"
step "Shrink"
sudo e2fsck -fp "${L}p2" || [ $? -le 1 ]; sudo resize2fs -M "${L}p2"
read -r bc bs < <(sudo dumpe2fs -h "${L}p2" 2>/dev/null | awk -F: '/^Block count/{c=$2}/^Block size/{s=$2}END{print c+0,s+0}')
sudo resize2fs "${L}p2" $(( bc + 400*1024*1024/bs )); bc=$(( bc + 400*1024*1024/bs ))
start="$(sfdisk -d "$IMG" | awk -F'[=,]' '/img2/{print $2+0}')"; sudo losetup -d "$L"; trap - EXIT
printf ', %s\n' $(( bc*bs/512 )) | sfdisk -q -N 2 "$IMG"; truncate -s $(( (start*512) + bc*bs )) "$IMG"
sfdisk -l "$IMG"; ls -l "$IMG"
