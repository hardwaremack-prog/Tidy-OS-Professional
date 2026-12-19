export DEBIAN_FRONTEND=noninteractive; O=/w/out
apt-get update -qq; apt-get install -y -qq ca-certificates curl >/dev/null
echo 'deb [trusted=yes] http://archive.raspberrypi.com/debian/ trixie main' > /etc/apt/sources.list.d/raspi.list
apt-get update -qq
apt-get install -y -qq wf-panel-pi wfplug-clock pcmanfm labwc grim wtype wlrctl dbus-x11 python3-tk xwayland fonts-dejavu-core gcc pkg-config libgtk-3-dev gvfs procps >/dev/null 2>/tmp/e || tail -5 /tmp/e
gcc -shared -fPIC -O2 -s -Wall -o /w/apps/tidy-files/libtidy-checks.so /w/apps/tidy-files/tidy-checks.c $(pkg-config --cflags --libs gtk+-3.0) && cp /w/apps/tidy-files/libtidy-checks.so $O/
objdump -T /w/apps/tidy-files/libtidy-checks.so | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
useradd -m pi; mkdir -p /run/user/1000 /home/pi/Documents /home/pi/Desktop; chown 1000 /run/user/1000; touch /home/pi/Documents/{a,b,c,d,e}.txt; cp -r /w/apps /home/pi/; chown -R 1000:1000 /home/pi; chmod 777 $O
cd /tmp; for p in rpd-wayland-core raspberrypi-ui-mods rpd-common pi-greeter labwc-pi; do apt-get download -qq $p 2>/dev/null; done; for d in *.deb; do mkdir -p x/$d; dpkg -x $d x/$d; done
echo "== how the Pi starts it"; grep -rlI "labwc" x | head -20; for f in $(find x -name 'labwc-pi' -o -path '*labwc/environment' -o -path '*labwc/autostart' -o -name pcmanfm-pi); do echo "-- $f"; head -40 $f; done
cat > /tmp/live.sh <<'L'
export XDG_RUNTIME_DIR=/run/user/1000 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 HOME=/home/pi USER=pi XDG_CURRENT_DESKTOP=labwc:wlroots
n=0; shot(){ n=$((n+1)); grim /w/out/$(printf %02d $n)-$1.png; }
at(){ wlrctl pointer move -5000 -5000; sleep .2; wlrctl pointer move $1 $2; sleep .3; wlrctl pointer click ${3:-left}; sleep 1; }
cd; labwc >/tmp/labwc.log 2>&1 & sleep 4; export WAYLAND_DISPLAY=wayland-0
# as it is on his Pi now: the choice saved under the names that nothing reads
mkdir -p ~/.config/wf-panel-pi; printf '[clock]\nformat=%%a %%b %%-d  %%-I:%%M %%p\n\n[panel]\nclock_format=%%a %%b %%-d  %%-I:%%M %%p\n' > ~/.config/wf-panel-pi/wf-panel-pi.ini
wf-panel-pi >/tmp/panel.log 2>&1 & sleep 6; shot bar-like-his
bash ~/apps/clock-settings/install.sh; sleep 2; shot bar-after-update; cat ~/.config/wf-panel-pi/*.ini
python3 ~/.local/bin/clock-settings.py --set '%H:%M:%S'; sleep 2; shot bar-24h-seconds
python3 ~/.local/bin/clock-settings.py --set '%-I:%M %p'; sleep 2; shot bar-12h
at 1225 20 right; shot clock-rightclick; at 1150 59; sleep 2; shot clock-prefs
bash ~/apps/tidy-files/install.sh; cat ~/.config/labwc/environment
pkill -x wf-panel-pi; sleep 1; pkill -x labwc; sleep 3; pgrep -a labwc; rm -f $XDG_RUNTIME_DIR/wayland-0*; ls $XDG_RUNTIME_DIR
echo 'pcmanfm ~/Documents >/tmp/pc.log 2>&1 &' > ~/.config/labwc/autostart
env -u WAYLAND_DISPLAY labwc -m >/tmp/labwc2.log 2>&1 & sleep 13; export WAYLAND_DISPLAY=$(ls $XDG_RUNTIME_DIR | grep -m1 '^wayland-[0-9]$'); P=$(pgrep -x pcmanfm)
shot files; at 481 180; sleep 1; shot list
echo "maps: $(grep -c tidy-checks /proc/$P/maps)"
for y in 241 269 325 353; do at 487 $y; done; shot ticks
at 487 269; shot untick
at 560 325 right; shot rightclick; wtype -k Escape; sleep 1
wtype -k Delete; sleep 2; shot trash; wtype -k Return; sleep 3; ls ~/Documents; shot after
at 560 241; shot plain-click
kill -0 $P && echo "file manager still running"
for f in labwc2 pc; do echo "-- $f"; tail -n 12 /tmp/$f.log; done
L
chown 1000 /tmp/live.sh; su pi -s /bin/bash -c "timeout 200 dbus-run-session bash /tmp/live.sh" 2>&1 | grep -v "dbus-daemon\|GVFS\|^$"
