#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -ne 1 ]; then
  echo "Usage: scripts/bump-asset-version.sh <new-version>" >&2
  exit 2
fi

VERSION="$1"
if [[ ! "$VERSION" =~ ^[A-Za-z0-9][A-Za-z0-9._-]*$ ]]; then
  echo "Invalid asset version: $VERSION" >&2
  exit 2
fi

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
python3 - "$REPO" "$VERSION" <<'PY'
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

root = Path(sys.argv[1])
version = sys.argv[2]
paths = subprocess.run(
    ["git", "ls-files", "-z", "--", "*.html"],
    cwd=root, check=True, capture_output=True,
).stdout.decode().split("\0")

tag_re = re.compile(r"<(?:link|script)\b[^>]*>", re.I | re.S)
rel_re = re.compile(r"""(?:\s)rel\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.I)
href_re = re.compile(r"""(\s+href\s*=\s*)(["'])(.*?)\2""", re.I | re.S)
src_re = re.compile(r"""(\s+src\s*=\s*)(["'])(.*?)\2""", re.I | re.S)
local_hosts = {"www.aigovops-foundation.com", "aigovops-foundation.com"}
changed_references = 0
changed_files = 0

def versioned_url(value, extension):
    parsed = urlsplit(value)
    if parsed.netloc:
        if parsed.hostname not in local_hosts or (parsed.scheme and parsed.scheme not in {"http", "https"}):
            return value
    elif parsed.scheme:
        return value
    if not parsed.path.lower().endswith(extension):
        return value

    query = [(key, item) for key, item in parse_qsl(parsed.query, keep_blank_values=True) if key != "v"]
    query.append(("v", version))
    return urlunsplit(parsed._replace(query=urlencode(query, doseq=True)))

for relative in filter(None, paths):
    if relative.startswith(".backups/"):
        continue
    page = root / relative
    source = page.read_text(encoding="utf-8")
    page_changes = 0

    def update_tag(match):
        tag = match.group(0)
        tag_name = re.match(r"<([a-z]+)", tag, re.I).group(1).lower()
        if tag_name == "link":
            rel_match = rel_re.search(tag)
            rel_value = next((value for value in rel_match.groups() if value is not None), "") if rel_match else ""
            if "stylesheet" not in rel_value.lower().split():
                return tag
            attr_match = href_re.search(tag)
            extension = ".css"
        else:
            attr_match = src_re.search(tag)
            extension = ".js"
        if not attr_match:
            return tag
        old_url = attr_match.group(3)
        new_url = versioned_url(old_url, extension)
        if new_url == old_url:
            return tag
        return tag[:attr_match.start(3)] + new_url + tag[attr_match.end(3):]

    page_changes = [0]
    def update_and_count(match):
        updated = update_tag(match)
        if updated != match.group(0):
            page_changes[0] += 1
        return updated

    updated = tag_re.sub(update_and_count, source)
    if updated != source:
        page.write_text(updated, encoding="utf-8")
        changed_files += 1
        changed_references += page_changes[0]

if changed_references == 0:
    raise SystemExit("No local stylesheet or script URLs were updated.")
print(f"Updated {changed_references} asset references in {changed_files} HTML files to ?v={version}.")
PY
