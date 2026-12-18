#!/bin/bash
# Ctrl+Alt+B opens the Task Manager's Bluetooth pairing window (keyboard only), from the very first screen on.
# Once the Task Manager is installed, its own shortcut takes over.
set -euo pipefail
D=/usr/lib/tidyos/bluetooth; S=/usr/share/tidyos/bundle/Pi-Task-Manager-HotSpot.tar.gz; t=$(mktemp -d)
tar xzf $S -C "$t" --strip-components=1; mkdir -p $D
install -m 755 "$t/rpi500-taskmgr/rpi500-helper" $D/helper
sed 's#^HELPER = .*#HELPER = "/usr/lib/tidyos/bluetooth/helper"#' "$t/rpi500-taskmgr/rpi500_taskmgr.py" > $D/pair.py; rm -r "$t"
grep -q '^HELPER = "/usr/lib/tidyos' $D/pair.py; grep -q '"--pair" in sys.argv' $D/pair.py; grep -q '^bt-on)' $D/helper
python3 - <<'P'
import re
p = "/etc/xdg/labwc/rc.xml"; s = open(p, encoding="utf-8").read()
old = re.findall(r'<keybind\b[^>]*key="(?:C-A|A-C)-[bB]"', s); print("shortcut already there:", old or "none")
s = re.sub(r'[ \t]*<keybind\b[^>]*key="(?:C-A|A-C)-[bB]"[^>]*(?:/>|>.*?</keybind>)[ \t]*\n?', "", s, flags=re.S)
k = '    <keybind key="C-A-b"><action name="Execute" command="/usr/bin/python3 /usr/lib/tidyos/bluetooth/pair.py --pair"/></keybind>\n'
i = s.rfind("</keyboard>")
if i >= 0: s = s[:i] + k + "  " + s[i:]
else: s, n = re.subn(r"(</(?:labwc_config|openbox_config)>\s*)$", lambda m: "  <keyboard>\n    <default />\n" + k + "  </keyboard>\n" + m[1], s); assert n == 1
# Setup fills the whole screen, so this window has to be told to come out on top
rule = '    <windowRule title="Bluetooth*pair*" matchOnce="no"><action name="ToggleAlwaysOnTop"/><action name="Raise"/><action name="Focus"/></windowRule>\n'
if "</windowRules>" in s: s = s.replace("</windowRules>", rule + "  </windowRules>", 1)
else: s, n = re.subn(r"(</(?:labwc_config|openbox_config)>\s*)$", lambda m: "  <windowRules>\n" + rule + "  </windowRules>\n" + m[1], s); assert n == 1
import xml.dom.minidom as x; x.parseString(s.encode()); open(p, "w", encoding="utf-8").write(s)
P
grep -n 'bluetooth/pair\|Bluetooth\*' /etc/xdg/labwc/rc.xml; labwc --version || true
