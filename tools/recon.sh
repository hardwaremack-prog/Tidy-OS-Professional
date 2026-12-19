export DEBIAN_FRONTEND=noninteractive; O=/w/out
apt-get update -qq; apt-get install -y -qq ca-certificates curl >/dev/null
echo 'deb [trusted=yes] http://archive.raspberrypi.com/debian/ trixie main' > /etc/apt/sources.list.d/raspi.list
apt-get update -qq
apt-get install -y -qq wf-panel-pi wfplug-clock pcmanfm labwc grim wtype wlrctl dbus-x11 python3-tk xwayland fonts-dejavu-core gcc pkg-config libgtk-3-dev gvfs procps >/dev/null 2>/tmp/e || tail -5 /tmp/e
gcc -shared -fPIC -O2 -s -Wall -o /w/apps/tidy-files/libtidy-checks.so /w/apps/tidy-files/tidy-checks.c $(pkg-config --cflags --libs gtk+-3.0) && cp /w/apps/tidy-files/libtidy-checks.so $O/
objdump -T /w/apps/tidy-files/libtidy-checks.so | grep -o 'GLIBC_[0-9.]*' | sort -uV | tail -1
useradd -m pi; mkdir -p /run/user/1000 /home/pi/Documents /home/pi/Desktop; chown 1000 /run/user/1000; touch /home/pi/Documents/{a,b,c,d,e}.txt; cp -r /w/apps /home/pi/; chown -R 1000:1000 /home/pi; chmod 777 $O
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
at 1225 20 right; shot clock-rightclick; wtype -k Down; wtype -k Return; sleep 3; shot clock-prefs
wtype -k Escape; sleep 1
bash ~/apps/tidy-files/install.sh; cat ~/.config/gtk-3.0/settings.ini
pcmanfm ~/Documents >/tmp/pc.log 2>&1 & P=$!; sleep 6; shot files
at 481 201; sleep 1; shot list
echo "maps: $(grep -c tidy-checks /proc/$P/maps)"
for y in 260 286 338; do at 487 $y; done; shot ticks
at 487 286; shot untick
at 560 312; shot plain-click
at 487 260; wtype -M ctrl -k c -m ctrl; sleep 1; shot copy
wtype -k Delete; sleep 2; shot trash
kill -0 $P && echo "file manager still running"
for f in labwc panel pc; do echo "-- $f"; tail -n 12 /tmp/$f.log; done
L
chown 1000 /tmp/live.sh; su pi -s /bin/bash -c "timeout 200 dbus-run-session bash /tmp/live.sh" 2>&1 | grep -v "dbus-daemon\|GVFS\|^$"
