"""Tidy Setup on an ordinary computer, for looking at the pages: made-up drives, Wi-Fi and Bluetooth. Nothing is installed.
fake_setup.py PORTAL_DIR [nokeyboard]"""
import json, os, pathlib, sys, tempfile, threading, time
here = pathlib.Path(__file__).resolve().parent.parent; tmp = pathlib.Path(tempfile.mkdtemp())
os.environ.update(TIDY_PHONE_ADDR="127.0.0.1", TIDY_PHONE_PORT="8456", TIDY_INPUTS=str(tmp / "inputs"), RPI_PORTAL_BUNDLE=str(tmp))
KB = "N: Name=\"Keyboard\"\nH: Handlers=sysrq kbd event1\nB: KEY=1000000000007 ff9f207ac14057ff febeffdfffefffff fffffffffffffffe\n\n"
(tmp / "inputs").write_text("" if "nokeyboard" in sys.argv else KB); print(tmp, flush=True)
c = json.loads((pathlib.Path(sys.argv[1]) / "catalog.json").read_text()); (tmp / "shas.json").write_text(json.dumps({i["repo"]: "x" for i in c["items"] if i.get("repo")}))
for d in ("wheels",): (tmp / d).mkdir()
sys.path[:0] = [sys.argv[1], str(here / "overlay/usr/lib/tidyos")]
import setupd, phone
setupd.PORTAL = pathlib.Path(sys.argv[1]).resolve(); setupd.SHARE = here / "overlay/usr/share/tidyos"; setupd.RUN = tmp
NET = [{"ssid": "Harbor", "signal": 82, "locked": True}, {"ssid": "Guest", "signal": 44, "locked": False}]
setupd.drives = lambda: [{"dev": "/dev/nvme0n1", "kind": "NVMe SSD", "model": "WD Blue SN580", "gb": 500.1, "has": ["Data ntfs 465G"]}, {"dev": "/dev/sda", "kind": "USB drive", "model": "Samsung T7", "gb": 1000.2, "has": []}]
setupd.scan_wifi = lambda: {"online": False, "list": NET}
setupd.join_wifi = lambda d: phone.ST.update(chosen=d["ssid"])
def start(scan, serve): phone.NETS[:] = scan(); time.sleep(1); serve(); phone.ST.update(on=True, seen=False, error="", ssid="Tidy-Setup-472", password="k7mq4xw9hd2p")
def pair(mac, name): phone.ST.update(code="482913", bt=f"Type this code on {name}, then press Enter on it."); time.sleep(5); phone.ST.update(code="", bt=f"{name} is connected.")
phone.start, phone.stop, phone.bt_auto, phone.bt_on = start, lambda: phone.ST.update(on=False), lambda: None, lambda: True
phone.bt_find = lambda *a: time.sleep(1) or [{"mac": "D4:5E:EC:10:20:30", "name": "Bluetooth Mouse", "kind": "mouse", "signal": -40}, {"mac": "7C:1E:52:44:55:66", "name": "Bluetooth Keyboard", "kind": "keyboard", "signal": -50}]
phone.bt_pair = pair
def install(job, plan):
    setupd.check_person(plan["setup"]); (tmp / "got.json").write_text(json.dumps(plan))
    for i in ("Language, time and keyboard", "Your account", "Games and apps", "Finishing touches"): job.step(i, i, lambda j: time.sleep(3))
    job.kind = "install"; job.reboot = True
setupd.install = install
setupd.main()
