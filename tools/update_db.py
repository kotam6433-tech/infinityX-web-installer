#!/usr/bin/env python3
"""Update the device database embedded in index.html.

Fetches ProjectInfinity-X/official_devices (branches 17, 16, master = 15),
merges the per-device JSONs into the compact dataset used by the page
(codename -> [devicemodel, maintainer, [android versions, newest first]]),
and rewrites the block between the /*DB_START*/ and /*DB_END*/ markers in
index.html at the repository root. The snapshot date in the
「対応機種データベース: YYYY-MM-DD 時点」 note is bumped to today (JST).

If the merged dataset is identical to the embedded one, prints "no change"
and exits 0 without touching index.html.

Standard library only (git must be available on PATH).
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone

BRANCHES = [("17", 17), ("16", 16), ("master", 15)]  # newest first
REPO = "https://github.com/ProjectInfinity-X/official_devices"

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "index.html")

DB_BLOCK_RE = re.compile(r"(/\*DB_START\*/)(.*?)(\/\*DB_END\*/)", re.S)
SNAPSHOT_DATE_RE = re.compile(
    r"(対応機種データベース:\s*)\d{4}-\d{2}-\d{2}(\s*時点)")


def fetch_merged_db():
    """Clone each branch and merge devices/*.json (same logic as merge_db.py).

    The newest branch wins for devicemodel/maintainer; every branch a device
    appears in contributes its Android version. Returns the merged dict.
    """
    tmp = tempfile.mkdtemp(prefix="ixdb_")
    db = {}
    try:
        for branch, ver in BRANCHES:
            dest = os.path.join(tmp, branch)
            r = subprocess.run(
                ["git", "clone", "-q", "--depth", "1", "--branch", branch,
                 REPO, dest],
                capture_output=True, text=True, timeout=600)
            if r.returncode != 0:
                print(f"error: clone of branch {branch} failed: "
                      f"{r.stderr.strip()[:300]}", file=sys.stderr)
                sys.exit(1)
            files = sorted(glob.glob(os.path.join(dest, "devices", "*.json")))
            if not files:
                print(f"error: no devices/*.json found on branch {branch}",
                      file=sys.stderr)
                sys.exit(1)
            for path in files:
                code = os.path.basename(path)[:-5]
                try:
                    with open(path, encoding="utf-8-sig") as fh:
                        d = json.load(fh)
                except Exception:
                    continue
                if code not in db:
                    db[code] = [d.get("devicemodel", ""),
                                d.get("maintainer", ""), []]
                if ver not in db[code][2]:
                    db[code][2].append(ver)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for value in db.values():
        value[2].sort(reverse=True)
    return db


def main():
    if not os.path.exists(INDEX):
        print(f"error: index.html not found at {INDEX}", file=sys.stderr)
        return 1

    new_db = fetch_merged_db()
    if not new_db:
        print("error: merged dataset is empty; leaving index.html untouched",
              file=sys.stderr)
        return 1

    with open(INDEX, encoding="utf-8") as fh:
        html = fh.read()

    m = DB_BLOCK_RE.search(html)
    if not m:
        print("error: /*DB_START*/ ... /*DB_END*/ markers not found in "
              "index.html", file=sys.stderr)
        return 1

    try:
        old_db = json.loads(m.group(2).strip())
    except Exception as e:
        print(f"error: embedded DB block is not valid JSON: {e}",
              file=sys.stderr)
        return 1

    if old_db == new_db:
        print("no change")
        return 0

    added = sorted(set(new_db) - set(old_db))
    removed = sorted(set(old_db) - set(new_db))
    changed = sorted(c for c in set(new_db) & set(old_db)
                     if new_db[c] != old_db[c])
    print(f"devices: {len(old_db)} -> {len(new_db)} "
          f"(added: {added or '-'}, removed: {removed or '-'}, "
          f"changed: {changed or '-'})")

    compact = json.dumps(new_db, ensure_ascii=False, separators=(",", ":"))
    html = DB_BLOCK_RE.sub(lambda _: m.group(1) + compact + m.group(3),
                           html, count=1)

    today_jst = datetime.now(timezone(timedelta(hours=9))).strftime("%Y-%m-%d")
    html, n = SNAPSHOT_DATE_RE.subn(
        lambda mo: f"{mo.group(1)}{today_jst}{mo.group(2)}", html, count=1)
    if n == 0:
        print("warning: snapshot date sentence not found; DB updated but "
              "the date note was left as-is", file=sys.stderr)

    with open(INDEX, "w", encoding="utf-8") as fh:
        fh.write(html)
    print(f"index.html updated (snapshot date: {today_jst})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
