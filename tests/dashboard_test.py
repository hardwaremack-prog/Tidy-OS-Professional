#!/usr/bin/env python3
"""Runs Tidy Dashboard with a pretend internet, so every part has something to show:  dashboard_test.py [--style pro]
The answers have the same shape as the real services'. The numbers are made up."""
import importlib.util, json, math, os, pathlib, sys, time
os.environ["TIDY_DASHBOARD_ANYONE"] = "1"
f = pathlib.Path(__file__).resolve().parent.parent / "overlay/usr/lib/tidyos/dashboard/tidy_dashboard.py"
sp = importlib.util.spec_from_file_location("dash", f); d = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; sp.loader.exec_module(d)
T0 = int(time.time() // 86400 * 86400) - 4 * 86400; H = [T0 + 3600 * i for i in range(120)]
wave = lambda a, b, p=24, o=0: [round(a + b * math.sin((i + o) / p * 2 * math.pi) + b * .4 * math.sin(i / 7), 1) for i in range(120)]
def get(u, limit=0):
    if os.environ.get("OFFLINE"): raise OSError("no internet")
    if "ipwho" in u: r = {"success": True, "latitude": 42.33, "longitude": -83.05, "city": "Detroit"}
    elif "latitude=55.76" in u: r = [{"current": {"temperature_2m": t}} for t in (18.2, 61.4, 44.9)]
    elif "cape" in u: r = {"elevation": 180, "current": {"wind_speed_10m": 11.2, "wind_gusts_10m": 23.4, "wind_direction_10m": 250, "relative_humidity_2m": 71, "dew_point_2m": -3.1},
        "hourly": {"time": H, "wind_speed_10m": wave(11, 5), "wind_gusts_10m": wave(20, 9), "relative_humidity_2m": wave(68, 16, o=9), "cape": [900 if 40 < i < 50 else 0 for i in range(120)], "weather_code": [95 if 42 < i < 47 else 3 for i in range(120)],
        "temperature_2m": wave(3, 4), "surface_pressure": [995] * 120, "temperature_925hPa": wave(0, 2), "relative_humidity_925hPa": wave(50, 25, 40), "geopotential_height_925hPa": [780] * 70 + [None] + [780] * 49}}
    elif "open-meteo" in u: r = {"current": {"temperature_2m": 36.4, "weather_code": 2}, "daily": {"temperature_2m_max": [30, 31, 33, 38, 41.2], "temperature_2m_min": [20, 21, 22, 25, 29.6]}, "hourly": {"time": H, "temperature_2m": wave(34, 7)}}
    elif "weather.gov" in u: r = {"features": [{"properties": {"event": "Winter Weather Advisory", "ends": "2026-12-26T10:00:00-05:00"}}] if os.environ.get("ALERT") else []}
    elif "k-index" in u: r = [["time_tag", "Kp"]] + [["t", str(round(2.6 + 1.9 * math.sin(i / 4) + (2 if i == 17 else 0), 2))] for i in range(40)]
    elif "f107" in u: r = [{"time_tag": "2026-12-24", "flux": 141}, {"time_tag": "2026-12-25", "flux": 146}]
    elif "xrays" in u: r = [{"energy": "0.05-0.4nm", "flux": 1e-8}, {"energy": "0.1-0.8nm", "flux": 1.4e-6}]
    elif "rss" in u: return b"<rss><channel><title>x</title>" + b"".join(b"<item><title>Sample headline number %d, about as long as a real one</title></item>" % i for i in range(1, 8)) + b"</channel></rss>"
    elif "cnbc" in u: r = {"FormattedQuoteResult": {"FormattedQuote": [{"symbol": s, "last": f"{100 + 37 * i}.00", "change_pct": f"{'+' if i % 2 else '-'}0.{i}0%"} for i, s in enumerate(("NVDA", "AMD", "AAPL", ".SPX", ".DJI"))] + [{"symbol": "ANT"}]}}
    else: raise OSError("not expected: " + u)
    return json.dumps(r).encode()
d.get = get
if os.environ.get("DEMO"):                    # a pretend busy Pi, for the picture in the README
    import random; R = random.Random(4); d.socket.gethostname = lambda: "tidy-pi"; i0, f0, t0, s0 = d.Computer.__init__, d.Computer.fast, d.Computer.top_, d.Computer.slow
    def init(s, a): i0(s, a); s.model, s.os = "Raspberry Pi 500 Rev 1.0", "Tidy OS Professional 1.2.4"
    def fast(s):
        f0(s); s.cores = [41, 18, 72, 9]; s.cpu = 35; s.hist = [max(3, 28 + 18 * math.sin(i / 6) + R.uniform(-9, 14)) for i in range(90)]; s.temp, s.freq, s.fan = 52, 2400, 2140; s.rate = (2.4e6, 3.1e5); s.io = (1.2e6, 4e5)
        s.down = [abs(1.6e6 * math.sin(i / 9)) + R.uniform(0, 9e5) for i in range(90)]; s.up = [R.uniform(5e4, 5e5) for _ in range(90)]; s.mem = {"MemTotal": 8.3e9, "MemAvailable": 5.2e9, "SwapTotal": 2.1e9, "SwapFree": 2.0e9}
    def top(s): t0(s); s.top = [(21, 4.1e8, "chromium", 1), (6, 1.9e8, "node", 2), (3, 7.2e7, "python3", 3), (2, 9.4e7, "labwc", 4), (1, 6.1e7, "pcmanfm", 5), (0, 4.4e7, "wf-panel-pi", 6)]
    def slow(s): s0(s); s.ports = {22, 5900, 8080, 8465}; s.ping = 14; s.disks = [("/", 3.1e10, 2.5e11), ("/media/charles/Backup", 6.4e11, 1e12)]; s.net = {"ip": "192.168.1.40", "dev": "wlan0", "ssid": "Home", "dbm": -52}
    d.Computer.__init__, d.Computer.fast, d.Computer.top_, d.Computer.slow = init, fast, top, slow
sys.exit(d.main())
