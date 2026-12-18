#!/usr/bin/env python3
"""Puts every app the Installer Portal offers onto the card:  bundle.py PORTAL_DIR OUT_DIR"""
import gzip, io, json, pathlib, subprocess, sys, tarfile, tempfile
portal, out = map(pathlib.Path, sys.argv[1:3]); out.mkdir(parents=True, exist_ok=True)
cat = json.loads((portal / "catalog.json").read_text())
ONLINE = {"pip", "halo-studio", "cutwise"}                    # these fetch gigabytes of their own, so they stay online-only
want = {}
for i in cat["items"]:
    if i["kind"] == "link" or i["id"] in ONLINE: continue
    w = want.setdefault(i["repo"], {"files": set(), "all": False, "skip": None, "paths": set(), "owner": i.get("owner") or cat["owner"]})
    if i.get("files"): w["files"] |= set(i["files"])
    else:
        w["all"] = True; s = set(i.get("skip", ()))
        pre = i["path"].rstrip("/") + "/" if i.get("path") else ""
        s = {pre + x for x in s}; w["skip"] = s if w["skip"] is None else w["skip"] & s; w["paths"].add(pre)
want["Pi-Task-Manager-HotSpot"] = {"files": set(), "all": True, "skip": set(), "paths": {"rpi400-taskmgr/", "rpi500-taskmgr/"}, "owner": cat["owner"]}
shas, total = {}, 0
for repo, w in sorted(want.items()):
    with tempfile.TemporaryDirectory() as t:
        subprocess.run(["git", "clone", "-q", "--depth", "1", f"https://github.com/{w['owner']}/{repo}", t], check=True)
        sha = subprocess.run(["git", "-C", t, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
        raw = subprocess.run(["git", "-C", t, "archive", "--format=tar", f"--prefix={repo}/", "HEAD"], capture_output=True, check=True).stdout
    buf = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(raw)) as a, gzip.GzipFile(fileobj=buf, mode="wb", mtime=0) as g, tarfile.open(fileobj=g, mode="w") as b:
        n = 0
        for m in a:
            rel = m.name.split("/", 1)[-1]
            if not m.isfile(): continue
            keep = rel in w["files"] or (w["all"] and rel.startswith(tuple(w["paths"])) and not rel.startswith((".github/", *w["skip"])))
            if keep: b.addfile(m, a.extractfile(m)); n += 1
    if not n: sys.exit(f"nothing to bundle from {repo}")
    (out / f"{repo}.tar.gz").write_bytes(buf.getvalue()); shas[repo] = sha; total += len(buf.getvalue())
    print(f"{len(buf.getvalue())/1e6:8.1f} MB  {repo} ({n} files)", flush=True)
(out / "shas.json").write_text(json.dumps(shas, indent=1))
print(f"{total/1e6:.0f} MB in {len(shas)} apps")
