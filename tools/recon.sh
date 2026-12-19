export DEBIAN_FRONTEND=noninteractive; O=/w/out
apt-get update -qq; apt-get install -y -qq ca-certificates curl git dpkg-dev >/dev/null
echo 'deb [trusted=yes] http://archive.raspberrypi.com/debian/ trixie main
deb-src [trusted=yes] http://archive.raspberrypi.com/debian/ trixie main' > /etc/apt/sources.list.d/raspi.list
apt-get update -qq
apt-get install -y -qq wf-panel-pi wfplug-clock pcmanfm labwc grim wtype wlrctl dbus-x11 python3-tk xwayland fonts-dejavu-core file binutils gvfs >/dev/null 2>/tmp/e || tail -5 /tmp/e
dpkg -l | grep -E "wf-panel|wfplug|pcmanfm|libfm|labwc" | awk '{print $2,$3}'
echo "== files"; dpkg -L wfplug-clock
for f in $(dpkg -L wfplug-clock | grep '\.so'); do strings -n 3 $f | grep -iE "format|font|%|anal|clock|colou|default" | head -60; done
cd /tmp; apt-get source -qq wfplug-clock >/dev/null 2>&1; ls -d wfplug*; mkdir -p $O/src; cp -r wfplug-clock*/src $O/src/clock 2>/dev/null
apt-get source -qq pcmanfm libfm >/dev/null 2>&1; ls -d pcmanfm* libfm*; grep -rliE "checkbox|cell_renderer_toggle|select.*check" pcmanfm*/src libfm*/src 2>/dev/null | head
echo "== system ini"; cat /etc/xdg/wf-panel-pi/*.ini 2>/dev/null
echo "== live"; useradd -m pi; mkdir -p /run/user/1000 /home/pi/Documents; chown 1000 /run/user/1000; touch /home/pi/Documents/{a.txt,b.txt}; cp -r /w/apps /home/pi/; chown -R 1000:1000 /home/pi; chmod 777 $O
cat > /tmp/live.sh <<'L'
export XDG_RUNTIME_DIR=/run/user/1000 WLR_BACKENDS=headless WLR_RENDERER=pixman WLR_LIBINPUT_NO_DEVICES=1 HOME=/home/pi USER=pi XDG_CURRENT_DESKTOP=labwc:wlroots
cd; labwc >/tmp/labwc.log 2>&1 & sleep 4; export WAYLAND_DISPLAY=wayland-0
wf-panel-pi >/tmp/panel.log 2>&1 & sleep 6; ls -la ~/.config/wf-panel-pi; cat ~/.config/wf-panel-pi/*.ini
grim /w/out/1-before.png; python3 ~/apps/clock-settings/clock-settings.py --set '%a %b %-d  %-I:%M:%S %p'; sleep 3; cat ~/.config/wf-panel-pi/*.ini; pgrep -a panel; grim /w/out/2-after.png
pkill -f wf-panel-pi; sleep 1; wf-panel-pi >/tmp/panel2.log 2>&1 & sleep 6; grim /w/out/3-restarted.png
mkdir -p ~/Desktop; bash ~/apps/tidy-files/install.sh; pcmanfm ~/Documents >/tmp/pc.log 2>&1 & sleep 6; grim /w/out/4-files.png
tail -5 /tmp/labwc.log /tmp/panel.log /tmp/panel2.log /tmp/pc.log
L
chown 1000 /tmp/live.sh; su pi -s /bin/bash -c "timeout 150 dbus-run-session bash /tmp/live.sh" 2>&1 | tail -90
