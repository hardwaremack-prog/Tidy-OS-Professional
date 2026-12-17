#!/bin/bash
# Boots the finished image in an emulated Raspberry Pi (QEMU has a Pi 3, not a 4 or 5): kernel, start-up screen, services.
# There's no 3D graphics or NVMe in there, so it can't show the desktop.
set -uo pipefail
cd "$(dirname "$0")/.."; W="$PWD/work"; mkdir -p shots $W/b
L="$(sudo losetup -Prf --show "$W/tidy.img")"; sudo mkdir -p $W/bm; sudo mount -o ro "${L}p1" $W/bm
cp $W/bm/kernel8.img $W/bm/initramfs8 $W/bm/bcm2710-rpi-3-b.dtb $W/bm/cmdline.txt $W/b/; sudo umount $W/bm; sudo losetup -d "$L"; sudo chown -R "$USER" $W/b
qemu-img create -q -f qcow2 -b "$W/tidy.img" -F raw $W/b/sd.qcow2 16G
# Left out because the emulator can't do them (plain Raspberry Pi OS restarts forever in it too): the watchdog, the graphics driver, the first-boot resize.
cmd="earlycon=pl011,mmio32,0x3f201000 keep_bootcon ignore_loglevel $(sed 's/ resize\b//' $W/b/cmdline.txt) dwc_otg.lpm_enable=0 dwc_otg.fiq_enable=0 dwc_otg.fiq_fsm_enable=0 panic=0 modprobe.blacklist=bcm2835_wdt,vc4,v3d initcall_blacklist=bcm2835_wdt_driver_init"
timeout 1500 qemu-system-aarch64 -M raspi3b -m 1G -smp 4 -kernel $W/b/kernel8.img -initrd $W/b/initramfs8 -dtb $W/b/bcm2710-rpi-3-b.dtb -append "$cmd" \
  -drive file=$W/b/sd.qcow2,if=sd,format=qcow2 -display none -serial file:$W/b/s0.txt -serial file:$W/b/s1.txt -monitor unix:$W/b/mon,server,nowait -d guest_errors -D $W/b/q.txt 2>$W/b/qe.txt &
Q=$!; sleep 5; mon() { echo "$1" | socat - unix-connect:$W/b/mon >/dev/null 2>&1; }
n=0; for t in $(seq 1 60); do
  sleep 15; kill -0 $Q 2>/dev/null || { echo "qemu stopped after $((t*16)) s"; break; }
  mon "screendump $W/b/s.ppm"; sleep 1; h=$(md5sum < $W/b/s.ppm 2>/dev/null)
  [ "$h" != "${last:-}" ] && [ $n -lt 40 ] && { last="$h"; n=$((n+1)); convert $W/b/s.ppm "shots/boot-$(printf %02d $n)-$((t*16))s.png"; }
  if [ -z "${off:-}" ] && grep -aqE "boot stage final|Graphical Interface|login:" $W/b/s0.txt $W/b/s1.txt; then off=$t; fi
  [ -n "${off:-}" ] && [ $t = $((off+3)) ] && mon system_powerdown
done
kill $Q 2>/dev/null; echo "#### qemu"; cat $W/b/qe.txt; cat $W/b/q.txt | sort | uniq -c | sort -rn | head; ls -l $W/b; for s in 0 1; do echo "#### serial $s"; sed 's/\x1b\[[0-9;?]*[a-zA-Z]//g' $W/b/s$s.txt | tr -d '\r' | grep -av "^$" | cut -c1-170 | awk 'NR<=40{print} {a[NR]=$0} END{for(i=(NR>240?NR-200:41);i<=NR;i++)print a[i]}'; done; rm -rf $W/b
