#!/usr/bin/env python3
"""Tell Bing (and the other IndexNow engines) which pages changed.

WHY (2026-12-07): Bing recommends an accurate sitemap lastmod plus IndexNow, and Bing's index
feeds Copilot and, very likely, ChatGPT search. Without a ping, a new story or case page waits
for the next crawl. IndexNow needs no account: the site proves it owns the key by serving the
key file at its root (<key>.txt), and a ping is one POST.

    python3 scripts/indexnow.py --changed-since HEAD~1           # URLs whose sitemap entry changed
    python3 scripts/indexnow.py --all                            # every URL in sitemap.xml
    python3 scripts/indexnow.py --changed-since HEAD~1 --dry-run # print, send nothing

Pinging is a submission to outside search engines, so the workflow that runs this
(.github/workflows/indexnow.yml) only runs when the repository variable INDEXNOW_ENABLED is
set to "true". Nothing is sent until someone turns that on.
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://www.aigovops-foundation.com"
HOST = "www.aigovops-foundation.com"
ENDPOINT = "https://api.indexnow.org/indexnow"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
MAX_URLS = 10000


def key_file(root=ROOT):
    """The one <32 hex>.txt file at the site root whose content is its own name."""
    found = []
    for path in glob.glob(os.path.join(root, "*.txt")):
        stem = os.path.basename(path)[:-4]
        if re.fullmatch(r"[0-9a-f]{32}", stem):
            if open(path, encoding="utf-8").read().strip() == stem:
                found.append(stem)
    if len(found) != 1:
        raise SystemExit(f"indexnow: expected exactly one IndexNow key file at the site root, found {len(found)}")
    return found[0]


def entries(xml_text):
    """{url: lastmod or ''} for every <url> in a sitemap, keeping only this site's addresses."""
    root = ET.fromstring(xml_text)
    out = {}
    for url in root.iter(f"{NS}url"):
        loc = (url.findtext(f"{NS}loc") or "").strip()
        if not loc.startswith(SITE + "/"):
            continue
        out[loc] = (url.findtext(f"{NS}lastmod") or "").strip()
    return out


def changed(before, after):
    """URLs that are new, or whose lastmod moved, between two sitemaps."""
    return sorted(loc for loc, lastmod in after.items() if before.get(loc) != lastmod)


def sitemap_at(rev):
    result = subprocess.run(["git", "show", f"{rev}:sitemap.xml"], cwd=ROOT, capture_output=True, text=True)
    return result.stdout if result.returncode == 0 else None


def payload(urls, key):
    return {"host": HOST, "key": key, "keyLocation": f"{SITE}/{key}.txt", "urlList": urls[:MAX_URLS]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    which = parser.add_mutually_exclusive_group(required=True)
    which.add_argument("--all", action="store_true", help="submit every URL in sitemap.xml")
    which.add_argument("--changed-since", metavar="REV", help="submit URLs whose sitemap entry changed since REV")
    parser.add_argument("--dry-run", action="store_true", help="print the request and send nothing")
    args = parser.parse_args(argv)

    key = key_file()
    current = entries(open(os.path.join(ROOT, "sitemap.xml"), encoding="utf-8").read())
    if args.all:
        urls = sorted(current)
    else:
        previous = sitemap_at(args.changed_since)
        urls = changed(entries(previous) if previous else {}, current)
    if not urls:
        print("indexnow: no changed URLs; nothing to send")
        return 0
    body = payload(urls, key)
    if args.dry_run:
        print(json.dumps(body, indent=2))
        return 0
    request = urllib.request.Request(ENDPOINT, data=json.dumps(body).encode("utf-8"), method="POST",
                                     headers={"Content-Type": "application/json; charset=utf-8"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status = response.status
    except urllib.error.HTTPError as error:
        status = error.code
    # 200 OK and 202 Accepted are success; 403 means the key file was not found or did not match;
    # 422 means a URL is not on this host; 429 means too many requests.
    print(f"indexnow: sent {len(body['urlList'])} URL(s); response {status}")
    return 0 if status in (200, 202) else 1


if __name__ == "__main__":
    sys.exit(main())
