#!/bin/bash
# The Pi's temporary Wi-Fi with two simulated radios: one belongs to the running image (the Pi), one plays the phone.
# phone_test.sh MACHINE SHOTS_DIR   (the image is already running as a container)
M=$1; in_() { sudo systemd-run -q -M "$M" --wait --pipe /bin/bash -s <<<"$1"; }
for p in "linux-modules-extra-$(uname -r)" iw wpasupplicant udhcpc dnsutils; do sudo apt-get install -y "$p" >/dev/null 2>&1 || echo "no $p"; done
sudo modprobe mac80211_hwsim radios=2 || { echo "PHONE: no simulated radios on this computer"; exit 0; }
sudo rfkill unblock all 2>/dev/null; pid=$(sudo machinectl show "$M" -p Leader --value)
mapfile -t ph < <(ls -d /sys/class/ieee80211/* | xargs -n1 basename); mine=$(ls /sys/class/ieee80211/${ph[1]}/device/net | head -1)
sudo iw phy "${ph[0]}" set netns "$pid"; sleep 3; in_ 'ls /sys/class/net; nmcli dev; mkdir -p /etc/tidyos; : > /etc/tidyos/test-inputs; rm -rf /run/tidy-setup'
sudo systemd-run -q -M "$M" --unit=phonetest /bin/bash -c 'exec python3 /usr/lib/tidyos/setupd.py >/tmp/phone.log 2>&1'; for _ in $(seq 30); do sleep 3; v=$(in_ 'u=$(cat /run/tidy-setup/url); curl -s -H "X-Token: ${u#*#}" http://127.0.0.1:8455/api/phone'); grep -q '"on": true' <<<"$v" && break; done
ssid=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["ssid"])' "$v"); pw=$(python3 -c 'import json,sys;print(json.loads(sys.argv[1])["password"])' "$v"); echo "PHONE: the Pi made $ssid"; [ -n "$ssid" ] || { in_ 'cat /tmp/phone.log; nmcli dev; journalctl -u NetworkManager --no-pager | tail -30'; exit 1; }
wpa_passphrase "$ssid" "$pw" > /tmp/w.conf; sudo ip link set "$mine" up; sudo wpa_supplicant -B -i "$mine" -c /tmp/w.conf; for _ in $(seq 20); do iw dev "$mine" link | grep -q SSID && break; sleep 1; done; iw dev "$mine" link | head -3
printf '#!/bin/sh\n[ "$1" = bound ] && ip addr add $ip/24 dev $interface && echo "PHONE: got address $ip, DNS $dns"\n' > /tmp/dh; chmod +x /tmp/dh; sudo timeout 30 busybox udhcpc -i "$mine" -s /tmp/dh -n -q 2>&1 | tail -3; ip -4 -br addr show "$mine"
loc=$(curl -s -m 10 --interface "$mine" -o /dev/null -w '%{redirect_url}' -H 'Host: captive.apple.com' http://10.42.0.1/hotspot-detect.html); echo "PHONE: the iPhone's check is sent to ${loc%%#*}"
dig +short +time=3 @10.42.0.1 captive.apple.com 2>/dev/null | sed 's/^/PHONE: captive.apple.com is /'
curl -s -m 20 --interface "$mine" -H "X-Token: ${loc#*#}" http://10.42.0.1/api/state | python3 -c 'import json,sys; d=json.load(sys.stdin); print("PHONE: setup opened,", len(d["catalog"]["items"]), "apps")' && echo "PHONE OK"
curl -s -m 20 --interface "$mine" -H "X-Token: ${loc#*#}" -d '{"ssid":"My Home","password":"pass word 1"}' http://10.42.0.1/api/wifi; echo; in_ 'nmcli connection load /etc/NetworkManager/system-connections/tidy-home.nmconnection; nmcli -s -t -f connection.id,802-11-wireless.ssid,802-11-wireless-security.psk connection show "My Home"'
echo "without the code: $(curl -s -m 5 --interface "$mine" -o /dev/null -w '%{http_code}' http://10.42.0.1/api/state)"
in_ 'cat /tmp/phone.log; u=$(cat /run/tidy-setup/url); curl -s -H "X-Token: ${u#*#}" -d "{}" http://127.0.0.1:8455/api/phone; sleep 4; nmcli -t -f NAME connection; ls /etc/NetworkManager/dnsmasq-shared.d; systemctl stop phonetest; rm -rf /run/tidy-setup /etc/NetworkManager/system-connections/tidy-home.nmconnection'
sudo pkill wpa_supplicant; true
