#!/bin/bash
# Once, on the first start after Tidy Setup: removes the temporary setup user, which could do anything without a password.
W=rpi-first-boot-wizard
[ -e /etc/tidyos/setup-done ] || exit 0
[ -n "$(getent passwd 1000)" ] || exit 1
getent passwd $W >/dev/null && { pkill -KILL -u $W; userdel -rf $W 2>/dev/null; }
rm -f /etc/NetworkManager/dnsmasq-shared.d/tidy-setup.conf
rm -f /etc/sudoers.d/010_wiz-nopasswd /etc/sudoers.d/020_tidy-setup
systemctl disable userconfig.service tidy-cleanup.service 2>/dev/null
exit 0
