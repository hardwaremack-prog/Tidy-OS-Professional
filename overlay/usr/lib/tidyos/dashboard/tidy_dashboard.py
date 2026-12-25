#!/usr/bin/env python3
"""Tidy Dashboard: the panel on the right of the Tidy OS desktop.
Three styles, picked from the drop-down: TidyOS, TidyOS Pro (both as on the ESP32 boards) and Computer Professional.
It sits on the desktop, under your windows. Settings: ~/.config/tidyos/dashboard.json"""
import base64, datetime, getpass, glob, json, math, os, random, re, shutil, signal, socket, subprocess, sys, threading, time
import urllib.error, urllib.request, zlib, xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo
import cairo, gi
gi.require_version("Gtk", "3.0"); gi.require_version("Gdk", "3.0"); gi.require_version("PangoCairo", "1.0")
from gi.repository import Gdk, Gio, GLib, Gtk, Pango, PangoCairo
try:
    gi.require_version("GtkLayerShell", "0.1"); from gi.repository import GtkLayerShell as Layer
except (ValueError, ImportError): Layer = None

STYLES = [("tidyos", "TidyOS"), ("pro", "TidyOS Pro"), ("computer", "Computer Professional")]
W = 400                                       # everything is drawn 400 wide, then scaled to the screen
CFG = os.path.expanduser("~/.config/tidyos/dashboard.json")
HOME = os.path.expanduser("~")
LIGHT = dict(bg="#ffffff", card="#ffffff", line="#c4ccd6", text="#000000", dim="#4a5564", accent="#0055aa", on="#ffffff", face="#b9bec6", red="#b00020", green="#007a33", cyan="#0083a3", amber="#e08a00", edge="#000000", track="#e3e8ee")
DARK = dict(bg="#0b1420", card="#122032", line="#23374f", text="#e4edf7", dim="#8ba2bb", accent="#4da3ff", on="#08121e", face="#33485f", red="#ff6b6b", green="#3ddc84", cyan="#35c9dd", amber="#ffb648", edge="#23374f", track="#1d3047")
MAP = zlib.decompress(base64.b64decode("eNqtk79v1DAUx5/j6AKiIpUAqUPBN7LRkQFdIv4Nht5/AOMNqDGqVHVAiP8A/gQGBraGiQUBA0NHb0XqUCNdIUPOj/dsx017C0JYyt3LJ++Xv88G+Nf1YInOAGQJyOorIhSazNYDceNdicjvJuuCS/seKiRjAtUP0KBreP7UVo5IfhfxdwcS8fuThSLD3TlFXpYeN1NtLVeVBwj0nG8r0KoJACkK2/kEYBaI+wDzBs0e5Z2FIN2SO3ZUKbsdXKTOoURH/V1XMQu5F5wJRMzre0Zc1pcI2Sv6w3OfRwcfS/zUMOnrQEic4uCX34IOUSRLmb3hoOkFAcs18ZYXqOECheX9YO7JLotT9l4L7Un1kQniWSLlC8a4+hkbhDAFIk6FBqmhQ5/eYXli4ryOt9jHueLTtzjChWAfXBTChCi46aPQSGHb6HTfk9cSntUBiAZAsQIinYVGQ3lEROtELDsZEAcDYclKVuBVIksmGsSXlwOht5L39Hi/HUhLQyJjKswVkr2N1RqKkl6JazEPH7oCN8naiER5skPWXtwG1ykck8aMSD/ladpIenrp5xzaRUJfZOcnHonio3CZUD5h1whXkfsDSUpBrKVGly3cskcXYJr7rrdHPmGvD0dkc42EtbNGtuA/LX0VhM5J9c+D8hP+yZEPax/IPX5HPOEzTqLk4I54ZHEZvkwkXDEAmi59dIcbzYg03icBTDc2rQ7/Yv0B7Y6suA=="))
AFFIRM = """I can do hard things, one step at a time.
Today I choose patience with myself and others.
Small progress is still progress.
I am allowed to rest and start again.
My curiosity makes the world bigger.
I build things that help the people I love.
Mistakes are how I learn.
I have handled tough days before. I can handle this one.
I bring something good to every room I walk into.
I am proud of how far I have come.
Kindness costs nothing and changes everything.
I focus on what I can control.
Every problem is a puzzle waiting for me.
I am becoming the person I want to be.
Good things are on their way to me.
I listen, I learn, and I grow.
Today is a fresh start.
I make time for what matters most.
My work has value, and so do I.
I can ask for help - that is strength too.
I keep my promises to myself.
A calm mind finds the answer.
I celebrate the wins, big and small.
I am grateful for the people around me.
Done is better than perfect.
I am creative, capable and resourceful.
I choose to see what is going right.
Each day I get a little better.
I can fix it, build it, or figure it out.
My best is enough.
I welcome new ideas.
I take care of my body and my mind.
I am patient with things that take time.
I share what I know.
Today I will make someone smile.
I trust myself to make good choices.""".split("\n")
CITIES = [("Moscow", "Europe/Moscow", 55.76, 37.62), ("Los Angeles", "America/Los_Angeles", 34.05, -118.24), ("Tokyo", "Asia/Tokyo", 35.68, 139.69)]
PORTS = [(22, "SSH", 0), (5900, "VNC", 0), (8080, "The Shelf", 1), (8465, "Tidy Finder", 1), (8480, "TidyOS Pro", 1), (631, "Printing", 0)]


def load():
    try:
        with open(CFG) as f: d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError): return {}


def save(d):
    try:
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        with open(CFG + ".new", "w") as f: json.dump(d, f, indent=1)
        os.replace(CFG + ".new", CFG)
    except OSError as e: print("couldn't save settings:", e, file=sys.stderr)


def read(p, d=""):
    try:
        with open(p, errors="replace") as f: return f.read()
    except OSError: return d


def run(*a, t=5):
    try: return subprocess.run(a, capture_output=True, text=True, timeout=t).stdout
    except (OSError, subprocess.SubprocessError): return ""


def size(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or u == "TB": return f"{n:.0f} {u}" if u in "BKBMB" or n >= 100 else f"{n:.1f} {u}"
        n /= 1000


def span(s):
    d, h, m = int(s // 86400), int(s // 3600 % 24), int(s // 60 % 60)
    return f"{d}d {h}h" if d else f"{h}h {m}m" if h else f"{m}m"


def clock(t, sec=False): return f"{t.hour % 12 or 12}:{t.minute:02d}{f':{t.second:02d}' if sec else ''} {'AM' if t.hour < 12 else 'PM'}"


# ---------------------------------------------------------------- things looked up on the internet (same places the boards use)
def get(url, limit=3_000_000):
    r = urllib.request.Request(url, headers={"User-Agent": "TidyDashboard/1.0 (github.com/hardwaremack-prog/Tidy-OS-Professional)", "Accept": "*/*"})
    with urllib.request.urlopen(r, timeout=12) as f: return f.read(limit)


def refr(t, rh, p):                           # how much the air bends radio (N units)
    if None in (t, rh, p): return None
    k, es = t + 273.15, 6.112 * math.exp(17.67 * t / (t + 243.5)); return 77.6 / k * (p + 4810 * (rh / 100 * es) / k)


class Online:
    def __init__(s, app):
        s.app = app; s.geo_ = None; s.geo_at = 0; s.d = {}; s.next = {}; s.fails = {}
        s.jobs = [("weather", 600, ("tidyos", "pro")), ("cities", 900, ("tidyos",)), ("field", 600, ("pro",)), ("alerts", 600, ("pro",)), ("space", 1800, ("pro",)), ("news", 900, ("tidyos", "pro")), ("stocks", 300, ("tidyos", "pro"))]
        threading.Thread(target=s.loop, daemon=True).start()

    def loop(s):
        while True:
            for n, every, styles in s.jobs:
                if s.app.style not in styles or time.time() < s.next.get(n, 0) or not s.app.seen(): continue
                try: s.d[n] = getattr(s, n)(); s.fails[n] = 0; s.next[n] = time.time() + every
                except Exception as e:            # no internet, or an odd answer: keep what there is and try again
                    s.fails[n] = s.fails.get(n, 0) + 1; s.next[n] = time.time() + min(600, 20 * 2 ** s.fails[n]); print(f"{n}: {e!r}", file=sys.stderr)
                GLib.idle_add(s.app.redraw)
            time.sleep(1)

    def geo(s):
        if s.geo_ and time.time() - s.geo_at < 6 * 3600: return s.geo_
        for u in ("https://ipwho.is/", "https://ipapi.co/json/"):
            try:
                j = json.loads(get(u))
                if j.get("latitude") is not None: s.geo_, s.geo_at = (float(j["latitude"]), float(j["longitude"]), j.get("city") or ""), time.time(); return s.geo_
            except Exception: pass
        if s.geo_: return s.geo_
        raise OSError("couldn't look up the location")

    @staticmethod
    def three(t, v, biggest=False):               # the last 4 days, a point every 3 hours, newest last
        now = time.time(); p = [b for a, b in zip(t, v) if a <= now][-97:]; out = []
        for i in range(len(p) - 1, -1, -3):
            g = [x for x in p[max(0, i - 2):i + 1] if x is not None] if biggest else None
            out.append((max(g) if g else None) if biggest else p[i])
        return out[::-1]

    def meteo(s, q):
        la, lo, _ = s.geo(); return json.loads(get(f"https://api.open-meteo.com/v1/forecast?latitude={la}&longitude={lo}&timeformat=unixtime&timezone=auto&{q}"))

    def weather(s):
        j = s.meteo("current=temperature_2m,weather_code&daily=temperature_2m_max,temperature_2m_min&hourly=temperature_2m&past_days=4&forecast_days=1&temperature_unit=fahrenheit"); c = j["current"]
        # the days run from 4 days ago to today, so today is the last one
        return dict(temp=round(c["temperature_2m"]), code=c["weather_code"], hi=round(j["daily"]["temperature_2m_max"][-1]), lo=round(j["daily"]["temperature_2m_min"][-1]), city=s.geo_[2], lat=s.geo_[0], lon=s.geo_[1], temps=[x for x in s.three(j["hourly"]["time"], j["hourly"]["temperature_2m"]) if x is not None])

    def cities(s):
        j = json.loads(get("https://api.open-meteo.com/v1/forecast?latitude=" + ",".join(str(c[2]) for c in CITIES) + "&longitude=" + ",".join(str(c[3]) for c in CITIES) + "&current=temperature_2m&temperature_unit=fahrenheit"))
        return [round(x["current"]["temperature_2m"]) for x in j]

    def field(s):
        j = s.meteo("hourly=wind_speed_10m,wind_gusts_10m,relative_humidity_2m,cape,weather_code,temperature_2m,surface_pressure,temperature_925hPa,relative_humidity_925hPa,geopotential_height_925hPa&current=wind_speed_10m,wind_gusts_10m,wind_direction_10m,relative_humidity_2m,dew_point_2m&wind_speed_unit=mph&past_days=4&forecast_days=1")
        h, c, t = j["hourly"], j["current"], j["hourly"]["time"]; duct = []
        for a in zip(h["temperature_2m"], h["relative_humidity_2m"], h["surface_pressure"], h["temperature_925hPa"], h["relative_humidity_925hPa"], h["geopotential_height_925hPa"]):
            lo, up = refr(*a[:3]), refr(a[3], a[4], 925); z = (a[5] or 0) - (j.get("elevation") or 0)
            duct.append(None if lo is None or up is None or z <= 50 else (up - lo) / z * 1000)
        return dict(wind=s.three(t, h["wind_speed_10m"]), gust=s.three(t, h["wind_gusts_10m"], True), hum=s.three(t, h["relative_humidity_2m"]), cape=s.three(t, h["cape"], True),
                    thun=[x is not None and x >= 95 for x in s.three(t, h["weather_code"], True)], duct=s.three(t, duct), now=(round(c["wind_speed_10m"]), round(c["wind_gusts_10m"]), c["wind_direction_10m"], round(c["relative_humidity_2m"]), round(c["dew_point_2m"] * 9 / 5 + 32)))

    def alerts(s):
        la, lo, _ = s.geo()
        try: j = json.loads(get(f"https://api.weather.gov/alerts/active?point={la:.4f},{lo:.4f}"))
        except urllib.error.HTTPError as e:
            if e.code in (400, 404): return None      # not in the US
            raise
        out = []
        for f in j.get("features", [])[:3]:
            p = f["properties"]; e = p.get("ends") or p.get("expires"); out.append(p.get("event", "Alert") + (" until " + datetime.datetime.fromisoformat(e).astimezone().strftime("%a %-I:%M %p") if e else ""))
        return out

    def space(s):
        o = dict(s.d.get("space") or {}); ok = 0
        def kp():
            a = json.loads(get("https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json")); v = []
            for r in a:
                try: v.append(float(r[1] if isinstance(r, list) else r["Kp"]))
                except (ValueError, TypeError, KeyError, IndexError): pass
            if v: o["kp"] = v[-32:]
        def sfi():
            a = [x for x in json.loads(get("https://services.swpc.noaa.gov/json/f107_cm_flux.json")) if x.get("flux") is not None]; o["sfi"] = round(float(max(a, key=lambda x: x["time_tag"])["flux"]))
        def xray():
            f = [x for x in json.loads(get("https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json")) if x.get("energy") == "0.1-0.8nm"][-1]["flux"]
            c, m = next(((c, m) for c, m in (("X", 1e-4), ("M", 1e-5), ("C", 1e-6), ("B", 1e-7)) if f >= m), ("A", 1e-8)); o["xray"] = f"{c}{f / m:.1f}"
        for f in (kp, sfi, xray):
            try: f(); ok += 1
            except Exception as e: print("space:", repr(e), file=sys.stderr)
        if not ok: raise OSError("NOAA not reachable")
        return o

    def news(s):
        for u in ("https://feeds.npr.org/1001/rss.xml", "https://feeds.bbci.co.uk/news/rss.xml"):
            try:
                t = [" ".join((i.findtext("title") or "").split())[:120] for i in ET.fromstring(get(u)).iter("item")][:6]
                if t: return t
            except Exception as e: err = e
        raise err

    def stocks(s):
        j = json.loads(get("https://quote.cnbc.com/quote-html-webservice/restQuote/symbolType/symbol?symbols=ANT%7CNVDA%7CAMD%7CAAPL%7CMSFT%7CGOOGL%7CAMZN%7CMETA%7CTSLA%7C.SPX%7C.DJI&requestMethod=itv&noform=1&partnerId=2&fund=1&exthrs=1&output=json"))
        a = [f"{ {'.SPX': 'S&P 500', '.DJI': 'Dow'}.get(x['symbol'], x['symbol'])} {x['last']} {x.get('change_pct') or ''}".strip() for x in j["FormattedQuoteResult"]["FormattedQuote"] if x.get("last")]
        if not a: raise ValueError("no prices")
        return a


def wx(c):
    if c in (0, 1, 2, 3): return ("Clear", "Mostly clear", "Partly cloudy", "Cloudy")[c]
    return next((n for a, b, n in ((45, 48, "Fog"), (51, 57, "Drizzle"), (61, 67, "Rain"), (71, 77, "Snow"), (80, 82, "Showers"), (85, 86, "Snow showers"), (95, 99, "Thunderstorms")) if a <= c <= b), "")


def sun(now):
    u = time.gmtime(now); h = u.tm_hour + u.tm_min / 60; return math.radians(-23.44 * math.cos(2 * math.pi / 365 * (u.tm_yday - 1 + h / 24 + 10))), math.radians(-15 * (h - 12))


def hf(sp, place):                            # the boards' rule of thumb, from solar flux, Kp and the sun's height here
    if not sp.get("sfi") or not sp.get("kp"): return None
    kp, f, now = sp["kp"][-1], sp["sfi"], time.time(); de, sl = sun(now)
    if place: la, lo = math.radians(place[0]), math.radians(place[1]); h = math.sin(la) * math.sin(de) + math.cos(la) * math.cos(de) * math.cos(lo - sl)
    else: hr = time.localtime(now).tm_hour; h = .5 if 7 <= hr < 17 else -.5 if hr >= 19 or hr < 5 else 0
    night, day = h < -.1, h > .1; q = lambda n: "Poor" if kp >= 5 else "Good" if f >= n + 30 else "Fair" if f >= n else "Poor"
    return [("160m", "Poor" if day or kp >= 4 else ("Good" if kp < 3 else "Fair") if night else "Fair"), ("80m", ("Poor" if kp >= 5 else "Local") if day else "Poor" if kp >= 5 else ("Good" if kp < 4 else "Fair") if night else "Fair"),
            ("40m", "Fair" if kp >= 5 else "Good"), ("20m", q(70)), ("15m", q(100)), ("10m", q(120))]


# ---------------------------------------------------------------- this computer
class Computer:
    def __init__(s, app):
        s.app = app; s.cpu = 0; s.cores = []; s.hist = []; s.down = []; s.up = []; s.rate = (0, 0); s.io = (0, 0); s.top = []; s.mem = {}; s.disks = []; s.ports = set(); s.ping = None; s.net = {}; s.failed = []; s.power = None; s.freq = 0; s.temp = None; s.fan = None
        s.last = s.lnet = s.lio = None; s.procs = {}; s.pt = 0; s.n = 0; s.wake = threading.Event()
        s.model = read("/proc/device-tree/model").strip("\0\n ") or read("/sys/devices/virtual/dmi/id/product_name").strip() or os.uname().machine
        s.os = next((l.split("=", 1)[1].strip().strip('"') for l in read("/etc/os-release").splitlines() if l.startswith("PRETTY_NAME=")), "Linux")
        threading.Thread(target=s.loop, daemon=True).start()

    def loop(s):
        while True:
            if s.app.seen():
                try:
                    s.fast()
                    if (s.n % 2 == 0 or not s.top) and s.app.style == "computer": s.top_()
                    if s.n % 5 == 0: s.slow()
                    s.n += 1
                except Exception as e: print("computer:", repr(e), file=sys.stderr)
                GLib.idle_add(s.app.tick_computer)
            s.wake.wait((2 if s.top else 1) if s.app.style == "computer" else 6); s.wake.clear()

    def fast(s):
        now = time.monotonic(); cur = [[int(x) for x in l.split()[1:9]] for l in read("/proc/stat").splitlines() if l.startswith("cpu")]
        if s.last and len(s.last) == len(cur):
            u = []
            for a, b in zip(s.last, cur): t = sum(b) - sum(a); idle = b[3] + b[4] - a[3] - a[4]; u.append(max(0, min(100, 100 * (t - idle) / t)) if t else 0)
            s.cpu, s.cores = u[0], u[1:]; s.hist = (s.hist + [s.cpu])[-90:]
        s.last = cur
        s.mem = {l.split(":")[0]: int(l.split()[1]) * 1024 for l in read("/proc/meminfo").splitlines()}
        f = [int(read(p, "0") or 0) for p in glob.glob("/sys/devices/system/cpu/cpu[0-9]*/cpufreq/scaling_cur_freq")]; s.freq = max(f, default=0) / 1000
        t = read("/sys/class/thermal/thermal_zone0/temp").strip(); s.temp = int(t) / 1000 if t.lstrip("-").isdigit() else None
        r = [int(x) for x in (read(p).strip() for p in glob.glob("/sys/class/hwmon/hwmon*/fan1_input")) if x.isdigit()]; s.fan = r[0] if r else None
        rx = tx = 0
        for l in read("/proc/net/dev").splitlines()[2:]:
            n, v = l.split(":"); v = v.split()
            if os.path.exists(f"/sys/class/net/{n.strip()}/device"): rx += int(v[0]); tx += int(v[8])
        if s.lnet: d = now - s.lnet[0] or 1; s.rate = (max(0, rx - s.lnet[1]) / d, max(0, tx - s.lnet[2]) / d); s.down = (s.down + [s.rate[0]])[-90:]; s.up = (s.up + [s.rate[1]])[-90:]
        s.lnet = (now, rx, tx); a = b = 0
        for l in read("/proc/diskstats").splitlines():
            v = l.split()
            if re.fullmatch(r"sd[a-z]+|nvme\d+n\d+|mmcblk\d+", v[2]): a += int(v[5]) * 512; b += int(v[9]) * 512
        if s.lio: d = now - s.lio[0] or 1; s.io = (max(0, a - s.lio[1]) / d, max(0, b - s.lio[2]) / d)
        s.lio = (now, a, b)

    def top_(s):
        now, new, out, hz, page, n = time.monotonic(), {}, [], os.sysconf("SC_CLK_TCK"), os.sysconf("SC_PAGE_SIZE"), os.cpu_count() or 1
        for p in os.listdir("/proc"):
            if not p.isdigit(): continue
            t = read(f"/proc/{p}/stat")
            if not t: continue
            a, b = t.index("("), t.rindex(")"); v = t[b + 2:].split(); c = int(v[11]) + int(v[12]); new[p] = c
            if p in s.procs and c >= s.procs[p]: out.append((100 * (c - s.procs[p]) / hz / max(.1, now - s.pt) / n, int(v[21]) * page, t[a + 1:b], int(p)))
        s.nproc = len(new); s.procs, s.pt = new, now; s.top = sorted(out, reverse=True)[:8]

    def slow(s):
        ds, seen = [], set()
        for l in read("/proc/mounts").splitlines():
            dev, at, fs, opt = l.split()[:4]; at = at.replace("\\040", " ")
            if (not dev.startswith("/dev/") and at != "/") or dev.startswith("/dev/loop") or (at != "/" and "ro" in opt.split(",")) or dev in seen or at.startswith("/boot"): continue
            try: v = os.statvfs(at)
            except OSError: continue
            if v.f_blocks: seen.add(dev); ds.append((at, (v.f_blocks - v.f_bfree) * v.f_frsize, (v.f_blocks - v.f_bfree + v.f_bavail) * v.f_frsize))
        s.disks = sorted(ds, key=lambda d: d[0] != "/")
        s.ports = {int(l.split()[1].rsplit(":", 1)[1], 16) for f in ("/proc/net/tcp", "/proc/net/tcp6") for l in read(f).splitlines()[1:] if l.split()[3] == "0A"}
        net, r = {}, [l.split() for l in read("/proc/net/route").splitlines()[1:]]; g = sorted((x for x in r if x[1] == "00000000"), key=lambda x: int(x[6]))
        if g:
            net["dev"] = g[0][0]; net["gw"] = socket.inet_ntoa(bytes.fromhex(g[0][2])[::-1])
            try:
                with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as k: k.connect((net["gw"], 9)); net["ip"] = k.getsockname()[0]      # (sends nothing)
            except OSError: pass
            if os.path.isdir(f"/sys/class/net/{g[0][0]}/wireless"):
                m = re.search(r"^\s*" + re.escape(g[0][0]) + r":\s+\S+\s+[\d.]+\s+(-?\d+)", read("/proc/net/wireless"), re.M); net["dbm"] = int(m[1]) if m else None
                m = re.search(r"SSID: (.+)", run("iw", "dev", g[0][0], "link")); net["ssid"] = m[1].strip() if m else ""
            else: v = read(f"/sys/class/net/{g[0][0]}/speed").strip(); net["speed"] = v if v.isdigit() else ""
        s.net = net
        if s.app.style == "computer":
            m = re.search(r"time=([\d.]+)", run("ping", "-n", "-c1", "-W2", "1.1.1.1")) if net else None; s.ping = float(m[1]) if m else None
            s.failed = [l.split()[0] for l in run("systemctl", "--failed", "--no-legend", "--plain").splitlines() if l.strip()]
            m = re.search(r"0x([0-9a-f]+)", run("vcgencmd", "get_throttled")); s.power = int(m[1], 16) if m else None


# ---------------------------------------------------------------- the Music button: songs and MIDI files from ~/Music, shuffled
class Music:
    KINDS = (".mp3", ".ogg", ".opus", ".flac", ".wav", ".m4a", ".mid", ".midi")
    def __init__(s, app): s.app = app; s.on = False; s.p = None; s.turn = 0
    def toggle(s):
        if s.on: s.stop(); s.app.note("Music", "Stopped"); return
        l = [os.path.join(d, f) for d, _, fs in os.walk(os.path.join(HOME, "Music")) for f in fs if f.lower().endswith(s.KINDS)]
        if not l: s.app.note("No songs yet", "Put some in Music"); return
        random.shuffle(l); s.on = True; s.turn += 1; threading.Thread(target=s.loop, args=(l, s.turn), daemon=True).start()
    def loop(s, l, turn):
        i = bad = 0
        while s.on and s.turn == turn and bad < 5:
            f = l[i % len(l)]; i += 1; t = time.monotonic()
            sf = next((p for p in ("/usr/share/sounds/sf2/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2") if os.path.exists(p)), "")
            c = ["fluidsynth", "-ni", "-q", "-a", "pulseaudio", "-g", "0.6", sf, f] if f.lower().endswith((".mid", ".midi")) else ["mpv", "--no-video", "--really-quiet", "--no-input-terminal", "--", f]
            GLib.idle_add(s.app.note, "Playing", os.path.splitext(os.path.basename(f))[0])
            try: s.p = p = subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); r = p.wait()
            except OSError: r = 1
            bad = bad + 1 if r > 0 and time.monotonic() - t < 2 else 0
        if s.turn == turn and s.on: s.on = False; GLib.idle_add(s.app.note, "Music", "Couldn't play these")
    def skip(s):
        if s.on and s.p: s.p.terminate()
        else: s.toggle()
    def stop(s):
        s.on = False
        if s.p and s.p.poll() is None: s.p.terminate()
    def volume(s, d):
        def go():
            if shutil.which("wpctl"):
                run("wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", f"5%{'+' if d > 0 else '-'}"); m = re.search(r"([\d.]+)", run("wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@")); v = f"{float(m[1]) * 100:.0f}%" if m else ""
            else: run("pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{'+' if d > 0 else '-'}5%"); m = re.search(r"(\d+)%", run("pactl", "get-sink-volume", "@DEFAULT_SINK@")); v = m[0] if m else ""
            GLib.idle_add(s.app.note, "Volume", v or "No sound output")
        threading.Thread(target=go, daemon=True).start()


# ---------------------------------------------------------------- drawing
def rgb(h): return tuple(int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))


class Pen:
    """A little drawing kit: x, y in the panel's own 400-wide units."""
    def __init__(s, cr, c): s.cr, s.c = cr, c
    def ink(s, k, a=1): s.cr.set_source_rgba(*rgb(s.c.get(k, k)), a)
    def box(s, x, y, w, h, k, a=1, r=0):
        s.ink(k, a)
        if r and w > 0:
            r = min(r, w / 2, h / 2); q = math.pi / 2; s.cr.new_sub_path(); s.cr.arc(x + w - r, y + r, r, -q, 0); s.cr.arc(x + w - r, y + h - r, r, 0, q); s.cr.arc(x + r, y + h - r, r, q, 2 * q); s.cr.arc(x + r, y + r, r, 2 * q, 3 * q); s.cr.close_path()
        else: s.cr.rectangle(x, y, max(0, w), h)
        s.cr.fill()
    def frame(s, x, y, w, h, k, dash=()): s.ink(k); s.cr.set_line_width(1); s.cr.set_dash(dash); s.cr.rectangle(x + .5, y + .5, w - 1, h - 1); s.cr.stroke(); s.cr.set_dash([])
    def line(s, x1, y1, x2, y2, k, w=1, dash=()): s.ink(k); s.cr.set_line_width(w); s.cr.set_dash(dash); s.cr.move_to(x1, y1); s.cr.line_to(x2, y2); s.cr.stroke(); s.cr.set_dash([])
    def layout(s, t, sz, bold, mono, w=None, wrap=False):
        l = PangoCairo.create_layout(s.cr); f = Pango.FontDescription("Liberation Mono, DejaVu Sans Mono, monospace" if mono else "Liberation Sans, Nunito Sans, DejaVu Sans, sans-serif"); f.set_absolute_size(sz * Pango.SCALE)
        if bold: f.set_weight(Pango.Weight.BOLD)
        l.set_font_description(f); l.set_text(t, -1)
        if w is not None:
            l.set_width(int(max(1, w) * Pango.SCALE))
            if wrap: l.set_wrap(Pango.WrapMode.WORD_CHAR)
            else: l.set_ellipsize(Pango.EllipsizeMode.END)
        return l
    def text(s, x, y, t, sz=12, k="text", bold=False, mono=False, w=None, right=False, mid=False, wrap=False):
        """y is the top of the line. Returns (width, height)."""
        l = s.layout(str(t), sz, bold, mono, w, wrap); tw, th = l.get_pixel_size()
        if right: l.set_width(-1) if w is None else None; x -= tw
        elif mid: x -= tw / 2
        s.ink(k); s.cr.move_to(x, y); PangoCairo.show_layout(s.cr, l); return tw, th
    def wide(s, t, sz=12, bold=False, mono=False): return s.layout(t, sz, bold, mono).get_pixel_size()[0]
    def bar(s, x, y, w, h, f, k, r=2): s.box(x, y, w, h, "track", r=r); s.box(x, y, max(0, min(1, f)) * w, h, k, r=r)
    def plot(s, x, y, w, h, v, lo, hi, k, fill=True, lw=1.6, n=None):
        n = n or len(v); hi = hi if hi > lo else lo + 1
        if n < 2: return
        o = n - len(v); X = lambda i: x + (i + o) * w / (n - 1); Y = lambda a: y + h - (min(hi, max(lo, a)) - lo) * h / (hi - lo); go = []
        for i, a in enumerate([*v, None]):
            if a is not None: go.append((X(i), Y(a))); continue
            if len(go) > 1:
                if fill: s.ink(k, .18); s.cr.move_to(go[0][0], y + h); [s.cr.line_to(*q) for q in go]; s.cr.line_to(go[-1][0], y + h); s.cr.fill()
                s.ink(k); s.cr.set_line_width(lw); s.cr.set_line_join(cairo.LINE_JOIN_ROUND); s.cr.move_to(*go[0]); [s.cr.line_to(*q) for q in go[1:]]; s.cr.stroke()
            go = []


class Ticker:
    def __init__(s, name, key): s.name, s.key, s.off, s.surf, s.src, s.w = name, key, 0, None, None, 0
    def draw(s, p, x, y, w, items, back, scale):
        tw = p.wide("STOCKS >", 11, True) + 10; tag = f"{s.name} >" if back else f"< {s.name}"
        if s.src != (items, scale):
            t = "".join(i + "   |   " for i in items); s.w = p.wide(t, 12.5)
            s.surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, min(32000, int(s.w * scale) + 2), int(20 * scale)); c = cairo.Context(s.surf); c.scale(scale, scale); Pen(c, p.c).text(0, 2, t, 12.5); s.src = (items, scale)
        p.cr.save(); p.cr.rectangle(x + tw + 6, y, w - tw - 6, 20); p.cr.clip(); o = x + tw + 6 - s.off % s.w
        while o < x + w: p.cr.save(); p.cr.translate(o, y); p.cr.scale(1 / scale, 1 / scale); p.cr.set_source_surface(s.surf, 0, 0); p.cr.paint(); p.cr.restore(); o += s.w
        p.cr.restore(); p.box(x, y + 1, tw, 17, "accent", r=2); p.text(x + tw / 2, y + 3, tag, 11, "on", True, mid=True); return x, y, tw, 20


class Face:
    """What each style shows. Every part is (name, least height, share of spare room, importance, what draws it); parts that don't fit are left out, least important first."""
    def __init__(s, app): s.a = app; s.hits = []; s.rects = {}; s.map = None; s.tick = {"news": Ticker("NEWS", "news"), "stocks": Ticker("STOCKS", "stocks")}; s.hover = None; s.graph = None

    def parts(s):
        o, st = s.a.online.d, s.a.style
        if st == "computer": return [("host", 74, 0, 9, s.host), ("cpu", 128, 3, 9, s.cpu), ("mem", 62, 0, 8, s.mem), ("disk", 24 + 28 * min(3, max(1, len(s.a.pc.disks))), 0, 7, s.disk), ("net", 112, 2, 8, s.net), ("procs", 118, .6, 5, s.procs), ("health", 82, 0, 6, s.health)]
        top = [("clock", 62, 0, 9, s.clock), ("weather", 66, 1, 8, s.weather)]
        tick = [(k, 22, 0, 3 if k == "stocks" else 4, lambda *a, k=k: s.ticker(k, *a)) for k in ("news", "stocks") if o.get(k)]
        if st == "tidyos": return top + [("world", 90, 0, 6, s.world), ("affirm", 64 if s.a.aff == 1 else 24 + 20 * s.a.aff, 0, 5, s.affirm)] + tick + [("info", 82, 0, 5, s.info), ("map", W * 60 / 144, 0, 7, s.world_map)]
        return top + [("field", 116, 2, 8, s.field), ("sun", 60, 0, 7, s.sun), ("kp", 46, 1, 4, s.kp), ("alerts", 20, 0, 6, s.alerts), ("radio", 20, 0, 3, s.radio)] + tick[::-1] + [("map", W * 60 / 144, 0, 5, s.world_map)]

    def draw(s, cr, h, scale, clip):
        """clip: (top, bottom) of what needs drawing."""
        s.scale = scale; dark = s.a.style == "computer"; s.c = DARK if dark else LIGHT; p = Pen(cr, s.c); gap, ps = (8 if dark else 7), s.parts(); full = clip[0] <= 0 and clip[1] >= h - 1
        while len(ps) > 2 and sum(q[1] for q in ps) + gap * len(ps) + 6 > h: ps.remove(min(ps, key=lambda q: q[3]))
        spare = max(0, h - 6 - sum(q[1] for q in ps) - gap * len(ps)); share = sum(q[2] for q in ps); p.box(0, clip[0], W, clip[1] - clip[0], "bg"); y = 6; s.hits = [] if full else s.hits; loose = 0
        if share: loose = max(0, spare - 9 * len(ps)) / len(ps) * .5; spare -= loose * len(ps)      # a tall screen: some goes between the parts
        s.rects = {}
        for n, m, f, _, fn in ps:
            ph = m + (spare * f / share if share else 0); s.rects[n] = (y, ph)
            if n == "map": y = h - ph - 1; s.rects[n] = (y, ph)
            if y < clip[1] and y + ph + gap > clip[0]:
                if dark: p.box(8, y, W - 16, ph, "card", r=6); fn(p, 18, y + 8, W - 36, ph - 14)
                else:
                    if y > 10 and n not in ("map", "stocks" if s.a.style == "tidyos" else "news", "radio"): p.line(10, y - 3.5, W - 10, y - 3.5, "line")
                    fn(p, 10, y, W - 20, ph)
            y += ph + gap + loose
    def hit(s, x, y, w, h, fn): s.hits = [q for q in s.hits if q[:4] != (x, y, w, h)] + [(x, y, w, h, fn)]

    # ---- TidyOS and TidyOS Pro
    def clock(s, p, x, y, w, h):
        t = datetime.datetime.now(); tw, _ = p.text(x, y - 1, clock(t), 29); p.text(x, y + 38, f"{t:%A}, {t:%B} {t.day}, {t.year}", 14.5); bx = x + w - 104
        a = [("Music", 44, s.a.music.toggle), ("\u2212", 20, lambda: s.a.music.volume(-1)), ("+", 20, lambda: s.a.music.volume(1)), ("N", 20, s.a.music.skip)]; g = min(9, (bx - x - tw - 104) / 5); cx = x + tw + g + max(0, (bx - x - tw - 104 - 5 * g) / 2)
        if g >= 1:
            for l, bw, f in a: on = l == "Music" and s.a.music.on; p.box(cx, y + 7, bw, 20, "accent" if on else "track", r=10); p.text(cx + bw / 2, y + 10, l, 12, "on" if on else "text", mid=True); s.hit(cx - 1, y + 3, bw + 2, 28, f); cx += bw + g
        p.frame(bx, y + 1, 104, 34, "text", [3, 3]); n = s.a.msg if time.monotonic() < s.a.msg_till else ("Drop files here", "to keep in Incoming"); live = n is s.a.msg
        p.text(bx + 6, y + 4, n[0], 10.5, "accent" if live else "text", bold=live, w=94); p.text(bx + 6, y + 18, n[1], 10.5, w=94); s.hit(bx, y, 104, 36, s.a.open_incoming)

    def weather(s, p, x, y, w, h):
        d = s.a.online.d.get("weather"); s.graph = None
        if not d: p.text(x, y + 6, "Weather: looking it up..." if not s.a.online.fails.get("weather") else "Weather: not reachable", 15); p.text(x, y + 30, "Weather, prices and headlines need the internet.", 12, "dim"); return
        big = 23 if h < 96 else 36; tw, _ = p.text(x, y + 2, f"{d['temp']}°F", big); lw = w * .47
        if h < 96: p.text(x + tw + 8, y + 9, wx(d["code"]), 14, w=lw - tw - 8); yy = y + 36
        else: p.text(x, y + 46, wx(d["code"]), 16, w=lw); yy = y + 69
        p.text(x, yy, f"High {d['hi']}°  Low {d['lo']}°", 12.5); p.text(x, yy + 15, d["city"], 12.5, "dim", w=lw)
        v = d["temps"]
        if len(v) < 2: return
        gx, gw, gh = x + w * .5, w * .5, h - 18; lo, hi = min(v), max(v)
        if lo < 45 and hi > 20: lo, hi = min(lo, 30), max(hi, 34)
        if hi - lo < 6: lo, hi = lo - 3, hi + 3
        lo -= 1; hi += 1; p.frame(gx, y + 2, gw, gh, "dim"); s.days(p, gx, y + 2, gw, gh, len(v), True)
        if lo <= 32 <= hi: fy = y + 2 + gh - (32 - lo) * gh / (hi - lo); p.line(gx + 1, fy, gx + gw - 1, fy, "red"); p.text(gx + 3, fy - 13, "32°", 10, "red")
        p.plot(gx, y + 2, gw, gh, v, lo, hi, "accent", False, 2); s.graph = (gx, y + 2, gw, gh, v)
        if s.hover is not None:
            i = max(0, min(len(v) - 1, round((s.hover - gx) / gw * (len(v) - 1)))); px = gx + i * gw / (len(v) - 1); py = y + 2 + gh - (v[i] - lo) * gh / (hi - lo); p.line(px, y + 3, px, y + gh, "text", 1, [2, 2]); p.box(px - 3, py - 3, 6, 6, "text", r=3)
            q = datetime.datetime.fromtimestamp(time.time() // 3600 * 3600 - (len(v) - 1 - i) * 10800); t = f"{q:%a} {q.hour % 12 or 12}{'am' if q.hour < 12 else 'pm'} {v[i]:.0f}°"; tw = p.wide(t, 11) + 8; lx = max(gx + 2, min(px - tw / 2, gx + gw - tw - 2)); p.box(lx, y + 4, tw, 16, "bg"); p.frame(lx, y + 4, tw, 16, "text"); p.text(lx + 4, y + 5, t, 11)

    def days(s, p, x, y, w, h, n, names=False):          # midnights; the newest point is this hour
        now = time.time() // 3600 * 3600; t0 = now - (n - 1) * 10800; m = datetime.datetime.fromtimestamp(t0).replace(hour=0, minute=0); a = t0
        while a < now:
            m += datetime.timedelta(days=1); b = min(m.timestamp(), now); x1, x2 = (x + (q - t0) * w / (now - t0) for q in (a, b))
            if b < now: p.line(x2, y + 1, x2, y + h - 1, "line", 1, [2, 2])
            if names and x2 - x1 > 12: p.text((x1 + x2) / 2, y + h + 1, f"{datetime.datetime.fromtimestamp((a + b) / 2):%a}"[:2 if x2 - x1 < 26 else 3], 10.5, mid=True)
            a = b

    def world(s, p, x, y, w, h):
        p.text(x, y, "World Time:", 12, "accent"); t = s.a.online.d.get("cities"); step = (h - 18) / 3
        for i, (n, z, *_) in enumerate(CITIES):
            q = datetime.datetime.now(ZoneInfo(z)); yy = y + 18 + i * step; p.text(x, yy, n, 14.5); p.text(x + w - 50, yy, f"{clock(q)}  {q:%a}", 14.5, right=True)
            if t: p.text(x + w, yy, f"{t[i]}°", 14.5, right=True)

    def affirm(s, p, x, y, w, h):
        p.text(x, y + 1, "Daily affirmation:", 12, "accent"); p.box(x + w - 34, y, 34, 18, "track", r=3); p.text(x + w - 17, y + 2, ">>", 11, mid=True); s.hit(x + w - 40, y - 3, 46, 26, s.a.more); d = datetime.date.today().toordinal(); yy = y + 21
        for i in range(s.a.aff): yy += p.text(x, yy, AFFIRM[(d + i) % len(AFFIRM)], 16 if s.a.aff == 1 else 12.5, w=w, wrap=s.a.aff == 1)[1] + 4

    def ticker(s, k, p, x, y, w, h):
        s.hits = [q for q in s.hits if q[4] != (k,)]; r = s.tick[k].draw(p, x, y + 1, w, s.a.online.d[k], bool(s.a.cfg.get(k + "back")), s.scale); s.hit(*r, (k,))

    def info(s, p, x, y, w, h):
        c = s.a.pc; p.text(x, y, "System Info:", 12, "accent"); g = (h - 18) / 3; yy = y + 18; up = float((read("/proc/uptime") or "0").split()[0]); a, _ = p.text(x, yy, "UpTime:", 12.5, "accent"); p.text(x + a + 6, yy, f"{span(up)}    CPU {c.cpu:.0f}%" + (f"  {c.freq / 1000:.1f} GHz" if c.freq else "") + (f"    {c.temp:.0f}°C" if c.temp else ""), 12.5, w=w - a - 6); yy += g
        m = c.mem; hw = w / 2
        if m: s.gauge(p, x, yy, hw - 8, "RAM", m["MemTotal"] - m["MemAvailable"], m["MemTotal"])
        if c.disks: s.gauge(p, x + hw, yy, hw, "Disk", *c.disks[0][1:])
        yy += g; n = c.net; a, _ = p.text(x, yy, "Net", 12.5, "accent"); t = "Not connected" if not n else f"{n.get('ip', '')}   " + (f"{n.get('ssid', '')}  {n['dbm']} dBm " + ("strong" if n["dbm"] > -60 else "good" if n["dbm"] > -72 else "weak" if n["dbm"] > -82 else "poor") if n.get("dbm") else n["dev"]); p.text(x + a + 6, yy, t, 12.5, w=w - a - 6)
    def gauge(s, p, x, y, w, k, used, total): a, _ = p.text(x, y, k, 12.5, "accent"); f = used / total if total else 0; p.bar(x + a + 6, y + 3, 54, 9, f, "red" if f > .9 else "accent", 0); p.frame(x + a + 6, y + 3, 54, 9, "text"); p.text(x + a + 66, y, size(total - used) + " free", 12.5, w=w - a - 66)

    def world_map(s, p, x, y, w, h):
        now = int(time.time() // 60)
        if not s.map or s.map[0] != now:
            de, sl = sun(now * 60); sf = cairo.ImageSurface(cairo.FORMAT_RGB24, 144, 60); b, st = sf.get_data(), sf.get_stride(); sd, cd = math.sin(de), math.cos(de); col = [bytes((int(v[4:6], 16), int(v[2:4], 16), int(v[0:2], 16), 0)) for v in ("0055aa", "ffffff", "10151c", "aab0b8")]; cx = [cd * math.cos(math.radians(-180 + (i + .5) * 2.5) - sl) for i in range(144)]
            for r in range(4, 64):
                la = math.radians(90 - (r + .5) * 2.5); a, c = math.sin(la) * sd, math.cos(la)
                for i in range(144): e = a + c * cx[i]; day = e > .05 or (e > -.1 and (i + r) & 1); o = (r - 4) * st + i * 4; b[o:o + 4] = col[2 * bool(MAP[r * 18 + (i >> 3)] & (128 >> (i & 7))) + bool(day)]
            sf.mark_dirty(); s.map = (now, sf)
        k = W / 144; p.cr.save(); p.cr.rectangle(0, y, W, h); p.cr.clip(); p.cr.translate(0, y); p.cr.scale(k, k); p.cr.set_source_surface(s.map[1], 0, 0); p.cr.get_source().set_filter(cairo.FILTER_NEAREST); p.cr.paint(); p.cr.restore(); p.line(0, y - .5, W, y - .5, "text"); g = s.a.online.geo_
        if g:
            px, py = (g[1] + 180) / 360 * W, y + ((90 - g[0]) / 2.5 - 4) * k; p.box(px - 8, py - 8, 16, 16, "bg", r=8); p.box(px - 6, py - 6, 12, 12, "text", r=6); p.box(px - 4, py - 4, 8, 8, "bg", r=4); p.box(px - 2, py - 2, 4, 4, "red", r=2)

    # ---- TidyOS Pro: field conditions
    def field(s, p, x, y, w, h):
        d = s.a.online.d.get("field") or {}; cw = (w - 12) / 2; gh = h / 2 - 22; x2 = x + cw + 12; none = lambda v: [q for q in v if q is not None]; n = d.get("now")
        def mini(gx, gy, v, lo, hi, k, bars=False, refs=(), frame=True):
            if frame: p.frame(gx, gy, cw, gh, "dim"); s.days(p, gx, gy, cw, gh, len(v) or 33)
            for r, rk in refs:
                if lo < r < hi: ry = gy + gh - (r - lo) * gh / (hi - lo); p.line(gx + 1, ry, gx + cw - 1, ry, rk, 1, [3, 2])
            if bars:
                for i, q in enumerate(v):
                    if q: bh = min(1, (q - lo) / (hi - lo)) * (gh - 2); p.box(gx + 1 + i * (cw - 2) / len(v), gy + gh - 1 - bh, (cw - 2) / len(v) - .7, bh, k)
            else: p.plot(gx + 1, gy + 1, cw - 2, gh - 2, v, lo, hi, k, False, 1.8)
        p.text(x, y, f"Wind {n[0]} mph {'N NE E SE S SW W NW'.split()[int((n[2] + 22.5) // 45) % 8]}, gust {n[1]}" if n else "Wind (mph)", 12, w=cw); p.text(x2, y, f"Humidity {n[3]}%  dew {n[4]}°" if n else "Humidity (%)", 12, w=cw)
        wind, gust, hum, cape, duct = (d.get(k, []) for k in ("wind", "gust", "hum", "cape", "duct")); top = max([15, *none(gust), *none(wind)]) + 2; mini(x, y + 16, gust, 0, top, "face", True); mini(x, y + 16, wind, 0, top, "accent", frame=False); mini(x2, y + 16, hum, 0, 100, "cyan"); yy = y + h / 2 + 1
        th = d.get("thun", []); cm = max([0, *none(cape)]); k = sum(bool(a) and not b for a, b in zip(th, [False, *th])); p.text(x, yy, "Storms" if not d else f"Storms: {k} thunder spell{'s' * (k > 1)}" if k else "Storms: unstable air" if cm >= 1000 else "Storms: none in 4 days", 12, w=cw); q = next((v for v in reversed(duct) if v is not None), None)
        p.text(x2, yy, "Tropo ducting" if q is None else f"Tropo: {'DUCTING' if q <= -157 else 'enhanced' if q <= -79 else 'sub-refractive' if q >= 0 else 'normal'} {q:.0f}", 12, w=cw); mini(x, yy + 16, cape, 0, max(1000, cm), "amber", True)
        for i, a in enumerate(th):
            if a: p.box(x + 1 + i * (cw - 2) / len(th), yy + 17, max(2, (cw - 2) / len(th) - .7), 6, "red")
        lo, hi = min([-180, *(v - 10 for v in none(duct))]), max([0, *(v + 10 for v in none(duct))]); mini(x2, yy + 16, duct, lo, hi, "accent", refs=((-157, "red"), (-79, "green")))

    def sun(s, p, x, y, w, h):
        d = s.a.online.d.get("space") or {}; t = "   ".join(q for q in (f"SFI {d['sfi']}" if d.get("sfi") else "", f"Kp {d['kp'][-1]:.1f}" if d.get("kp") else "", f"X-ray {d['xray']}" if d.get("xray") else "") if q); p.text(x, y, "Sun: " + (t or "looking it up..." if not s.a.online.fails.get("space") else t or "NOAA not reachable"), 12); b = hf(d, s.a.online.geo_)
        if not b: return
        g = w / 6
        for i, (n, r) in enumerate(b):
            cx = x + i * g; p.text(cx + g / 2, y + 18, n, 12, mid=True)
            if r == "Good": p.box(cx + 2, y + 34, g - 4, 18, "green", r=2)
            p.text(cx + g / 2, y + 36, r, 12, "on" if r == "Good" else "red" if r == "Poor" else "text", r == "Good", mid=True)

    def kp(s, p, x, y, w, h):
        v = (s.a.online.d.get("space") or {}).get("kp", []); gh = h - 18; p.frame(x, y, w, gh, "dim")
        for i, q in enumerate(v): bh = min(9, q) / 9 * (gh - 2); p.box(x + 1 + i * (w - 2) / len(v), y + gh - 1 - bh, (w - 2) / len(v) - 1, bh, "red" if q >= 5 else "accent")
        p.line(x + 1, y + gh * 4 / 9, x + w - 1, y + gh * 4 / 9, "red", 1, [3, 2]); p.text(x, y + gh + 2, "Kp, last 4 days. Over the red line (5): storm, HF fades", 11, "dim", w=w)

    def alerts(s, p, x, y, w, h):
        o = s.a.online; a = o.d.get("alerts", 0)
        if a: p.text(x, y + 2, f"ALERT: {a[0]}" + (f"  (+{len(a) - 1})" if len(a) > 1 else ""), 12, "red", True, w=w)
        else: p.text(x, y + 2, "Alerts: none from the National Weather Service" if a == [] else "Alerts: the National Weather Service is US only" if a is None else "Alerts: not reachable" if o.fails.get("alerts") else "Alerts: looking them up...", 12, w=w)

    def radio(s, p, x, y, w, h): b = sorted(glob.glob("/dev/ttyACM*") + glob.glob("/dev/ttyUSB*")); p.text(x, y + 2, f"Radio: USB board on {', '.join(os.path.basename(q) for q in b)}" if b else "Radio: no USB board plugged in", 12, w=w)

    # ---- Computer Professional
    def head(s, p, x, y, w, t, r="", k="text"): p.text(x, y, t, 11, "accent", True); p.text(x + w, y - .5, r, 11.5, k, mono=True, right=True, w=w * .72) if r else None
    def host(s, p, x, y, w, h):
        t = datetime.datetime.now(); u = datetime.datetime.now(datetime.timezone.utc); up = float((read("/proc/uptime") or "0").split()[0]); tw, _ = p.text(x + w, y - 3, clock(t), 23, right=True); p.text(x + w, y + 25, f"{t:%a %b} {t.day}", 12, "dim", right=True); p.text(x + w, y + 41, f"{u:%H:%M} UTC", 12, "dim", mono=True, right=True)
        p.text(x, y - 1, socket.gethostname(), 18, bold=True, w=w - tw - 10); p.text(x, y + 25, s.a.pc.model.replace("Raspberry Pi", "Pi", 1), 12, "dim", w=w - 90); p.text(x, y + 41, f"{s.a.pc.os}  up {span(up)}", 12, "dim", w=w - 84)
    def cpu(s, p, x, y, w, h):
        c = s.a.pc; k = lambda v: "red" if v >= 90 else "amber" if v >= 70 else "green"; tk = "red" if c.temp and c.temp >= 80 else "amber" if c.temp and c.temp >= 70 else "text"
        s.head(p, x, y, w, "CPU", "  ".join(q for q in (f"{c.freq / 1000:.2f} GHz" if c.freq else "", f"fan {c.fan}" if c.fan is not None else "", f"load {os.getloadavg()[0]:.2f}") if q), "dim"); p.text(x, y + 15, f"{c.cpu:.0f}%", 28, k(c.cpu), True)
        if c.temp: p.text(x, y + 48, f"{c.temp:.0f}°C", 14, tk, mono=True)
        n = c.cores[:16]; cols = 2 if len(n) > 1 else 1; rows = max(1, math.ceil(len(n) / cols)); rh = min(15, 30 / max(1, rows) + (4 if rows <= 2 else 0)); by = y + h - rows * rh; gx = x + 78; gh = by - y - 24; p.box(gx, y + 17, w - 78, gh, "bg", r=3)
        for q in (.25, .5, .75): p.line(gx, y + 17 + gh * q, x + w, y + 17 + gh * q, "track")
        p.plot(gx, y + 19, w - 78, gh - 2, c.hist, 0, 100, "accent", n=90)
        for i, v in enumerate(n): cx, cy = x + (i % cols) * (w / 2 + 4), by + i // cols * rh; tiny = rh < 11; tiny or p.text(cx, cy - 1, i, 10, "dim", mono=True); o = 0 if tiny else 14; p.bar(cx + o, cy + 2, w / cols - 8 - o - (0 if tiny else 30), max(3, rh - 9), v / 100, k(v)); tiny or p.text(cx + w / 2 - 6, cy - 1, f"{v:.0f}%", 10, "dim", mono=True, right=True)
    def row(s, p, x, y, w, n, t, f): p.text(x, y, n, 11.5, w=w * .5); p.text(x + w, y, t, 11.5, "dim", mono=True, right=True); p.bar(x, y + 16, w, 5, f, "red" if f > .9 else "amber" if f > .75 else "accent")
    def mem(s, p, x, y, w, h):
        m = s.a.pc.mem; hw = (w - 16) / 2; s.head(p, x, y, w, "MEMORY")
        if not m: return
        a, b = m["MemTotal"] - m["MemAvailable"], m["MemTotal"]; c, d = m["SwapTotal"] - m["SwapFree"], m["SwapTotal"]; s.row(p, x, y + 17, hw, "RAM", f"{a / 1e9:.1f} / {b / 1e9:.1f} GB", a / b); s.row(p, x + hw + 16, y + 17, hw, "Swap", f"{c / 1e9:.1f} / {d / 1e9:.1f} GB" if d else "off", c / d if d else 0)
    def disk(s, p, x, y, w, h):
        c = s.a.pc; s.head(p, x, y, w, "STORAGE", f"R {size(c.io[0])}/s  W {size(c.io[1])}/s", "dim")
        for i, (at, a, b) in enumerate(c.disks[:3]): s.row(p, x, y + 16 + i * 28, w, "System  /" if at == "/" else os.path.basename(at) or at, f"{size(b - a)} free of {size(b)}", a / b)
    def net(s, p, x, y, w, h):
        c, n = s.a.pc, s.a.pc.net; s.head(p, x, y, w, "NETWORK", f"ping {c.ping:.0f} ms" if c.ping is not None else "no internet" if n else "", "green" if c.ping is not None and c.ping < 80 else "amber")
        t = "Not connected" if not n else f"{n.get('ip', '')}  {n['dev']}" + (f"  {n.get('ssid', '')} {n['dbm']} dBm" if n.get("dbm") else f"  {n['speed']} Mb/s" if n.get("speed") else ""); p.text(x, y + 15, t, 11.5, mono=True, w=w); top = max([10000, *c.down, *c.up]); gy, gh = y + 34, h - 52; p.box(x, gy, w, gh, "bg", r=3); p.plot(x, gy + 2, w, gh - 2, c.down, 0, top, "cyan", n=90); p.plot(x, gy + 2, w, gh - 2, c.up, 0, top, "amber", False, n=90)
        yy = y + h - 14; p.box(x, yy + 3, 8, 8, "cyan", r=2); a, _ = p.text(x + 13, yy, f"Down {size(c.rate[0])}/s", 11.5, mono=True); p.box(x + w / 2, yy + 3, 8, 8, "amber", r=2); p.text(x + w / 2 + 13, yy, f"Up {size(c.rate[1])}/s", 11.5, mono=True)
    def procs(s, p, x, y, w, h):
        s.head(p, x, y, w, "BUSIEST PROGRAMS"); p.text(x + w - 78, y, "CPU", 10.5, "dim", right=True); p.text(x + w, y, "MEMORY", 10.5, "dim", right=True)
        for i, (u, m, n, _) in enumerate(s.a.pc.top[:int((h - 14) // 18)]): yy = y + 17 + i * 18; p.text(x, yy, n, 12, w=w - 140); p.text(x + w - 78, yy, f"{u:.0f}%", 12, "text" if u >= 1 else "dim", mono=True, right=True); p.text(x + w, yy, size(m), 12, "dim", mono=True, right=True)
    def health(s, p, x, y, w, h):
        c = s.a.pc; f = c.power; bad = [t for b, t in ((0, "low power"), (1, "capped"), (2, "throttled"), (3, "hot")) if f and f >> b & 1]; was = f and not bad and f >> 16 & 15
        t, k = (", ".join(bad), "red") if bad else (f"{len(c.failed)} failed: {c.failed[0]}", "red") if c.failed else ("low power or heat since start-up", "amber") if was else ("all good", "green"); s.head(p, x, y, w, "HEALTH", t, k); g = w / 3
        for i, (port, n, web) in enumerate(PORTS):
            on = port in c.ports; cx, cy = x + i % 3 * g, y + 20 + i // 3 * 22; p.box(cx, cy + 3, 8, 8, "green" if on else "face", r=4); p.text(cx + 13, cy, n, 12, "text" if on else "dim", w=g - 14)
            if on and web: p.line(cx + 13, cy + 15, cx + 13 + min(g - 14, p.wide(n, 12)), cy + 15, "line"); s.hit(cx, cy - 3, g - 4, 21, lambda u=f"http://localhost:{port}/": s.a.open(u))


# ---------------------------------------------------------------- the window
class Dash(Gtk.Application):
    def __init__(s):
        super().__init__(application_id="io.github.hardwaremack_prog.TidyDashboard", flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        s.cfg = load(); s.style = s.cfg.get("style") if s.cfg.get("style") in dict(STYLES) else "tidyos"; s.win = None; s.drawn = 0; s.aff = 1; s.aff_day = None; s.msg = ("", ""); s.msg_till = 0; s.front = False; s.minute = None

    def do_command_line(s, c):
        a = c.get_arguments()[1:]; st = next((a[i + 1] for i, q in enumerate(a[:-1]) if q == "--style"), None)
        if "--start" in a and s.cfg.get("hidden") and not s.win: return 0       # closed with X: stays closed until opened from the menu
        fresh = not s.win
        if fresh: s.cfg.pop("hidden", None); s.build()
        if st in dict(STYLES): s.pick.set_active_id(st)
        elif not fresh and "--start" not in a: s.set_front(not s.front)
        save(s.cfg); return 0

    def seen(s): return time.monotonic() - s.drawn < 20
    def redraw(s): s.area.queue_draw(); return False
    def tick_computer(s):
        if s.style == "computer": s.area.queue_draw()
        elif "info" in s.face.rects: s.strip("info")
        return False
    def strip(s, k): y, h = s.face.rects[k]; s.area.queue_draw_area(0, int(y * s.scale), int(W * s.scale) + 1, int(h * s.scale) + 1)

    def build(s):
        s.music, s.face = Music(s), Face(s); s.drawn = time.monotonic(); s.online, s.pc = Online(s), Computer(s); w = s.win = Gtk.ApplicationWindow(application=s, title="Tidy Dashboard"); w.set_decorated(False); w.set_resizable(False); w.get_style_context().add_class("tidydash")
        s.layer = bool(Layer and Layer.is_supported())
        if s.layer:
            Layer.init_for_window(w); Layer.set_namespace(w, "tidy-dashboard"); Layer.set_layer(w, Layer.Layer.BOTTOM)
            for e in (Layer.Edge.TOP, Layer.Edge.RIGHT, Layer.Edge.BOTTOM): Layer.set_anchor(w, e, True); Layer.set_margin(w, e, 8)
        else: w.set_type_hint(Gdk.WindowTypeHint.DOCK); w.set_keep_below(True); w.set_accept_focus(False); w.stick()
        v = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); w.add(v); b = Gtk.Box(spacing=0); b.get_style_context().add_class("dashbar"); v.pack_start(b, False, False, 0)
        s.pick = Gtk.ComboBoxText(); s.pick.set_tooltip_text("Choose a dashboard")
        for i, n in STYLES: s.pick.append(i, n)
        s.pick.set_active_id(s.style); s.pick.connect("changed", s.changed); b.pack_start(s.pick, True, True, 0)
        for t, tip, f in (("\u21c4", "Next dashboard", s.next_style), ("\u2715", "Close (open it again from the Tidy menu)", s.close)): q = Gtk.Button(label=t); q.set_tooltip_text(tip); q.get_accessible().set_name(tip); q.connect("clicked", f); b.pack_start(q, False, False, 0)
        a = s.area = Gtk.DrawingArea(); a.add_events(Gdk.EventMask.BUTTON_PRESS_MASK | Gdk.EventMask.POINTER_MOTION_MASK | Gdk.EventMask.ENTER_NOTIFY_MASK | Gdk.EventMask.LEAVE_NOTIFY_MASK); a.connect("draw", s.draw); a.connect("button-press-event", s.press); a.connect("motion-notify-event", s.motion); a.connect("enter-notify-event", s.motion); a.connect("leave-notify-event", s.motion); v.pack_start(a, True, True, 0)
        a.drag_dest_set(Gtk.DestDefaults.ALL, [], Gdk.DragAction.COPY); a.drag_dest_add_uri_targets(); a.connect("drag-data-received", s.dropped); s.css = Gtk.CssProvider(); Gtk.StyleContext.add_provider_for_screen(Gdk.Screen.get_default(), s.css, Gtk.STYLE_PROVIDER_PRIORITY_USER)
        g = Gdk.Screen.get_default(); g.connect("size-changed", lambda *_: s.fit()); g.connect("monitors-changed", lambda *_: s.fit()); s.fit(); w.show_all(); GLib.timeout_add(66, s.glide); GLib.timeout_add(1000, s.second)

    def fit(s):
        d = Gdk.Display.get_default(); m = d.get_primary_monitor() or d.get_monitor(0)
        if not m: return
        g = m.get_geometry(); s.scale = min(max(.9, min(3, g.height / 1080 * 1.22)), g.width * .46 / W); s.win.set_size_request(int(W * s.scale), -1 if s.layer else g.height - 60)
        if not s.layer: s.win.move(g.x + g.width - int(W * s.scale) - 8, g.y + 48)
        s.paint_css(); s.redraw()

    def paint_css(s):
        c, z = (DARK if s.style == "computer" else LIGHT), s.scale; bar, fg = ("#122032", "#ffd84d") if s.style == "computer" else ("#0055aa", "#ffffff")
        s.css.load_from_data(f"""window.tidydash {{ background: {c['bg']}; border: 1px solid {c['edge']}; }}
.dashbar {{ background: {bar}; }}
.dashbar button, .dashbar combobox button {{ background: {bar}; background-image: none; color: {fg}; border: none; box-shadow: none; text-shadow: none; border-radius: 0; font-size: {13.5 * z:.0f}px; font-weight: bold; padding: {3 * z:.0f}px {10 * z:.0f}px; min-height: {22 * z:.0f}px; min-width: {12 * z:.0f}px; }}
.dashbar button *, .dashbar combobox arrow {{ color: {fg}; }}
.dashbar combobox {{ margin: {4 * z:.0f}px {2 * z:.0f}px {4 * z:.0f}px {6 * z:.0f}px; }}
.dashbar combobox button {{ background: {'#1d3047' if s.style == 'computer' else '#1a66b8'}; border-radius: 4px; padding: 0 {8 * z:.0f}px; min-height: {20 * z:.0f}px; }}
.dashbar button:hover {{ background: {'#23374f' if s.style == 'computer' else '#1a70cf'}; }}
.dashbar button:focus {{ outline: 1px dashed {fg}; outline-offset: -4px; }}
.dashbar combobox window menu {{ background: #ffffff; color: #12233a; padding: 4px 0; border: 1px solid #0055aa; }}
.dashbar combobox window menuitem {{ font-size: {13.5 * z:.0f}px; padding: {6 * z:.0f}px {10 * z:.0f}px; color: #12233a; }}
.dashbar combobox window menuitem:hover {{ background: #0055aa; color: #ffffff; }}
.dashbar combobox window menuitem:hover * {{ color: #ffffff; }}""".encode())

    def changed(s, c): s.style = s.cfg["style"] = c.get_active_id(); save(s.cfg); s.face.hover = None; s.pc.n = 0; s.pc.top = []; s.pc.wake.set(); s.paint_css(); s.redraw()
    def next_style(s, *_): k = [i for i, _ in STYLES]; s.pick.set_active_id(k[(k.index(s.style) + 1) % len(k)])
    def close(s, *_): s.cfg["hidden"] = True; save(s.cfg); s.music.stop(); s.quit()
    def set_front(s, on):
        s.front = on
        if s.layer: s.win.hide(); Layer.set_layer(s.win, Layer.Layer.TOP if on else Layer.Layer.BOTTOM); s.win.show()      # (hidden first: a covered window is never told to change)
        else: s.win.set_keep_below(not on); s.win.set_keep_above(on)

    def draw(s, a, cr):
        s.drawn = time.monotonic(); ok, r = Gdk.cairo_get_clip_rectangle(cr)
        if not ok: return True
        z = s.scale; h = a.get_allocated_height() / z; d = datetime.date.today()
        if s.aff_day != d: s.aff_day, s.aff = d, 1
        cr.scale(z, z); s.face.draw(cr, h, z, (max(0, r.y / z), min(h, (r.y + r.height) / z))); return True

    def second(s):
        now = time.localtime(); m = (now.tm_min, s.music.on, time.monotonic() < s.msg_till)
        if m != s.minute: s.minute = m; s.redraw()
        elif not s.seen(): s.redraw()                      # under a window: drawn again as soon as it can be seen
        return True

    def glide(s):                                         # the news and prices, moving along
        if s.style == "computer" or time.monotonic() - s.drawn > 2: return True
        for k in ("news", "stocks"):
            if k in s.face.rects and s.online.d.get(k): s.face.tick[k].off += -1.2 if s.cfg.get(k + "back") else 1.2; s.strip(k)
        return True

    def press(s, w, e):
        if e.type != Gdk.EventType.BUTTON_PRESS or e.button != 1: return True      # (a double click also sends a third "press")
        x, y = e.x / s.scale, e.y / s.scale
        for a, b, c, d, f in reversed(s.face.hits):
            if a <= x <= a + c and b <= y <= b + d:
                if isinstance(f, tuple): s.cfg[f[0] + "back"] = not s.cfg.get(f[0] + "back"); save(s.cfg)
                else: f()
                s.redraw(); break
        return True

    def motion(s, w, e):
        g, x, y = s.face.graph if s.style != "computer" else None, e.x / s.scale, e.y / s.scale; o = s.face.hover; s.face.hover = x if g and e.type != Gdk.EventType.LEAVE_NOTIFY and g[0] <= x <= g[0] + g[2] and g[1] <= y <= g[1] + g[3] else None
        if s.face.hover != o: s.strip("weather")
        c = any(a <= x <= a + q and b <= y <= b + d for a, b, q, d, _ in s.face.hits); w.get_window().set_cursor(Gdk.Cursor.new_from_name(w.get_display(), "pointer") if c else None)

    def note(s, a, b): s.msg = (a, b); s.msg_till = time.monotonic() + 5; s.redraw(); return False
    def more(s): s.aff = s.aff % 3 + 1
    def open(s, u): Gio.AppInfo.launch_default_for_uri(u, None)
    def open_incoming(s): d = os.path.join(HOME, "Incoming"); os.makedirs(d, exist_ok=True); s.open(GLib.filename_to_uri(d))

    def dropped(s, w, ctx, x, y, data, info, t):
        fs = [f for f in (Gio.File.new_for_uri(u).get_path() for u in data.get_uris()) if f]
        def go():
            d = os.path.join(HOME, "Incoming"); n = 0; last = ""
            for f in fs:
                try:
                    os.makedirs(d, exist_ok=True)
                    if os.path.realpath(d) == os.path.realpath(f) or os.path.realpath(d).startswith(os.path.realpath(f) + "/"): continue
                    b, x = os.path.splitext(os.path.basename(f)) if not os.path.isdir(f) else (os.path.basename(f), ""); o, i = os.path.join(d, b + x), 2
                    while os.path.lexists(o): o = os.path.join(d, f"{b} ({i}){x}"); i += 1
                    (shutil.copytree if os.path.isdir(f) else shutil.copy2)(f, o); n += 1; last = os.path.basename(o)
                except (OSError, shutil.Error) as e: print("drop:", e, file=sys.stderr)
            GLib.idle_add(s.note, *(("Couldn't copy", "that one") if not n else (f"{n} added to Incoming" if n > 1 else "Added to Incoming", last)))
        s.note("Copying...", ""); threading.Thread(target=go, daemon=True).start()


def main():
    if getpass.getuser() in ("rpi-first-boot-wizard", "root") and not os.environ.get("TIDY_DASHBOARD_ANYONE"): return 0      # not during Tidy Setup
    signal.signal(signal.SIGINT, signal.SIG_DFL); a = Dash()
    GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, lambda: (a.win and a.music.stop(), a.quit())); return a.run(sys.argv)


if __name__ == "__main__": sys.exit(main())
