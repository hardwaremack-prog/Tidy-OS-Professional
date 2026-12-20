export DEBIAN_FRONTEND=noninteractive; O=/w/out
sed -i 's/^Components:.*/Components: main contrib non-free non-free-firmware/' /etc/apt/sources.list.d/debian.sources
apt-get update -qq
apt-get install -y -qq ca-certificates curl jq labwc grim wtype wlrctl dbus-x11 xwayland zenity procps file xterm openarena ioquake3 assaultcube build-essential cmake git python3 libfontconfig-dev libgl1-mesa-dri libsdl2-2.0-0 time >/dev/null 2>/tmp/e || tail -5 /tmp/e
useradd -m pi; mkdir -p /run/user/1000; chown 1000 /run/user/1000; cp -r /w/apps /home/pi/; chown -R 1000:1000 /home/pi; chmod 777 $O
cat > /tmp/live.sh <<'L'
export XDG_RUNTIME_DIR=/run/user/1000 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 HOME=/home/pi USER=pi XDG_CURRENT_DESKTOP=labwc:wlroots SDL_AUDIODRIVER=dummy
n=0; shot(){ n=$((n+1)); grim /w/out/$(printf %02d $n)-$1.png; }
cd; labwc >/tmp/labwc.log 2>&1 & sleep 4; export WAYLAND_DISPLAY=wayland-0 DISPLAY=:0
stop(){ pkill -x "$1"; sleep 2; pkill -9 -x "$1"; sleep 1; }
echo "== minecraft"; script -qec "bash ~/apps/minecraft/play.sh" /tmp/mc.log </dev/null >/dev/null 2>&1 & sleep 60; shot minecraft; tail -c 900 /tmp/mc.log; ls ~/.local/share/rpi-installer/minecraft; pkill -f rpi-installer/minecraft; sleep 2
echo "== quake, nothing there"; bash ~/apps/quake3/play.sh >/tmp/q.log 2>&1 & sleep 5; shot quake-ask; stop zenity
echo "== quake, files on a stick"; mkdir -p "/home/pi/stick/Quake 3 Arena/baseq3"; truncate -s 479493658 "/home/pi/stick/Quake 3 Arena/baseq3/pak0.pk3"; for i in 1 2 3 4 5 6 7 8; do echo x > "/home/pi/stick/Quake 3 Arena/baseq3/PAK$i.PK3"; done
timeout 20 bash ~/apps/quake3/play.sh +set r_fullscreen 0 2>&1 | grep -i "q3a\|pak0\|error\|ioq3 " | head; ls -s ~/.q3a/baseq3
echo "== openarena"; timeout 60 /usr/games/openarena +set r_fullscreen 0 +set r_mode 6 +set com_introplayed 1 +devmap oa_dm1 >/tmp/oa.log 2>&1 & sleep 45; shot openarena; tail -3 /tmp/oa.log; sleep 17
echo "== assaultcube"; timeout 35 bash ~/apps/assaultcube/play.sh -t0 -w1024 -h600 >/tmp/ac.log 2>&1 & sleep 25; shot assaultcube; tail -3 /tmp/ac.log; sleep 11
echo "== cs, nothing there"; bash ~/apps/counter-strike/play.sh >/tmp/c.log 2>&1 & sleep 5; shot cs-ask; stop zenity
if [ -d /w/hlds/cstrike ]; then mkdir -p "/home/pi/stick/Half-Life"; cp -r /w/hlds/cstrike /w/hlds/valve "/home/pi/stick/Half-Life/"; else echo NO SERVER FILES; mkdir -p /home/pi/stick/Half-Life/{valve,cstrike}; echo 'game "Counter-Strike"' > /home/pi/stick/Half-Life/cstrike/liblist.gam; fi
S=$(date +%s); (script -qec "timeout 1200 bash ~/apps/counter-strike/play.sh -windowed -width 1024 -height 600 -log +map de_dust2" /tmp/cs.log </dev/null >/dev/null 2>&1 &)
for i in $(seq 110); do sleep 10; pgrep -x xash3d >/dev/null && break; grep -q "didn't finish" /tmp/cs.log && break; done; echo "built in $(( $(date +%s)-S )) s"; sleep 40; shot counter-strike; tail -c 2500 /tmp/cs.log
B=~/.local/share/rpi-installer/counter-strike; find $B/game -newer /tmp/live.sh \( -name '*.so' -o -name 'xash3d' -o -name extras.pk3 \) | xargs ls -s; tail -15 $B/build.log; tail -60 $B/game/engine.log
L
chown 1000 /tmp/live.sh; su pi -s /bin/bash -c "timeout 2000 dbus-run-session bash /tmp/live.sh" 2>&1 | grep -v "^$"
