#!/usr/bin/env python3
"""Tidy Finder for your phone. One Raspberry Pi runs this; any phone on the same Wi-Fi opens http://tidy-finder.local:8465
and sees every The Shelf, TidyOS, TidyOS Pro and Tidy OS Professional, then everything else that's connected.

It only looks (plain page requests, nothing is changed or sent), and only while somebody has the page open.
Python's own parts only. ieee-data (makers' names) and avahi-utils (the .local name) are used when they're there."""
import csv, errno, http.client, ipaddress, json, os, re, select, socket, socketserver, struct, subprocess, sys, threading, time, zlib
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

VERSION, PORT, NAME = "1.0", 8465, "tidy-finder.local"
BEACON = 41234                       # every Shelf and TidyOS says hello here every 3-15 seconds
PORTS = (80, 8080, 8480, PORT)       # boards / The Shelf / TidyOS Pro on a Pi / another Pi running this
HERE = Path(__file__).resolve().parent
ABOUT = Path("/usr/share/tidyos/about.json")
TIDY, PRO, PROF, SHELF, LITE, EITHER = "TidyOS", "TidyOS Pro", "Tidy OS Professional", "The Shelf", "The Shelf Lite", "TidyOS or TidyOS Pro"
ORDER = [PROF, PRO, TIDY, EITHER, SHELF, LITE]
SSIDS = [(re.compile(r"^TidyOS-[0-9A-F]{6}", re.I), EITHER),
         (re.compile(r"^(The-Shelf-|TheShelf|shelf-(v3|v4|v4mmc|xiao|esp32)-)", re.I), SHELF),
         (re.compile(r"^Shelf-Lite-", re.I), LITE)]
TIDY_NAME = re.compile(r"^tidyos-[0-9a-f]{6}", re.I)


# ------------------------------------------------------------------ this Pi's networks
def run(*cmd, timeout=12):
    try: return subprocess.run(cmd, capture_output=True, timeout=timeout).stdout.decode("utf-8", "replace")
    except (OSError, subprocess.SubprocessError): return ""


def private(ip):
    try: a = ipaddress.ip_address(ip)
    except ValueError: return False
    return a.version == 4 and a.is_private


def my_nets():
    """[(address, network card)], the one that leads to the router first. Virtual networks inside the Pi don't count."""
    out = []
    try:
        for i in json.loads(run("ip", "-j", "-4", "addr") or "[]"):
            if re.match(r"(lo|docker|br-|veth|virbr|podman|cni|tun|tap|wg|tailscale)", i.get("ifname", "lo")): continue
            out += [(a["local"], i["ifname"]) for a in i.get("addr_info", []) if private(a.get("local", "")) and not a["local"].startswith("169.254.")]
    except (ValueError, KeyError): pass
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try: s.connect(("192.0.2.1", 9)); main = s.getsockname()[0]           # sends nothing; only asks which address would be used
    except OSError: main = ""
    finally: s.close()
    return sorted(out, key=lambda x: x[0] != main)


def router():
    m = re.search(r"default via (\S+)", run("ip", "-4", "route"))
    return m[1] if m else ""


def sweep(ips, ports, wait=2.4):
    """Knocks on every address at once. {ip: open ports}; an address that refuses is there too, with none."""
    out, todo = {}, [(ip, p) for ip in ips for p in ports]
    for at in range(0, len(todo), 600):
        ep, socks = select.poll(), {}
        for ip, p in todo[at:at + 600]:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM | socket.SOCK_NONBLOCK)
            if s.connect_ex((ip, p)) not in (0, errno.EINPROGRESS): s.close(); continue
            socks[s.fileno()] = (s, ip, p); ep.register(s, select.POLLOUT)
        end = time.monotonic() + wait
        while socks and time.monotonic() < end:
            for fd, _ in ep.poll(100):
                s, ip, p = socks.pop(fd); ep.unregister(fd)
                e = s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR); s.close()
                if e == 0: out.setdefault(ip, set()).add(p)
                elif e == errno.ECONNREFUSED: out.setdefault(ip, set())
        for s, _, _ in socks.values(): s.close()
    return out


# ------------------------------------------------------------------ asking one address what it is
def get(ip, port, path, limit=8192, timeout=4):
    """The start of a page. Reads a little and hangs up: the boards are short on memory."""
    c = http.client.HTTPConnection(ip, port, timeout=timeout)
    try:
        c.request("GET", path, headers={"User-Agent": "TidyFinder/" + VERSION, "Connection": "close"})
        b = c.getresponse().read(limit)
        if b[:2] == b"\x1f\x8b": b = zlib.decompressobj(31).decompress(b, 65536)      # the boards keep their pages zipped
        return b.decode("utf-8", "replace")
    except (OSError, http.client.HTTPException, zlib.error, ValueError): return ""
    finally: c.close()


def get_json(ip, port, path):
    try: d = json.loads(get(ip, port, path))
    except ValueError: return {}
    return d if isinstance(d, dict) else {}


def title(text):
    m = re.search(r"<title>([^<]*)", text, re.I)
    return m[1].strip() if m else ""


def item(kind, ip, port, name="", **kw):
    return dict({"kind": kind, "ip": ip, "port": port, "name": name, "id": "", "detail": "", "state": "ok"}, **kw)


def about():
    """What this Pi says about itself, so a finder on another Pi knows for certain."""
    d = {"app": "tidy-finder", "name": socket.gethostname(), "professional": "", "pro": False}
    try: d["professional"] = str(json.loads(ABOUT.read_text()).get("version", "?"))[:20]
    except (OSError, ValueError): pass
    if title(get("127.0.0.1", 8480, "/", timeout=1.5)) == PRO: d["pro"] = True         # it answers only on the Pi itself
    return d


def identify(ip, ports, heard=None, me=False):
    """Everything of ours running at one address. heard: {id: hello} picked up from its broadcasts."""
    out, heard, ports = [], heard or {}, set(ports)
    host = "127.0.0.1" if me else ip
    pages = {p: get(host, p, "/") for p in sorted(ports - {PORT})}
    pages.update({p: get(host, p, "/", timeout=8) for p, t in pages.items() if not t})  # a busy board: once more, patiently
    titles = {p: title(t) for p, t in pages.items()}

    a = about() if me else get_json(host, PORT, "/about") if PORT in ports else {}
    if a.get("app") != "tidy-finder": a = {}
    pi = str(a.get("name", ""))[:60]
    if a.get("professional"): out.append(item(PROF, ip, 0, pi, detail=f"version {str(a['professional'])[:20]}"))

    tidy = None
    for p, t in titles.items():
        if t in (TIDY, PRO) and not (me and p == 8480):
            tidy = item(t, ip, p, detail="running on a Raspberry Pi" if p == 8480 else ""); out.append(tidy); break
    if a.get("pro") and not (tidy and tidy["port"] == 8480):
        if me and sweep([ip], [8480], 1).get(ip): out.append(item(PRO, ip, 8480, pi, detail="running on a Raspberry Pi"))      # started with --lan
        else: out.append(item(PRO, ip, 0, pi, state="limited", detail="running, but it opens only on that Pi"))

    shelf = None
    for p in sorted(titles, key=lambda p: p != 8080):
        t = titles[p]
        if "local-only access" in pages[p].lower():
            shelf = item(SHELF, ip, p, state="limited", detail="running, but open only on its own computer")
        elif t.startswith(LITE):
            d = get_json(host, p, "/api/info")
            shelf = item(LITE, ip, p, str(d.get("host", ""))[:60], detail=" · ".join(str(x)[:40] for x in (d.get("board"), d.get("fw") and f"v{d['fw']}") if x))
        elif t.startswith(SHELF) or t == "Update The Shelf":
            shelf = item(SHELF, ip, p); d = get_json(host, p, "/api/board/info")
            if d.get("board"): shelf.update(detail=f"{str(d['board'])[:40]} · v{str(d.get('fw', '?'))[:20]}", name=str(d.get("host", ""))[:60])     # (only these three are kept)
            else: shelf["detail"] = "on a computer or Raspberry Pi"
            if get_json(host, p, "/api/power").get("on") is False: shelf.update(state="off", detail="running, but its on/off switch is off")
        if shelf: out.append(shelf); break

    for p in sorted(ports - {80, 8480, PORT}):                            # who it says it is (The Shelf and TidyOS answer the same way)
        d = get_json(host, p, "/api/messaging/identity")
        if not (d.get("id") and d.get("name") and "status" in d): continue
        who = shelf if shelf and shelf["port"] == p else tidy or shelf
        if not who:
            who = item(EITHER if TIDY_NAME.match(str(d["name"])) else SHELF, ip, p, detail="answering messages, but not its page"); out.append(who)
        who.update(id=str(d["id"])[:64], name=str(d["name"])[:60])

    if not out:                                                           # heard, but it wouldn't answer
        out = [item(EITHER if TIDY_NAME.match(h["name"]) else SHELF, ip, h["port"], h["name"], id=h["id"], state="limited", detail="saying hello, but not answering") for h in heard.values()]
    for x in out:
        if not x["name"]: x["name"] = next((h["name"] for h in heard.values() if bool(TIDY_NAME.match(h["name"])) == (x is tidy)), "")

    if not a and shelf and "computer or" in shelf["detail"]:              # a Tidy OS card from before it had this finder
        names = [x["name"] for x in out] + [h["name"] for h in heard.values()]
        default = any(n.lower().split(".")[0] == "tidy-pi" for n in names)
        if default or (tidy and tidy["port"] == 8480):
            out.insert(0, item(PROF, ip, 0, shelf["name"], state="likely", detail="its name is tidy-pi" if default else "The Shelf and TidyOS Pro are on the same Pi"))
    return out


# ------------------------------------------------------------------ everything else: a name and a maker
def ask_name(ip, server, port, timeout=1.2):
    """The reverse name of an address, from the router (53) or from the device itself (5353)."""
    q = b"".join(bytes([len(p)]) + p.encode() for p in ip.split(".")[::-1] + ["in-addr", "arpa"]) + b"\0"
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    try:
        s.sendto(b"TF\1\0\0\1\0\0\0\0\0\0" + q + b"\0\x0c\0\1", (server, port)); b, frm = s.recvfrom(2048)
        qd, an = struct.unpack(">HH", b[4:8]); at = 12
        if frm[0] != server or not an: return ""

        def name(at, hops=0):
            parts = []
            while True:
                n = b[at]
                if n == 0: return parts, at + 1
                if n >= 192:
                    if hops > 8: raise ValueError
                    return parts + name(((n & 63) << 8) | b[at + 1], hops + 1)[0], at + 2
                parts.append(b[at + 1:at + 1 + n].decode("utf-8", "replace")); at += n + 1
        for _ in range(qd): at = name(at)[1] + 4
        for _ in range(an):
            at = name(at)[1]; kind, _, _, size = struct.unpack(">HHIH", b[at:at + 10]); at += 10
            if kind == 12: return ".".join(name(at)[0])
            at += size
    except (OSError, IndexError, ValueError, struct.error): pass
    finally: s.close()
    return ""


def ask_windows(ip, timeout=1.2):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    try:
        s.sendto(b"TF\0\0\0\1\0\0\0\0\0\0 CK" + b"A" * 30 + b"\0\0!\0\1", (ip, 137)); b = s.recv(1024)
        for i in range(b[56]):
            e = b[57 + 18 * i:75 + 18 * i]
            if e[15] == 0 and not e[16] & 0x80: return e[:15].decode("ascii", "replace").strip()
    except (OSError, IndexError): pass
    finally: s.close()
    return ""


def makers():
    out = {}
    for f in ("oui", "mam", "oui36"):
        try:
            with open(f"/usr/share/ieee-data/{f}.csv", encoding="utf-8", errors="replace", newline="") as h:
                for r in csv.reader(h):
                    if len(r) > 2: out[r[1].upper()] = r[2].strip()
        except OSError: pass
    return out


def maker(mac, table):
    h = mac.replace(":", "").upper()
    if int(h[:2], 16) & 2: return "Hides its maker, as most phones and tablets do"
    n = table.get(h[:9]) or table.get(h[:7]) or table.get(h[:6]) or ""
    return re.sub(r"[ ,.]+(co|inc|ltd|llc|corp|corporation|limited|gmbh|company|international|technologies|technology)\b\.?", "", n, flags=re.I).strip(" ,.")


def nearby_wifi():
    """Boards on their own Wi-Fi instead of yours."""
    out = {}
    for n in run("nmcli", "-t", "-f", "SSID", "dev", "wifi", "list", "--rescan", "no").splitlines():
        n = n.replace("\\:", ":"); kind = next((k for rx, k in SSIDS if rx.match(n)), "")
        if kind: out[n] = {"ssid": n, "kind": kind}
    return sorted(out.values(), key=lambda x: x["ssid"])


# ------------------------------------------------------------------ the finder
class Finder:
    def __init__(self):
        self.lock, self.busy = threading.RLock(), threading.Lock()
        self.found, self.heard, self.others, self.wifi, self.names = {}, {}, [], [], {}
        self.nets, self.at, self.step, self.viewed, self.makers = [], 0, "", 0, None
        for f in (self.listen, self.watch): threading.Thread(target=f, daemon=True).start()

    def listen(self):
        while True:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s.bind(("255.255.255.255", BEACON))                       # broadcasts only: anything meant for this Pi's own Shelf still reaches it
                while True: self.hello(*s.recvfrom(2048))
            except OSError: time.sleep(10)
            finally: s.close()

    def hello(self, data, frm):
        try:
            d = json.loads(data.decode("utf-8", "replace")); ip = frm[0]
            if d.get("type") != "shelf-presence" or not private(ip): return
            hid, name, port = str(d["id"])[:64], str(d.get("name", ""))[:60], int(d.get("httpPort") or 8080)
        except (ValueError, TypeError, KeyError, AttributeError): return
        if not hid or not 0 < port < 65536: return
        with self.lock:
            now = time.time()
            if ip not in self.heard and len(self.heard) > 300: self.heard = {k: v for k, v in self.heard.items() if any(now - h["at"] < 60 for h in v.values())}
            if len(self.heard) > 300: return
            mine = self.heard.setdefault(ip, {})
            if hid in mine or len(mine) < 8: mine[hid] = {"id": hid, "name": name, "port": port, "at": now}

    def hellos(self, ip):
        with self.lock: return {k: h for k, h in self.heard.get(ip, {}).items() if time.time() - h["at"] < 20}

    def check(self, ip, ports):
        me = ip in [i for i, _ in self.nets]; h = self.hellos(ip)
        items = identify(ip, ports, h, me) if ports or h or me else []
        with self.lock:
            for x in items: x["here"] = me
            if items: self.found[ip] = items
            else:                                                         # it was here; say so instead of dropping it
                for x in self.found.get(ip, []): x["state"] = "gone"

    def scan(self, full=True):
        if not self.busy.acquire(blocking=False): return
        try:
            self.nets = my_nets(); mine = [i for i, _ in self.nets]
            if full: self.step = "ours"
            with self.lock: known = list(self.found) + [ip for ip in self.heard if self.hellos(ip)]
            ips = [f"{b}.{n}" for b in dict.fromkeys(i.rsplit(".", 1)[0] for i in mine) for n in range(1, 255)] if full else []
            ips = [i for i in dict.fromkeys(ips + known) if i not in mine]
            up = sweep(ips, PORTS)
            for ip in known:                                              # a Shelf can be on any port; it says which
                more = {h["port"] for h in self.hellos(ip).values()} - set(PORTS)
                if more: up.setdefault(ip, set()).update(sweep([ip], more).get(ip, set()))
            for ip in mine: up[ip] = sweep(["127.0.0.1"], set(PORTS) | {h["port"] for h in self.hellos(ip).values()}).get("127.0.0.1", set())
            with ThreadPoolExecutor(16) as ex: list(ex.map(lambda ip: self.check(ip, up.get(ip, set())), [i for i in dict.fromkeys(known + list(up)) if up.get(i) or i in known or i in mine]))
            for ip in [i for i in list(self.heard) if i not in self.found and self.hellos(i)]:       # said hello while we were busy
                self.check(ip, sweep([ip], set(PORTS) | {h["port"] for h in self.hellos(ip).values()}).get(ip, set()))
            if full:
                self.wifi = nearby_wifi(); self.at = time.time(); self.step = "rest"
                self.rest(set(up), mine)
        finally:
            self.step = ""; self.busy.release()

    def rest(self, up, mine):
        """The knocking made this Pi learn every neighbour's hardware address. Old entries sort themselves out in a few seconds."""
        time.sleep(6.5); macs = {}
        try:
            for n in json.loads(run("ip", "-j", "-4", "neigh") or "[]"):
                if n.get("lladdr") and not {"FAILED", "INCOMPLETE"} & set(n.get("state", [])) and any(n["dst"].rsplit(".", 1)[0] == i.rsplit(".", 1)[0] and n.get("dev") == d for i, d in self.nets): macs[n["dst"]] = n["lladdr"]
        except (ValueError, KeyError): pass
        if self.makers is None: self.makers = makers()
        gw = router()

        def one(ip):
            old = self.names.get(ip, ("", ""))
            name = (gw and gw not in mine and ask_name(ip, gw, 53)) or ask_name(ip, ip, 5353) or ask_windows(ip) or (old[1] if old[0] == macs.get(ip) else "")
            if name.replace(".", "-").startswith(ip.replace(".", "-")): name = ""
            self.names[ip] = (macs.get(ip, ""), name)
            return {"ip": ip, "mac": macs.get(ip, ""), "name": re.sub(r"\.(local|lan|home|localdomain|home\.arpa|attlocal\.net|hsd1\..*)\.?$", "", name.rstrip("."), flags=re.I)[:60], "maker": maker(macs[ip], self.makers) if ip in macs else "", "router": ip == gw}
        with ThreadPoolExecutor(32) as ex: self.others = list(ex.map(one, sorted((set(macs) | up) - set(mine), key=num)))

    def watch(self):
        """Keeps going only while somebody is looking."""
        while True:
            time.sleep(2)
            if time.time() - self.viewed > 25: continue
            if time.time() - self.at > 120: self.scan()
            else: time.sleep(8); self.scan(full=False)

    def state(self, phone):
        self.viewed = time.time()
        with self.lock: rows = [dict(x) for v in self.found.values() for x in v]
        out, by = [], {}
        for x in sorted(rows, key=lambda x: (x["state"] == "gone", not x["here"], num(x["ip"]))):
            key = x["kind"], x["id"] or x["name"]                         # one machine on Wi-Fi and a cable: one entry
            if key[1] and (x["id"] or x["here"]) and key in by:
                if x["state"] != "gone": by[key].setdefault("also", []).append(x["ip"])
                continue
            by[key] = x; out.append(x)
            x["url"] = f"http://{x['ip']}{'' if x['port'] == 80 else ':%d' % x['port']}/" if x["port"] and x["state"] not in ("gone", "limited") else ""
        out.sort(key=lambda x: (x["state"] == "gone", ORDER.index(x["kind"]), num(x["ip"])))
        ours = {x["ip"] for x in rows if x["state"] != "gone"}
        return {"items": out, "others": [dict(o, phone=o["ip"] == phone) for o in self.others if o["ip"] not in ours], "wifi": self.wifi, "step": self.step, "at": self.at,
                "pi": socket.gethostname(), "nets": list(dict.fromkeys(i.rsplit(".", 1)[0] + ".x" for i, _ in self.nets))}


def num(ip): return tuple(int(p) for p in ip.split("."))


def publish():
    """Answers to tidy-finder.local. If another Pi already does, this one waits its turn."""
    p, at = None, ""
    while True:
        nets = my_nets(); ip = nets[0][0] if nets else ""
        if p and (p.poll() is not None or ip != at):
            if p.poll() is None: p.terminate()
            p.wait(); p = None
        if not p and ip:
            try: p, at = subprocess.Popen(["avahi-publish", "-a", "-R", NAME, ip], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL), ip
            except OSError: return
        time.sleep(20)


# ------------------------------------------------------------------ the page
class H(BaseHTTPRequestHandler):
    finder = None
    timeout = 15
    def log_message(self, *a): pass

    def send(self, code, body, kind="application/json"):
        b = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        for k, v in (("Content-Type", kind), ("Content-Length", str(len(b))), ("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"),
                     ("X-Frame-Options", "DENY"), ("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'")): self.send_header(k, v)
        self.end_headers(); self.wfile.write(b)

    def welcome(self):
        """Home network only, and only by this Pi's own names, so a web page somewhere else can't read it."""
        h = re.sub(r":\d+$", "", self.headers.get("Host", "")).lower().rstrip(".")
        ip = self.client_address[0]
        return (private(ip) or ip.startswith("127.")) and (private(h) or h == "localhost" or h.endswith(".local") or h.split(".")[0] == socket.gethostname().lower())

    def do_GET(self):
        if not self.welcome(): return self.send(403, "{}")
        path = self.path.split("?")[0]
        if path == "/": return self.send(200, (HERE / "finder.html").read_bytes(), "text/html; charset=utf-8")
        if path == "/state": return self.send(200, json.dumps(self.finder.state(self.client_address[0])))
        if path == "/about": return self.send(200, json.dumps(about()))
        if path == "/icon.png":
            for f in (HERE / "icon.png", Path("/usr/share/tidyos/logo.png")):
                if f.exists(): return self.send(200, f.read_bytes(), "image/png")
        self.send(404, "{}")

    def do_POST(self):
        if not self.welcome() or self.headers.get("X-Finder") != "1": return self.send(403, "{}")
        if self.path != "/scan": return self.send(404, "{}")
        if not self.finder.step and time.time() - self.finder.at > 5: self.finder.at = 0; self.finder.viewed = time.time()     # the watcher starts it
        self.send(200, "{}")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    def server_bind(self):                                                # (the usual one looks its own name up, which can take many seconds)
        socketserver.TCPServer.server_bind(self); self.server_name, self.server_port = NAME, PORT


def main():
    H.finder = Finder(); srv = Server(("", PORT), H)
    if "--no-name" not in sys.argv: threading.Thread(target=publish, daemon=True).start()
    print(f"Tidy Finder: http://{NAME}:{PORT}/", flush=True)
    try: srv.serve_forever()
    except KeyboardInterrupt: pass


if __name__ == "__main__": main()
