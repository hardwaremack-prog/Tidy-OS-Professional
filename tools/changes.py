#!/usr/bin/env python3
"""Keeps track of what is on the newest released card, so a new image is made only when something changed.
changes.py check  PORTAL_DIR          prints go=, version= for GitHub Actions
changes.py stamp  PORTAL_DIR SHAS OUT writes what this image holds (SHAS is the bundle's shas.json)
changes.py notes  PORTAL_DIR OLD NEW VERSION   prints the release notes
changes.py packages PORTAL_DIR        prints every Debian package the apps need"""
import concurrent.futures, json, os, pathlib, re, subprocess, sys, urllib.request
ROOT = pathlib.Path(__file__).resolve().parent.parent
GIT = "https://github.com/hardwaremack-prog/"
ONLINE = {"pip", "halo-studio", "cutwise", "openarena"}      # not on the card (OpenArena has an "Install OpenArena" icon instead)


def run(*a): return subprocess.run(a, capture_output=True, text=True, check=True, cwd=ROOT).stdout
def load(p): return json.loads(pathlib.Path(p).read_text())
def catalog(portal): return load(pathlib.Path(portal) / "catalog.json")


def own():
    """The parts of this repository that end up on the card."""
    return run("git", "rev-parse", "HEAD:build", "HEAD:overlay", "HEAD:tidyos-pro").split()


def base():
    r = urllib.request.Request("https://downloads.raspberrypi.com/raspios_arm64_latest", method="HEAD", headers={"User-Agent": "tidy-build"})
    return urllib.request.urlopen(r, timeout=60).url.rsplit("/", 1)[-1].removesuffix(".img.xz")


def repos(portal):
    c = catalog(portal); out = {"Pi-Task-Manager-HotSpot": c["owner"], "RPi-Installer-Portal": c["owner"]}
    for i in c["items"]:
        if i["kind"] != "link" and i["id"] not in ONLINE: out.setdefault(i["repo"], i.get("owner") or c["owner"])
    return out


def names(portal):
    d = {"Pi-Task-Manager-HotSpot": ["RPi Task Manager"], "RPi-Installer-Portal": ["Installer Portal"]}
    for i in catalog(portal)["items"]:
        if i["kind"] != "link" and i.get("repo") not in ("RPi-Installer-Portal", "Pi-Task-Manager-HotSpot"): d.setdefault(i["repo"], []).append(i["name"])
    return d


def differ(old, new): return sorted(r for r, s in new.items() if old.get(r) != s)
def vkey(v): return [int(x) for x in re.findall(r"\d+", v)]


def next_version():
    tags = [t.rsplit("/v", 1)[1] for t in run("git", "ls-remote", "--tags", "origin").split("\n") if re.search(r"/v[\d.]+$", t)]
    v = (vkey(max(tags, key=vkey)) + [0, 0])[:3]; v[2] += 1
    return ".".join(map(str, v))


def check(portal):
    old = load(ROOT / "site/apps.json")
    with concurrent.futures.ThreadPoolExecutor(8) as ex:
        now = dict(ex.map(lambda x: (x[0], run("git", "ls-remote", f"https://github.com/{x[1]}/{x[0]}", "HEAD")[:40]), repos(portal).items()))
    why = differ(old["apps"], now); os_ = old.get("base")
    try: os_ = base()
    except OSError as e: print("couldn't ask raspberrypi.com:", e, file=sys.stderr)
    if old.get("base") and old["base"] != os_: why.append("Raspberry Pi OS")
    if old.get("own") and old["own"] != own(): why.append("Tidy OS itself")
    print("changed:", ", ".join(why) or "nothing", file=sys.stderr)
    print(f"go={'true' if why else 'false'}\nversion={next_version()}")


def notes(portal, old, new, version):
    old, new, n = load(old), load(new), names(portal); ch = differ(old["apps"], new["apps"])
    upd = sorted({x for r in ch if r in old["apps"] for x in n.get(r, [])}); add = sorted({x for r in ch if r not in old["apps"] for x in n.get(r, [])})
    items = {i["id"]: i["name"] for i in catalog(portal)["items"]}; was = set(old.get("items", []))
    if was: add = sorted(set(add) | {items[i] for i in items if i not in was and i not in ONLINE and items[i] not in upd})
    ls = []
    if add: ls.append("- **New on the card:** " + ", ".join(add) + ".")
    if upd: ls.append("- **Newer versions:** " + ", ".join(upd) + ".")
    if old.get("base") and old["base"] != new["base"]: ls.append(f"- **Newer Raspberry Pi OS:** {new['base']}.")
    if old.get("own") and old["own"] != new["own"]: ls.append("- Small changes to Tidy OS itself.")
    print((ROOT / "docs/release.md").read_text().replace("@VERSION@", version).replace("@CHANGES@", "\n".join(ls) or "- Rebuilt with the newest of everything."))


def main(a):
    if a[0] == "check": check(a[1])
    elif a[0] == "packages": print(" ".join(sorted({p for i in catalog(a[1])["items"] if i["id"] not in ONLINE for p in i.get("apt", [])})))
    elif a[0] == "stamp":
        s = load(a[2]); s["RPi-Installer-Portal"] = run("git", "-C", str(pathlib.Path(a[1]).resolve()), "rev-parse", "HEAD").strip()
        pathlib.Path(a[3]).write_text(json.dumps({"base": os.environ.get("BASE") or base(), "own": own(), "items": sorted(i["id"] for i in catalog(a[1])["items"]), "apps": s}, indent=1) + "\n")
    elif a[0] == "notes": notes(*a[1:5])


if __name__ == "__main__": main(sys.argv[1:])
