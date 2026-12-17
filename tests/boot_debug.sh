#!/bin/bash
# four emulated Pis side by side
W=$PWD/work; mkdir -p shots
curl -fsSL -o $W/stock.img.xz https://downloads.raspberrypi.com/raspios_arm64_latest; xz -dT0 $W/stock.img.xz
run() { # run NAME IMAGE SED EXTRA
  local D=$W/$1 L; mkdir -p $D/m; L="$(sudo losetup -Prf --show $2)"; sudo mount -o ro ${L}p1 $D/m; cp $D/m/{kernel8.img,initramfs8,bcm2710-rpi-3-b.dtb,cmdline.txt} $D/; sudo umount $D/m; sudo losetup -d $L; sudo chown -R $USER $D
  qemu-img create -q -f qcow2 -b $2 -F raw $D/sd.qcow2 16G
  local c="earlycon=pl011,mmio32,0x3f201000 keep_bootcon ignore_loglevel $(sed "$3" $D/cmdline.txt) dwc_otg.lpm_enable=0 dwc_otg.fiq_enable=0 dwc_otg.fiq_fsm_enable=0 panic=0 $4"
  timeout 560 qemu-system-aarch64 -M raspi3b -m 1G -smp 4 -kernel $D/kernel8.img -initrd $D/initramfs8 -dtb $D/bcm2710-rpi-3-b.dtb -append "$c" -drive file=$D/sd.qcow2,if=sd,format=qcow2 -display none -serial file:$D/s.txt -monitor unix:$D/mon,server,nowait 2>$D/e.txt &
}
run stock $W/stock.img 's/^/ /' ""
run asis $W/tidy.img 's/^/ /' ""
run nowdt $W/tidy.img 's/ resize\b//' "modprobe.blacklist=bcm2835_wdt,vc4,v3d initcall_blacklist=bcm2835_wdt_driver_init"
run plain $W/tidy.img 's/ splash\b//' "debug"
for t in $(seq 18); do sleep 30; for n in stock asis nowdt plain; do echo "screendump $W/$n/s.ppm" | socat - unix-connect:$W/$n/mon >/dev/null 2>&1; convert $W/$n/s.ppm shots/$n-$(printf %03d $((t*30))).png; done; done
wait
for n in stock asis nowdt plain; do echo "######## $n"; cat $W/$n/e.txt; cp $W/$n/s.txt shots/$n.txt; grep -c "Booting Linux" $W/$n/s.txt; tr -d '\r' < $W/$n/s.txt | cut -c1-170 | tail -60; done
