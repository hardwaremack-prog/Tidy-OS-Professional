#!/usr/bin/env python3
"""Tidy Setup: the part that runs as root on the first start. Serves the setup pages to this screen only, makes the
account, then runs the Installer Portal as that person with everything taken from the card."""
import hmac, json, os, re, secrets, shutil, subprocess, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

LIB, SHARE, RUN = Path("/usr/lib/tidyos"), Path("/usr/share/tidyos"), Path("/run/tidy-setup")
PORTAL = SHARE / "portal"
os.environ["RPI_PORTAL_OFFLINE"] = "1"
sys.path.insert(0, str(PORTAL))
import portal  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import phone  # noqa: E402
INCLUDED = ["the-shelf", "tidy-oled", "tidy-suite"]
LATER = {"openarena"}                    # too big for the card: an icon in Games installs it once there is internet
TOKEN, JOB = secrets.token_urlsafe(18), None
USER_RE, HOST_RE = re.compile(r"[a-z][a-z0-9_-]{0,30}\Z"), re.compile(r"[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?\Z")


def out(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=40).stdout
    except (OSError, subprocess.SubprocessError):
        return ""


def drives():
    """Every drive Tidy OS could be copied to: never the one it's running from."""
    root = out("findmnt", "-no", "SOURCE", "/").strip()
    boot = out("lsblk", "-no", "PKNAME", root).strip().split("\n")[0]
    found = []
    try:
        devs = json.loads(out("lsblk", "-Jbdo", "NAME,SIZE,MODEL,TRAN,TYPE,RO,RM"))["blockdevices"]
    except (ValueError, KeyError):
        return []
    for d in devs:
        n = d["name"]
        if d["type"] != "disk" or d["ro"] or n == boot or not d["size"] or re.match(r"(zram|ram|loop|mtd|mmcblk\d+boot)", n):
            continue
        kind = "NVMe SSD" if n.startswith("nvme") else "SD card" if n.startswith("mmcblk") else "USB drive" if d["tran"] == "usb" else "Drive"
        parts = [x for x in out("lsblk", "-nro", "LABEL,FSTYPE,SIZE", f"/dev/{n}").strip().split("\n") if x.strip()]
        found.append({"dev": f"/dev/{n}", "kind": kind, "model": (d["model"] or "").strip(), "gb": round(d["size"] / 1e9, 1), "has": parts[:6]})
    return found


def zones():
    z = [ln.split("\t")[2] for ln in portal.read("/usr/share/zoneinfo/zone1970.tab").split("\n") if ln and ln[0] != "#"]
    return sorted({*z, "America/Detroit", "America/New_York", "Etc/UTC"})


def layouts():
    txt = portal.read("/usr/share/X11/xkb/rules/evdev.lst")
    m = re.search(r"! layout\n(.*?)\n\n", txt, re.S)
    return sorted((ln.split(None, 1) for ln in m.group(1).split("\n") if len(ln.split(None, 1)) == 2), key=lambda x: x[1]) if m else [["us", "English (US)"]]


def state():
    c = portal.catalog(); have = portal.bundled(); b = portal.board()
    items = [i for i in c["items"] if (i["kind"] == "link" or i["repo"] in have) and i["id"] not in LATER]
    return {"board": b, "catalog": {"owner": c["owner"], "categories": c["categories"], "items": items}, "installed": {}, "profile": None,
            "tidy": True, "demo": False, "job": bool(JOB), "taskmgr": "", "included": [i for i in INCLUDED if i in c["by"]],
            "setup": {"keyboard": phone.inputs()[0], "zones": zones(), "layouts": layouts(), "size": shutil.disk_usage("/").total // 10**9, "online": online(),
                      "locales": [["en_US.UTF-8", "English (United States)"], ["en_GB.UTF-8", "English (United Kingdom)"], ["en_CA.UTF-8", "English (Canada)"],
                                  ["en_AU.UTF-8", "English (Australia)"], ["es_ES.UTF-8", "Español (España)"], ["es_MX.UTF-8", "Español (México)"],
                                  ["fr_FR.UTF-8", "Français (France)"], ["fr_CA.UTF-8", "Français (Canada)"], ["de_DE.UTF-8", "Deutsch"],
                                  ["it_IT.UTF-8", "Italiano"], ["pt_BR.UTF-8", "Português (Brasil)"], ["nl_NL.UTF-8", "Nederlands"]]}}


def online():
    return out("nmcli", "-t", "-f", "STATE", "general").startswith("connected")


def wifi():
    if phone.ST["on"]: return {"online": False, "later": True, "chosen": phone.ST["chosen"], "list": phone.NETS}
    return {**scan_wifi(), "chosen": phone.ST["chosen"]}


def scan_wifi():
    out("rfkill", "unblock", "wifi")
    out("nmcli", "radio", "wifi", "on")
    best = {}
    for ln in out("nmcli", "-t", "-e", "yes", "-f", "SIGNAL,SECURITY,SSID", "dev", "wifi", "list", "--rescan", "yes").split("\n"):
        f = re.split(r"(?<!\\):", ln, maxsplit=2)
        if len(f) == 3 and f[2]:
            name = re.sub(r"\\(.)", r"\1", f[2])
            if name not in best or int(f[0] or 0) > best[name]["signal"]:
                best[name] = {"ssid": name, "signal": int(f[0] or 0), "locked": bool(f[1].strip())}
    return {"online": online(), "list": sorted(best.values(), key=lambda x: -x["signal"])[:30]}


def join_wifi(d):
    ssid, pw = str(d["ssid"]), str(d.get("password") or "")
    if phone.ST["on"]: return phone.keep_wifi(ssid, pw)
    if d.get("country"):
        out("raspi-config", "nonint", "do_wifi_country", re.sub(r"[^A-Z]", "", str(d["country"]))[:2] or "US")
    cmd = ["nmcli", "--wait", "40", "--ask", "dev", "wifi", "connect", ssid]          # --ask keeps the password out of the process list
    r = subprocess.run(cmd, input=pw + "\n", capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError("Couldn't join. Check the password and try again.")


# ---------------------------------------------------------------- the two jobs
def clone(job, d):
    dev = str(d.get("dev"))
    if dev not in [x["dev"] for x in drives()]:
        raise RuntimeError("That drive isn't there any more.")

    def copy(j):
        p = subprocess.Popen([str(LIB / "tidy-clone"), dev], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace")
        last, buf = "", ""
        while True:
            ch = p.stdout.read(64)
            if not ch: break
            buf += ch
            *done, buf = re.split(r"[\r\n]", buf)
            for ln in done:
                m = re.search(r"(\d+)%", ln)
                if m:
                    j.steps[0]["name"] = f"Copy Tidy OS to the drive: {m.group(1)}%"
                elif ln.strip() and ln != last:
                    j.log("   " + ln); last = ln
        if p.wait():
            raise RuntimeError(last or "The copy stopped.")
        j.steps[0]["name"] = "Copy Tidy OS to the drive"

    def first(j):
        r = subprocess.run(["raspi-config", "nonint", "do_boot_order", "B2"], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError("couldn't change it. Take the SD card out before you start the Pi.")
    job.step("copy", "Copy Tidy OS to the drive", copy)
    if d.get("first"):
        job.step("order", "Start from that drive first", first)
    job.kind = "clone"; job.reboot = True


def check_person(s):
    u, pw = str(s.get("user", "")), str(s.get("password", ""))
    if not USER_RE.match(u): raise RuntimeError("The user name needs small letters and numbers, starting with a letter.")
    if u != "pi" and out("getent", "passwd", u): raise RuntimeError("That user name is used by the system. Pick another.")
    if len(pw) < 4 or "\n" in pw or "\0" in pw: raise RuntimeError("The password needs at least 4 characters.")
    if not HOST_RE.match(str(s.get("host", ""))): raise RuntimeError("The computer name can use letters, numbers and dashes.")
    if s.get("zone") not in zones(): raise RuntimeError("Pick a time zone.")
    if not re.match(r"[a-z]{2}_[A-Z]{2}\.UTF-8\Z", str(s.get("locale"))): raise RuntimeError("Pick a language.")
    if s.get("layout") not in [x[0] for x in layouts()]: raise RuntimeError("Pick a keyboard.")


def login(u, auto):
    """Who the Pi logs in as from now on (it was the temporary setup user)."""
    p = Path("/etc/lightdm/lightdm.conf")
    if p.exists(): p.write_text(re.sub(r"(?m)^#?autologin-user=.*$", f"autologin-user={u}" if auto else "#autologin-user=", p.read_text()))
    p = Path("/etc/systemd/system/getty@tty1.service.d/autologin.conf")
    if p.exists():
        if auto: p.write_text(re.sub(r"--autologin \S+", f"--autologin {u}", p.read_text()))
        else: p.unlink()


def install(job, plan):
    s = plan.pop("setup", None) or {}
    check_person(s)
    u = s["user"]
    plan["apps"] = list(dict.fromkeys([*INCLUDED, *[str(x) for x in plan.get("apps", [])]]))
    plan["taskmgr"] = {**(plan.get("taskmgr") or {}), "install": True, "ai": False}

    def rc(j, *a): portal.sh(j, ["raspi-config", "nonint", *a])

    def region(j):
        rc(j, "do_change_timezone", s["zone"]); rc(j, "do_configure_keyboard", s["layout"])
        if s["locale"] != "en_US.UTF-8": rc(j, "do_change_locale", s["locale"])
        rc(j, "do_wifi_country", s["locale"][3:5])

    def account(j):
        h = subprocess.run(["openssl", "passwd", "-6", "-stdin"], input=s["password"] + "\n", capture_output=True, text=True, check=True).stdout.strip()
        mark = Path("/var/lib/userconf-pi/autologin")
        if s.get("autologin"):
            mark.parent.mkdir(parents=True, exist_ok=True); mark.touch()
        else:
            mark.unlink(missing_ok=True)
        r = subprocess.run(["/usr/lib/userconf-pi/userconf", u, h], capture_output=True, text=True)
        if not out("getent", "passwd", u):
            raise RuntimeError("couldn't make the account: " + r.stderr[-200:])
        home = Path(f"/home/{u}")
        full = re.sub(r"[:,\n]", " ", str(s.get("name") or "")).strip()[:60]
        if full: portal.sh(j, ["usermod", "-c", full, u])
        for g in ("adm", "dialout", "cdrom", "sudo", "audio", "video", "plugdev", "games", "users", "input", "render", "netdev", "gpio", "i2c", "spi", "lpadmin"):
            subprocess.run(["usermod", "-aG", g, u], capture_output=True)
        for n in (".bashrc", ".profile", ".bash_logout"):
            if not (home / n).exists(): shutil.copy(f"/etc/skel/{n}", home / n)
        for n in ("Desktop", "Documents", "Downloads", "Music", "Pictures", "Videos"): (home / n).mkdir(exist_ok=True)
        dest = home / ".local/share/rpi-installer/portal"; dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(PORTAL, dest, dirs_exist_ok=True)
        if (SHARE / "npm-cache").is_dir(): shutil.copytree(SHARE / "npm-cache", home / ".npm", dirs_exist_ok=True)
        portal.sh(j, ["chown", "-R", f"{u}:{u}", home])

    def apps(j):
        import pwd
        uid = pwd.getpwnam(u).pw_uid
        sudoers, shim = Path("/etc/sudoers.d/020_tidy-setup"), [Path("/usr/local/bin") / n for n in ("apt-get", "apt")]
        pf, prog = RUN / "plan.json", RUN / "progress"
        prog.mkdir(exist_ok=True); shutil.chown(prog, u)
        try:
            sudoers.write_text(f"Defaults:{u} !authenticate\n{u} ALL=(ALL) NOPASSWD: ALL\n"); sudoers.chmod(0o440)        # only while this runs
            for x in shim: shutil.copy(LIB / "shim" / x.name, x); x.chmod(0o755)
            pf.write_text(json.dumps(plan)); pf.chmod(0o600); shutil.chown(pf, u)
            subprocess.run(["loginctl", "enable-linger", u], capture_output=True); time.sleep(2)
            env = {"HOME": f"/home/{u}", "USER": u, "LOGNAME": u, "SHELL": "/bin/bash", "PATH": "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin",
                   "XDG_RUNTIME_DIR": f"/run/user/{uid}", "DBUS_SESSION_BUS_ADDRESS": f"unix:path=/run/user/{uid}/bus",
                   "RPI_PORTAL_OFFLINE": "1", "LANG": "C.UTF-8", "DEBIAN_FRONTEND": "noninteractive",
                   **{k: v for k, v in os.environ.items() if k.startswith("RPI_PORTAL_")}}
            p = subprocess.Popen(["runuser", "-u", u, "--", "python3", f"/home/{u}/.local/share/rpi-installer/portal/portal.py", "--plan", str(pf),
                                  "--progress", str(prog / "job.json")], env=env, cwd=f"/home/{u}", stdout=open(RUN / "apps.log", "w"), stderr=subprocess.STDOUT)
            while p.poll() is None:
                j.child = load(prog / "job.json"); time.sleep(0.5)
            j.child = load(prog / "job.json")
            if p.returncode: raise RuntimeError("the app installer stopped: " + portal.read(RUN / "apps.log")[-200:])
        finally:
            for x in (sudoers, pf, *shim): x.unlink(missing_ok=True)
            if "poddeck" not in plan["apps"]: subprocess.run(["loginctl", "disable-linger", u], capture_output=True)

    def finish(j):
        portal.sh(j, ["raspi-config", "nonint", "do_hostname", s["host"]])
        Path("/etc/tidyos").mkdir(exist_ok=True); Path("/etc/tidyos/setup-done").write_text(time.strftime("%F %T\n"))
        shutil.copy(RUN / "apps.log", "/var/log/tidy-setup.log"); Path("/var/log/tidy-setup.log").chmod(0o640)
        login(u, bool(s.get("autologin")))
        subprocess.run(["systemctl", "enable", "tidy-cleanup.service"], capture_output=True)      # takes the temporary setup user away on the next start
        if "console" in (plan.get("settings") or []):
            subprocess.run(["systemctl", "set-default", "multi-user.target"], capture_output=True)
        src, desk = Path("/usr/share/applications/tidyos-pro.desktop"), Path(f"/home/{u}/Desktop/Apps")
        if src.exists():
            desk.mkdir(parents=True, exist_ok=True); shutil.copy(src, desk / "TidyOS Pro.desktop"); (desk / "TidyOS Pro.desktop").chmod(0o755)
        src = SHARE / "install-openarena.desktop"
        if src.exists():
            for f in (Path(f"/home/{u}/Desktop/Games/Install OpenArena.desktop"), Path(f"/home/{u}/.local/share/applications/tidy-get-openarena.desktop")):
                f.parent.mkdir(parents=True, exist_ok=True); shutil.copy(src, f); f.chmod(0o755)
        portal.sh(j, ["chown", "-R", f"{u}:{u}", f"/home/{u}"])
        subprocess.run(["sync"])
    job.step("region", "Language, time and keyboard", region)
    job.step("account", "Your account", account)
    job.step("apps", "Games and apps", apps)
    job.step("finish", "Finishing touches", finish)
    job.kind = "install"; job.reboot = True; job.child = None


def load(p):
    try: return json.loads(p.read_text())
    except (OSError, ValueError): return None


def view(since):
    v = JOB.view(since); c = getattr(JOB, "child", None); v["kind"] = getattr(JOB, "kind", ""); v["auto"] = getattr(JOB, "auto", False) or (phone.ST["on"] and JOB.done)
    if c:                                  # show each app as its own line instead of one long "Games and apps"
        i = next(k for k, s in enumerate(v["steps"]) if s["id"] == "apps")
        v["steps"][i:i + 1] = c["steps"]
        v["lines"] = (v["lines"] + [x for x in c["lines"]])[-400:]; v["all"] = True
        v["nvme"] = c["nvme"]
    return v


def leave(how):
    (RUN / "url").unlink(missing_ok=True)
    nvme = JOB and how == "reboot" and ((getattr(JOB, "child", None) or {}).get("nvme"))

    def go():
        if nvme and subprocess.run(["/usr/local/bin/rpi500-helper", "nvme", "on"]).returncode == 0: return
        subprocess.run(["systemctl", how])
    threading.Timer(1, go).start()


def work(j):
    j.run()
    if phone.ST["on"] and not any(s["status"] == "fail" and s["id"] in ("copy", "account") for s in j.steps):
        j.auto = True; time.sleep(60)                    # nobody may be able to press Restart here, and the phone may have dropped off
        leave("reboot")


class H(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    types = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".json": "application/json", ".jpg": "image/jpeg", ".png": "image/png", ".svg": "image/svg+xml"}

    def log_message(self, *a): pass

    def send(self, code, body, ctype="application/json"):
        if not isinstance(body, bytes): body = json.dumps(body).encode()
        self.send_response(code)
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"), ("X-Content-Type-Options", "nosniff")):
            self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)

    hosts = ()

    def allowed(self):
        port = self.server.server_port
        return self.headers.get("Host", "") in (self.hosts or (f"127.0.0.1:{port}", f"localhost:{port}")) and hmac.compare_digest(self.headers.get("X-Token", "").encode(), TOKEN.encode())

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/api/"):
            if not self.allowed(): return self.send(403, {"error": "no"})
            if u.path == "/api/state": return self.send(200, state())
            if u.path == "/api/wifi": return self.send(200, wifi())
            if u.path == "/api/phone": return self.send(200, phone_view())
            if u.path == "/api/bt":
                if not phone.bt_on(): return self.send(400, {"error": "Bluetooth didn’t turn on."})
                return self.send(200, phone.bt_find(10))
            if u.path == "/api/drives": return self.send(200, drives())
            if u.path == "/api/job":
                q = urllib.parse.parse_qs(u.query).get("since", ["0"])[0]
                return self.send(200, view(int(q) if q.isdigit() else 0) if JOB else None)
            return self.send(404, {"error": "not found"})
        rel = {"/": "index.html"}.get(u.path, urllib.parse.unquote(u.path).lstrip("/"))
        f = SHARE / "setup.js" if rel == "setup.js" else SHARE / "logo.png" if rel == "web/icon.png" else (PORTAL / rel).resolve()
        if rel in ("setup.js", "web/icon.png", "index.html") or (rel.split("/")[0] in ("web", "thumbs") and PORTAL in f.parents):
            if f.is_file() and f.suffix in self.types: return self.send(200, f.read_bytes(), self.types[f.suffix])
        self.send(404, {"error": "not found"})

    def do_POST(self):
        global JOB
        if not self.allowed(): return self.send(403, {"error": "no"})
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n > 200000: raise RuntimeError("too big")
            d = json.loads(self.rfile.read(n) or b"{}")
            busy = JOB and not JOB.done
            if self.path in ("/api/install", "/api/clone"):
                with portal.LOCK:
                    if busy: raise RuntimeError("Something is already running.")
                    j = portal.Job("Setting up Tidy OS" if self.path == "/api/install" else "Copying Tidy OS")
                    (install if self.path == "/api/install" else clone)(j, d)
                    JOB = j
                threading.Thread(target=work, args=(j,), daemon=True).start()
            elif self.path == "/api/check": check_person(d)
            elif self.path == "/api/wifi": join_wifi(d)
            elif self.path == "/api/bt": phone.bt_pair(str(d.get("mac")), str(d.get("name") or "It")[:60])
            elif self.path == "/api/phone" and not self.hosts:
                threading.Thread(target=phone.start, args=(nets, serve_phone), daemon=True).start() if d.get("on") else phone.stop()
            elif self.path == "/api/stop": pass
            elif self.path in ("/api/reboot", "/api/poweroff"):
                if busy: raise RuntimeError("Wait until it's finished.")
                leave("reboot" if self.path == "/api/reboot" else "poweroff")
            else: return self.send(404, {"error": "not found"})
            self.send(200, {"ok": True})
        except (RuntimeError, KeyError, ValueError, OSError, StopIteration) as e:
            self.send(400, {"error": str(e)})


class Phone(H):
    """The same pages for the phone, on the Pi's own temporary Wi-Fi only."""
    hosts = (phone.ADDR, f"{phone.ADDR}:{phone.PORT}")

    def do_GET(self):
        if self.headers.get("Host", "") not in self.hosts or self.path == "/start":   # the phone checking for internet: show it setup instead
            self.send_response(302)
            for k, v in (("Location", phone_url()), ("Content-Length", "0"), ("Cache-Control", "no-store")): self.send_header(k, v)
            return self.end_headers()
        if self.path == "/api/state" and self.allowed(): phone.ST["seen"] = True
        H.do_GET(self)


def phone_url():
    return f"http://{phone.ADDR}" + ("" if phone.PORT == 80 else f":{phone.PORT}") + f"/#{TOKEN}"


def serve_phone():
    if not getattr(serve_phone, "srv", None):
        serve_phone.srv = ThreadingHTTPServer((phone.ADDR, phone.PORT), Phone)
        threading.Thread(target=serve_phone.srv.serve_forever, daemon=True).start()


def nets():
    return scan_wifi()["list"]


def phone_view():
    st = phone.ST; kb, ms = phone.inputs()
    v = {k: st[k] for k in ("on", "busy", "error", "seen", "bt", "code", "ssid", "password")}
    v.update(keyboard=kb, mouse=ms, job=bool(JOB))
    if st["on"]: v.update(join=phone.qr(f"WIFI:T:WPA;S:{st['ssid']};P:{st['password']};;"), open=phone.qr(phone_url()))
    return v


def no_keyboard():
    """Nothing to type on: get the phone way ready, and look for a Bluetooth keyboard or mouse."""
    time.sleep(3)
    if phone.inputs()[0]: return
    phone.start(nets, serve_phone)
    phone.bt_auto()


def main():
    RUN.mkdir(mode=0o755, exist_ok=True)
    phone.DNS.unlink(missing_ok=True)
    srv = ThreadingHTTPServer(("127.0.0.1", 8455), H)
    f = RUN / "url"; f.write_text(f"http://127.0.0.1:{srv.server_port}/#{TOKEN}"); f.chmod(0o640)
    try: shutil.chown(f, group=int(os.environ.get("SUDO_GID", 0)))
    except (OSError, LookupError): pass
    threading.Thread(target=no_keyboard, daemon=True).start()
    srv.serve_forever()


if __name__ == "__main__":
    main()
