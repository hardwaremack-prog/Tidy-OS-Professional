"""Setting up a Pi that has no keyboard: from a phone, over the Pi's own temporary Wi-Fi, and by connecting a Bluetooth
mouse or keyboard by itself. Used by setupd.py, so it runs as root and only until setup is finished."""
import io, os, re, secrets, subprocess, sys, threading, time, uuid
from pathlib import Path

ADDR, PORT = os.environ.get("TIDY_PHONE_ADDR", "10.42.0.1"), int(os.environ.get("TIDY_PHONE_PORT", "80"))
KEYFILE = Path("/run/NetworkManager/system-connections/tidy-setup.nmconnection")     # in memory: gone after a restart
DNS = Path("/etc/NetworkManager/dnsmasq-shared.d/tidy-setup.conf")
SAVED = Path("/etc/NetworkManager/system-connections")
INPUTS = Path(os.environ.get("TIDY_INPUTS") or ("/etc/tidyos/test-inputs" if os.path.exists("/etc/tidyos/test-inputs") else "/proc/bus/input/devices"))      # (the tests pretend)
BT_DIR = "/usr/lib/tidyos/bluetooth"
EASY = "abcdefghjkmnpqrstuvwxyz23456789"                                              # nothing that looks like something else
ST = {"on": False, "busy": False, "error": "", "ssid": "", "password": "", "seen": False, "chosen": "", "bt": "", "code": ""}
LOCK, BT_LOCK, NETS = threading.Lock(), threading.Lock(), []


def run(*cmd, timeout=40):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout + r.stderr).strip()
    except (OSError, subprocess.SubprocessError) as e:
        return 1, str(e)


# ---------------------------------------------------------------- what's plugged in
def inputs():
    """(keyboard, mouse or touchscreen). A keyboard has the letters; a power button or a TV remote doesn't."""
    try: txt = INPUTS.read_text()
    except OSError: return True, True
    kb = ms = False
    for dev in txt.split("\n\n"):
        key = re.search(r"^B: KEY=(.*)$", dev, re.M)
        if key and key[1].split() and int(key[1].split()[-1], 16) & 0xFFFFFFFE == 0xFFFFFFFE: kb = True
        ab = re.search(r"^B: ABS=(\S.*)$", dev, re.M)
        if re.search(r"^H: Handlers=.*\bmouse\d", dev, re.M) or (ab and int(ab[1].split()[-1], 16) & 3 == 3 and "ouch" in dev): ms = True
    return kb, ms


# ---------------------------------------------------------------- the temporary Wi-Fi
def qr(text):
    import qrcode
    q = qrcode.QRCode(border=3, error_correction=qrcode.constants.ERROR_CORRECT_M); q.add_data(text); q.make()
    m = q.get_matrix(); n = len(m)
    d = "".join(f"M{x} {y}h1v1h-1z" for y, r in enumerate(m) for x, on in enumerate(r) if on)
    return f'<svg viewBox="0 0 {n} {n}" shape-rendering="crispEdges" role="img" xmlns="http://www.w3.org/2000/svg"><path fill="#fff" d="M0 0h{n}v{n}H0z"/><path d="{d}"/></svg>'


def wlan():
    rc, o = run("nmcli", "-t", "-f", "DEVICE,TYPE", "dev")
    return next((ln.split(":")[0] for ln in o.split("\n") if ln.endswith(":wifi")), "")


def start(scan, serve):
    """Makes the Wi-Fi. `scan` lists networks (it can't once the radio is busy), `serve` starts the pages on it."""
    with LOCK:
        if ST["on"] or ST["busy"]: return
        ST.update(busy=True, error="")
    try:
        run("raspi-config", "nonint", "do_wifi_country", "US"); run("rfkill", "unblock", "wifi"); run("nmcli", "radio", "wifi", "on")
        dev = ""
        for _ in range(20):
            dev = wlan()
            if dev: break
            time.sleep(1)
        if not dev: raise RuntimeError("This Pi’s Wi-Fi isn’t working, so a phone can’t connect.")
        NETS[:] = scan()
        ssid = "Tidy-Setup-" + "".join(secrets.choice("23456789") for _ in range(3)); pw = "".join(secrets.choice(EASY) for _ in range(12))
        DNS.parent.mkdir(parents=True, exist_ok=True); DNS.write_text(f"address=/#/{ADDR}\n")      # every address leads to setup, so the phone opens it by itself
        KEYFILE.parent.mkdir(parents=True, exist_ok=True); KEYFILE.touch(0o600); KEYFILE.chmod(0o600)
        KEYFILE.write_text(f"""[connection]
id=tidy-setup
uuid={uuid.uuid4()}
type=wifi
interface-name={dev}
autoconnect=false

[wifi]
mode=ap
ssid={ssid}
band=bg
channel=6

[wifi-security]
key-mgmt=wpa-psk
proto=rsn;
pairwise=ccmp;
group=ccmp;
pmf=1
psk={pw}

[ipv4]
method=shared
address1={ADDR}/24

[ipv6]
method=disabled
""")
        run("nmcli", "connection", "load", str(KEYFILE))
        rc, o = run("nmcli", "--wait", "30", "connection", "up", "tidy-setup")
        if rc: raise RuntimeError("Couldn’t start the Pi’s own Wi-Fi: " + o.split("\n")[-1][:120])
        serve()
        ST.update(on=True, ssid=ssid, password=pw, seen=False)
    except Exception as e:
        stop(); ST["error"] = str(e)
        print("phone:", e, flush=True)
    finally:
        ST["busy"] = False


def stop():
    run("nmcli", "connection", "down", "tidy-setup"); run("nmcli", "connection", "delete", "tidy-setup")
    for f in (KEYFILE, DNS): f.unlink(missing_ok=True)
    ST.update(on=False, ssid="", password="")


def keep_wifi(ssid, pw):
    """Saves the home Wi-Fi for after the restart: the radio is busy talking to the phone right now."""
    if not ssid or any(c in ssid + pw for c in "\n\r\0"): raise RuntimeError("That network name or password can’t be used.")
    if pw and not 8 <= len(pw.encode()) <= 64: raise RuntimeError("A Wi-Fi password has 8 to 63 characters.")
    esc = lambda s: s.replace("\\", "\\\\").replace(" ", "\\s")                       # the file's own rules
    raw = ";".join(str(b) for b in ssid.encode()) + ";"
    if ST["chosen"]: (SAVED / "tidy-home.nmconnection").unlink(missing_ok=True)
    f = SAVED / "tidy-home.nmconnection"; SAVED.mkdir(parents=True, exist_ok=True); f.touch(0o600); f.chmod(0o600)
    f.write_text(f"[connection]\nid={esc(ssid)}\nuuid={uuid.uuid4()}\ntype=wifi\n\n[wifi]\nmode=infrastructure\nssid={raw}\n\n"
                 + (f"[wifi-security]\nkey-mgmt=wpa-psk\npsk={esc(pw)}\n\n" if pw else "") + "[ipv4]\nmethod=auto\n\n[ipv6]\nmethod=auto\n")
    ST["chosen"] = ssid


# ---------------------------------------------------------------- Bluetooth
def bt_tool():
    sys.path.insert(0, BT_DIR)
    import pair                                                                         # the Task Manager's own pairing code
    return pair


def bt_on():
    run(BT_DIR + "/helper", "bt-on")
    return "Powered: yes" in run("bluetoothctl", "show")[1]


def bt_find(seconds=10, until=None):
    """Mice and keyboards that are in pairing mode nearby."""
    _, o = run("bluetoothctl", "devices", "Paired"); paired = set(re.findall(r"^Device (\S+)", o, re.M)); got = {}
    p = subprocess.Popen(["bluetoothctl", "--timeout", str(seconds), "scan", "on"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + seconds
    while time.time() < end and not (until and until(got)):
        time.sleep(2)
        for mac, name in re.findall(r"^Device (\S+) (.*)$", run("bluetoothctl", "devices")[1], re.M):
            if mac in paired or mac in got: continue
            _, i = run("bluetoothctl", "info", mac)
            kind = re.search(r"Icon: input-(mouse|keyboard|tablet)", i); sig = re.search(r"RSSI:.*?(-\d+)", i)
            if sig and (kind or "00001812-" in i or "00001124-" in i):                  # a signal means it's really there right now
                got[mac] = {"mac": mac, "name": name, "kind": kind[1] if kind else "mouse or keyboard", "signal": int(sig[1])}
    if p.poll() is None: p.terminate()
    return sorted(got.values(), key=lambda d: -d["signal"])


def bt_pair(mac, name):
    if not re.match(r"([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}\Z", mac): raise RuntimeError("Look for it again.")
    ST.update(bt=f"Connecting {name}…", code="")

    def tell(kind, text):
        if kind == "passkey": ST.update(code=text, bt=f"Type this code on {name}, then press Enter on it.")
        elif kind == "confirm": ST.update(code=text, bt=f"Check that {name} shows the same code.")
    with BT_LOCK:
        rc, msg = bt_tool().bt_pair(mac, notify=tell)
    ST.update(code="", bt=f"{name} is connected." if rc == 0 else f"{name} didn’t connect. Put it in pairing mode again.")
    if rc: raise RuntimeError(ST["bt"])


def bt_auto():
    """Only while there's no keyboard, no phone, and only for something close by that's in pairing mode."""
    tries = {}
    if not bt_on(): return
    while not ST["seen"]:
        kb, ms = inputs()
        if kb: ST.update(bt="", code=""); return
        want = lambda d: d["signal"] >= -72 and tries.get(d["mac"], 0) < 3 and not (ms and d["kind"] == "mouse")
        for d in bt_find(12, lambda g: any(want(x) for x in g.values())):
            if ST["seen"]: return
            if want(d):
                tries[d["mac"]] = tries.get(d["mac"], 0) + 1
                try: bt_pair(d["mac"], d["name"])
                except Exception as e: print("bluetooth:", e, flush=True)
                time.sleep(2); break
        time.sleep(1)
