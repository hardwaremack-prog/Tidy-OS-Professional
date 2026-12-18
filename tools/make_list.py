#!/usr/bin/env python3
"""Writes the list Raspberry Pi Imager reads to install Tidy OS straight from GitHub.
make_list.py VERSION RAW_IMAGE XZ_FILE OUT.json"""
import datetime, hashlib, json, os, sys
version, raw, xz, out = sys.argv[1:5]
REPO = "https://github.com/hardwaremack-prog/Tidy-OS-Professional"
RAW = "https://raw.githubusercontent.com/hardwaremack-prog/Tidy-OS-Professional/main"


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        while b := f.read(1 << 22): h.update(b)
    return h.hexdigest()


size = os.path.getsize(raw)
assert size % 512 == 0, "not a whole number of sectors"
tags = ["pi5-64bit", "pi4-64bit"]
name = f"Tidy OS Professional {version}"
json.dump({
    "imager": {"default_os": name, "devices": [
        {"name": "Raspberry Pi 5, 500 or 500+", "description": "Also Compute Module 5", "icon": RAW + "/art/logo-256.png", "tags": ["pi5-64bit"], "matching_type": "exclusive", "architecture": "armv8"},
        {"name": "Raspberry Pi 4 or 400", "description": "Also Compute Module 4", "icon": RAW + "/art/logo-256.png", "tags": ["pi4-64bit"], "matching_type": "exclusive", "architecture": "armv8"}]},
    "os_list": [{
        "name": name, "description": "Raspberry Pi OS with the Tidy desktop and every game and app on the card",
        "icon": RAW + "/art/logo-256.png", "website": REPO,
        "url": f"{REPO}/releases/download/v{version}/{os.path.basename(xz)}",
        "extract_size": size, "extract_sha256": sha(raw),
        "image_download_size": os.path.getsize(xz), "image_download_sha256": sha(xz),
        "release_date": os.environ.get("RELEASE_DATE") or datetime.date.today().isoformat(),
        "init_format": "none", "architecture": "armv8", "devices": tags}]}, open(out, "w"), indent=2)
print(open(out).read())
