"""Presses the buttons in Tidy Setup over its own web address."""
import json, sys, time, urllib.request
url = open("/run/tidy-setup/url").read(); base, tok = url.split("/#")
def call(p, d=None):
    r = urllib.request.Request(base + "/api/" + p, headers={"X-Token": tok}, data=None if d is None else json.dumps(d).encode())
    try: return json.loads(urllib.request.urlopen(r, timeout=90).read())
    except urllib.error.HTTPError as e: return {"HTTP": e.code, **json.loads(e.read())}
s = call("state"); items = s["catalog"]["items"]
print(len(items), "apps on the card;", len(s["setup"]["zones"]), "zones;", len(s["setup"]["layouts"]), "keyboards; drives:", call("drives"))
me = dict(user="charles", name="Charles", password="tidy test 1", host="tidy-pi", autologin=True, zone="America/Detroit", layout="us", locale="en_US.UTF-8")
for bad in ({"user": "root"}, {"user": "Bad Name"}, {"password": "1"}, {"host": "-x"}, {"zone": "../etc"}): print("refused:", call("check", {**me, **bad}).get("error"))
print("good:", call("check", me)); print("clone of a made-up drive:", call("clone", {"dev": "/dev/null"}))
want = [i["id"] for i in items if i["kind"] != "link" and i["id"] not in ("piportal", "pironman-pilot")] + ["tidyos", "tessera"]
print(call("install", {"setup": me, "profile": "workstation", "apps": want, "settings": ["security", "quick", "ssh"], "autostart": True, "answers": {"password": "panel1234"},
                       "taskmgr": {"cpu": None, "gpu": None, "full": False}}))
t = time.time()
while time.time() - t < 3000:
    j = call("job?since=0")
    if j["done"]: break
    time.sleep(3)
for x in j["steps"]: print(f"{x['status']:5} {x['name']} {x['error']}")
print("took", int(time.time() - t), "s; failed:", sum(x["status"] == "fail" for x in j["steps"]))
