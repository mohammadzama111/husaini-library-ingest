#!/usr/bin/env python3
"""Zama automation - chhote, bina-secret kaam jo GitHub Actions par roz chalte hain.

Har subcommand ek kaam karta hai aur sach likhta hai: jo naapa gaya wahi likha jata hai,
jo nahi mila wo "unknown" - andaza nahi.

  uptime      - har site ka HTTP status + stamp kitna purana
  apk-drift   - har /app/version.json ka sha/size uske APK file se match karta hai ya nahi
  snapshot    - registry.json ki dated copy (deployment history)
  stale       - kaun se repo 7 din se nahi chhue gaye
  links       - sitemap ke saare URL 200 hain ya nahi
  digest      - upar ke saare nateeje ek markdown report me

Sab kuch automation/reports/ aur automation/snapshots/ me likha jata hai, taaki git me
history rahe. Koi secret nahi chahiye - sirf public URLs.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPORTS = os.path.join(ROOT, "reports")
SNAPS = os.path.join(ROOT, "snapshots")
UA = "zama-automation/1 (+github actions)"
TIMEOUT = 20

SITES = [
    ("Zama Work Hub", "https://zama-work-hub.vercel.app/version.txt", "https://zama-work-hub.vercel.app"),
    ("Zama Core", "https://zama-core.vercel.app/version.txt", "https://zama-core.vercel.app"),
    ("Zama Studio", "https://zama-studio.vercel.app/version.txt", "https://zama-studio.vercel.app"),
    ("Zama OS", "https://zamaos.vercel.app/version.txt", "https://zamaos.vercel.app"),
    ("Ustad-e-Shayari", "https://ustad-e-sheri.vercel.app/version.txt", "https://ustad-e-sheri.vercel.app"),
    ("Zama Assistant", "https://zama-assistant.vercel.app/version.txt", "https://zama-assistant.vercel.app"),
    ("Jarvis", "https://jarvis-sigma-lac.vercel.app/version.txt", "https://jarvis-sigma-lac.vercel.app"),
    ("Shia Books library", "https://zama-shai-book-library.edgeone.app/version.txt", "https://zama-shai-book-library.edgeone.app"),
    ("Street Empire", "https://zamacity.vercel.app/apk/version.json", "https://zamacity.vercel.app/street-empire.html"),
    ("Zama Share", "https://zama-share.vercel.app/app/version.json", "https://zama-share.vercel.app"),
    ("MZ Player (web)", "https://zama-direct-dl.onrender.com/", "https://zama-direct-dl.onrender.com"),
]

# Jahan /app/version.json hai - wahan uska apkUrl bhi check hota hai.
APK_FEEDS = [
    "https://zama-work-hub.vercel.app/app/version.json",
    "https://zama-core.vercel.app/app/version.json",
    "https://zamaos.vercel.app/app/version.json",
    "https://ustad-e-sheri.vercel.app/app/version.json",
    "https://zama-assistant.vercel.app/app/version.json",
    "https://jarvis-sigma-lac.vercel.app/app/version.json",
    "https://zamacity.vercel.app/apk/version.json",
    "https://zama-share.vercel.app/app/version.json",
    "https://zama-studio.vercel.app/app/version.json",
]

REPOS = [
    "zama-work-hub", "zama-core", "zama-studio", "zamaos", "ustad-e-shayari", "jarvis",
    "zamacity", "zama-share", "zama-assistant-app", "husaini-library-ingest", "zama-idea",
    "zama-tools", "zama-ai", "street-empire", "lightkhel", "rickshaw-run", "majlis-card-maker",
    "zama-edit-source", "zama-archive", "zama-backup", "zama-direct-dl",
]

SITEMAPS = [
    "https://zamaos.vercel.app/sitemap.xml",
    "https://ustad-e-sheri.vercel.app/sitemap.xml",
    "https://zama-work-hub.vercel.app/sitemap.xml",
    "https://zama-studio.vercel.app/sitemap.xml",
]


def get(url, method="GET"):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
            body = r.read() if method == "GET" else b""
            return {"ok": True, "status": r.status, "body": body, "headers": dict(r.headers)}
    except urllib.error.HTTPError as e:
        return {"ok": False, "status": e.code, "body": b"", "error": "HTTP %s" % e.code}
    except Exception as e:
        return {"ok": False, "status": None, "body": b"", "error": type(e).__name__}


def stamp_age_hours(text):
    """Stamp me build ka waqt hota hai ("naam 2026-12-30T04:37:21Z sha") - usi se umar."""
    m = re.search(r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z)", text or "")
    if not m:
        return None
    try:
        t = datetime.strptime(m.group(1)[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
    except Exception:
        return None
    return round((datetime.now(timezone.utc) - t).total_seconds() / 3600.0, 1)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", os.path.relpath(path, ROOT))


def cmd_uptime():
    rows, bad = [], 0
    for name, stamp_url, page in SITES:
        page_r = get(page)
        stamp_r = get(stamp_url)
        age = stamp_age_hours(stamp_r["body"].decode("utf-8", "replace")) if stamp_r["ok"] else None
        # 401/403 gate hai, down nahi (jaise Zama Studio ka login page) - usko "gated" ginte hain.
        gated = page_r["status"] in (401, 403)
        ok = (page_r["status"] == 200) or gated
        if not ok:
            bad += 1
        rows.append({"name": name, "page": page, "status": page_r["status"],
                     "state": "gated" if gated else ("ok" if ok else "down"),
                     "stamp_status": stamp_r["status"], "age_h": age, "ok": ok})
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "sites": len(rows), "down": bad, "rows": rows}
    write(os.path.join(REPORTS, "uptime.json"), json.dumps(out, indent=1) + "\n")
    for r in rows:
        print("%-20s %-5s stamp %-4s age %s" % (r["name"], r["status"], r["stamp_status"], r["age_h"]))
    if bad:
        print("DOWN:", ", ".join(r["name"] for r in rows if not r["ok"]))
        return 1
    return 0


def cmd_apk_drift():
    import hashlib
    rows, bad = [], 0
    for feed in APK_FEEDS:
        r = get(feed)
        row = {"feed": feed, "feed_status": r["status"]}
        if not r["ok"]:
            row["state"] = "no_feed" if r["status"] == 404 else "feed_error"
            rows.append(row)
            continue
        try:
            d = json.loads(r["body"].decode("utf-8", "replace"))
        except Exception:
            row["state"] = "bad_json"
            rows.append(row)
            continue
        apk = d.get("apkUrl") or d.get("url") or ""
        row.update({"version": d.get("versionName") or d.get("version"),
                    "feed_sha": (d.get("sha256") or "")[:16],
                    "size": d.get("sizeBytes") or d.get("size")})
        if not apk:
            row["state"] = "no_apk_url"
            rows.append(row)
            continue
        a = get(apk)
        row["apk_status"] = a["status"]
        if not a["ok"]:
            row["state"] = "apk_dead"
            bad += 1
        else:
            real = hashlib.sha256(a["body"]).hexdigest()
            row["apk_sha"] = real[:16]
            row["apk_size"] = len(a["body"])
            if d.get("sha256") and real != d["sha256"]:
                row["state"] = "sha_mismatch"
                bad += 1
            elif d.get("sizeBytes") and len(a["body"]) != int(d["sizeBytes"]):
                row["state"] = "size_mismatch"
                bad += 1
            else:
                row["state"] = "match"
        rows.append(row)
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "feeds": len(rows), "problems": bad, "rows": rows}
    write(os.path.join(REPORTS, "apk-drift.json"), json.dumps(out, indent=1) + "\n")
    for r in rows:
        print("%-55s %-12s %s" % (r["feed"].replace("https://", ""), r["state"], r.get("version") or "-"))
    return 1 if bad else 0


def cmd_snapshot():
    r = get("https://zama-work-hub.vercel.app/registry.json")
    if not r["ok"]:
        print("registry nahi mila:", r.get("error"))
        return 1
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    path = os.path.join(SNAPS, "registry-%s.json" % day)
    try:
        data = json.loads(r["body"].decode("utf-8", "replace"))
    except Exception:
        print("registry ka jawab JSON nahi hai")
        return 1
    slim = {
        "generated_at": data.get("generated_at"),
        "counts": data.get("counts"),
        "freshness_counts": data.get("freshness_counts"),
        "rows": [{"site": x.get("site"), "name": x.get("name"), "sha": x.get("sha"),
                  "last_deploy_at": x.get("last_deploy_at"), "status": x.get("status")}
                 for x in (data.get("rows") or [])],
    }
    write(path, json.dumps(slim, indent=1) + "\n")
    print("rows", len(slim["rows"]))
    return 0


def cmd_stale(days=7):
    token = os.environ.get("GITHUB_TOKEN") or ""
    rows = []
    for name in REPOS:
        url = "https://api.github.com/repos/mohammadzama111/%s" % name
        req = urllib.request.Request(url, headers={"User-Agent": UA,
                                                  "Authorization": "Bearer " + token} if token else {"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                d = json.loads(r.read().decode("utf-8"))
            rows.append({"repo": name, "pushed_at": d.get("pushed_at"), "private": d.get("private")})
        except Exception as e:
            rows.append({"repo": name, "error": str(e)[:80]})
    now = datetime.now(timezone.utc)
    for r in rows:
        if r.get("pushed_at"):
            t = datetime.strptime(r["pushed_at"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
            r["age_days"] = round((now - t).total_seconds() / 86400.0, 1)
    rows.sort(key=lambda r: -(r.get("age_days") or -1))
    out = {"checked_at": now.isoformat(timespec="seconds"), "window_days": days, "repos": rows}
    write(os.path.join(REPORTS, "stale.json"), json.dumps(out, indent=1) + "\n")
    for r in rows[:12]:
        print("%-24s %s din" % (r["repo"], r.get("age_days")))
    return 0


def cmd_links():
    import xml.etree.ElementTree as ET
    rows, bad = [], 0
    for sm in SITEMAPS:
        r = get(sm)
        if not r["ok"]:
            rows.append({"sitemap": sm, "state": "sitemap_%s" % r["status"], "urls": 0})
            continue
        try:
            root = ET.fromstring(r["body"])
            urls = [e.text for e in root.iter() if e.tag.endswith("loc") and e.text]
        except Exception:
            rows.append({"sitemap": sm, "state": "bad_xml", "urls": 0})
            continue
        for u in urls:
            c = get(u, method="HEAD")
            if not c["ok"]:
                c = get(u)
            if c["status"] != 200:
                bad += 1
                rows.append({"sitemap": sm, "url": u, "state": "HTTP %s" % c["status"]})
        rows.append({"sitemap": sm, "state": "ok", "urls": len(urls)})
    out = {"checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
           "sitemaps": len(SITEMAPS), "broken": bad, "rows": rows}
    write(os.path.join(REPORTS, "links.json"), json.dumps(out, indent=1) + "\n")
    print("broken", bad, "of", sum(r.get("urls", 0) for r in rows))
    return 1 if bad else 0


def load(path):
    p = os.path.join(REPORTS, path)
    if not os.path.exists(p):
        return None
    try:
        return json.load(open(p, encoding="utf-8"))
    except Exception:
        return None


def cmd_digest():
    up = load("uptime.json")
    apk = load("apk-drift.json")
    st = load("stale.json")
    ln = load("links.json")
    L = ["# Zama automation digest", "",
         "Banaya: %s UTC" % datetime.now(timezone.utc).isoformat(timespec="seconds"), ""]
    if up:
        L.append("## Sites: %d me se %d down" % (up["sites"], up["down"]))
        for r in up["rows"]:
            L.append("- %s - HTTP %s, stamp %s ghante purana" % (r["name"], r["status"], r["age_h"]))
        L.append("")
    if apk:
        L.append("## APK feed vs file: %d problem" % apk["problems"])
        for r in apk["rows"]:
            L.append("- %s - %s" % (r["feed"].replace("https://", ""), r["state"]))
        L.append("")
    if st:
        L.append("## Repos: 7 din se purane")
        for r in st["repos"][:10]:
            L.append("- %s - %s din" % (r["repo"], r.get("age_days")))
        L.append("")
    if ln:
        L.append("## Sitemap links: %d broken" % ln["broken"])
        L.append("")
    write(os.path.join(REPORTS, "digest.md"), "\n".join(L) + "\n")
    return 0


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    cmd = sys.argv[1]
    fn = {"uptime": cmd_uptime, "apk-drift": cmd_apk_drift, "snapshot": cmd_snapshot,
          "stale": cmd_stale, "links": cmd_links, "digest": cmd_digest}.get(cmd)
    if not fn:
        print("unknown command:", cmd)
        return 2
    return fn()


if __name__ == "__main__":
    sys.exit(main())
