#!/bin/bash
# Starts the finished image in a container with NO network, goes through Tidy Setup like a person would, and checks the result.
set -uo pipefail
cd "$(dirname "$0")/.."; W="$PWD/work"; mkdir -p shots; T=$W/t; sudo mkdir -p "$T"
cp --sparse=always "$W/tidy.img" "$W/test.img"; truncate -s +4G "$W/test.img"; printf ', +\n' | sfdisk -q -N 2 "$W/test.img"
L="$(sudo losetup -Pf --show "$W/test.img")"; sudo e2fsck -fp "${L}p2"; sudo resize2fs "${L}p2" 2>&1 | tail -1
sudo mount "${L}p2" "$T"; sudo mount "${L}p1" "$T/boot/firmware"
echo "---- copy to another drive"
truncate -s 24G "$W/clone.img"; C="$(sudo losetup -Pf --show "$W/clone.img")"
sudo TIDY_CLONE_TEST=1 TIDY_CLONE_SRC="$T" overlay/usr/lib/tidyos/tidy-clone "$C" 2>&1 | tr '\r' '\n' | grep -v '%' ; [ "${PIPESTATUS[0]}" = 0 ] && echo "CLONE ok" || echo "CLONE FAILED"
sudo mkdir -p $W/c; sudo mount "${C}p2" $W/c; sudo mount "${C}p1" $W/c/boot/firmware; cat $W/c/etc/fstab $W/c/boot/firmware/cmdline.txt; sudo blkid ${C}p1 ${C}p2
echo "differences after copying:"; sudo diff -rq --no-dereference "$T/usr" "$W/c/usr" 2>&1 | head -5
sudo umount -R $W/c; sudo losetup -d "$C"; rm "$W/clone.img"
echo "---- first start, offline"
sudo rm -f "$T/etc/systemd/system/display-manager.service"                         # no graphics in the container
sudo mkdir -p "$T/opt/test"; sudo cp tests/in_image.sh tests/drive_setup.py "$T/opt/test/"
sudo systemd-nspawn -q -D "$T" --machine=tidy --private-network --boot >nspawn.log 2>&1 &
for _ in $(seq 90); do sudo machinectl show tidy >/dev/null 2>&1 && sudo systemd-run -q -M tidy --wait --pipe /bin/true 2>/dev/null && break; sleep 2; done
sudo systemd-run -q -M tidy --wait --pipe /bin/bash /opt/test/in_image.sh; echo "in_image: $?"
sudo cp "$T"/opt/test/*.png shots/ 2>/dev/null; sudo chown -R "$USER" shots
sudo machinectl poweroff tidy; sleep 15; sudo machinectl terminate tidy 2>/dev/null; tail -5 nspawn.log
sudo umount -R "$T"; sudo losetup -d "$L"; rm -f "$W/test.img"
