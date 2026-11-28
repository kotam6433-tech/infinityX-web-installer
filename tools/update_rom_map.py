#!/usr/bin/env python3
"""Rebuild the ROM datasets embedded in index.html (weekly, in Actions).

The installer page embeds three ROM datasets next to the device DB:
  /*ROM_START*/    {codename: {"<ver>": gapps filename}}
  /*ROMURL_START*/ {codename: {"<ver>": official download URL}}
  /*NOGAPPS_START*/ {codename: {"<ver>": {"filename", "url", "rss_kept"}}}
                   (combos with no GAPPS build; vanilla only)

This script re-resolves every (codename, version) combo listed in the
embedded device DB (/*DB_START*/ block) using the resolver in
tools/update_roms.py (OTA metadata primary, SourceForge RSS cross-check,
conflict => withhold), rebuilds the three datasets in exactly the
embedded serialization (compact JSON, sorted keys), and splices them
back between the markers. Everything outside the three blocks is
preserved byte-identical.

Safety rules:
  - A conflict (OTA vs RSS disagreement) keeps the combo's EXISTING
    embedded value; it is never dropped or overwritten on a conflict.
  - A fetch failure likewise keeps the existing value; a combo with no
    existing value and no clean resolution stays absent.
  - If more than 20% of combos fail to resolve because of network
    errors, the run aborts: index.html is left untouched, exit code 1.
  - Entries for combos no longer listed in the device DB are carried
    over unchanged (this script never deletes embedded data).

Usage:
    python3 tools/update_rom_map.py [path/to/index.html]

Runs from the repository root; the default path is "index.html".
Optional tuning env vars (retry/timeout of the resolver's fetches;
the combination rules are unaffected):
    IX_ROM_RETRIES, IX_ROM_TIMEOUT

Standard library only.
"""

import json
import os
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import update_roms  # noqa: E402  (tools/update_roms.py, the resolver CLI)

for _env, _attr in (("IX_ROM_RETRIES", "RETRIES"),
                    ("IX_ROM_TIMEOUT", "TIMEOUT")):
    if os.environ.get(_env):
        try:
            setattr(update_roms, _attr, int(os.environ[_env]))
        except ValueError:
            pass

BLOCKS = ("ROM", "ROMURL", "NOGAPPS", "DB")
BLOCK_RE = {name: re.compile(r"(/\*%s_START\*/)(.*?)(\/\*%s_END\*/)"
                             % (name, name), re.S)
            for name in BLOCKS}
ABORT_FRACTION = 0.20

# --- fetch spies: record per-combo network status while resolve() runs.
_RECORD = {"ota": {}, "fetch_total": 0, "fetch_errors": 0}
_orig_fetch_ota = update_roms.fetch_ota
_orig_fetch = update_roms.fetch


def _fetch_ota_spy(codename, version, kind="gapps"):
    entry, status = _orig_fetch_ota(codename, version, kind)
    _RECORD["ota"][kind] = status
    return entry, status


def _fetch_spy(url):
    text, err = _orig_fetch(url)
    _RECORD["fetch_total"] += 1
    if err:
        _RECORD["fetch_errors"] += 1
    return text, err


update_roms.fetch_ota = _fetch_ota_spy
update_roms.fetch = _fetch_spy


def dump(data):
    """The exact serialization used by the embedded blocks."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"),
                      sort_keys=True)


def extract(html, name):
    m = BLOCK_RE[name].search(html)
    if not m:
        raise ValueError(f"/*{name}_START*/ ... /*{name}_END*/ markers "
                         "not found")
    try:
        return m, json.loads(m.group(2).strip())
    except Exception as e:  # noqa: BLE001
        raise ValueError(f"embedded {name} block is not valid JSON: {e}")


def check_js(html):
    """Best-effort syntax check of inline <script> bodies via node."""
    node = None
    for cand in ("node",):
        try:
            subprocess.run([cand, "--version"], capture_output=True,
                           check=True)
            node = cand
            break
        except Exception:  # noqa: BLE001
            pass
    if not node:
        return "skipped (node not available)"
    scripts = re.findall(r"<script(?![^>]*\bsrc=)[^>]*>(.*?)</script>",
                         html, re.S)
    for i, body in enumerate(scripts):
        if not body.strip():
            continue
        with tempfile.NamedTemporaryFile("w", suffix=".js",
                                         delete=False) as fh:
            fh.write(body)
            path = fh.name
        try:
            r = subprocess.run([node, "--check", path],
                               capture_output=True, text=True)
            if r.returncode != 0:
                return f"script #{i} failed node --check: " \
                       f"{r.stderr.strip()[:200]}"
        finally:
            os.unlink(path)
    return f"ok ({len(scripts)} inline scripts)"


def main(argv):
    index_path = argv[1] if len(argv) > 1 else "index.html"
    if not os.path.exists(index_path):
        print(f"error: {index_path} not found", file=sys.stderr)
        return 1
    with open(index_path, encoding="utf-8") as fh:
        html = fh.read()

    for name in BLOCKS:
        for marker in (f"/*{name}_START*/", f"/*{name}_END*/"):
            if html.count(marker) != 1:
                print(f"error: marker {marker} does not appear exactly "
                      "once; leaving the file untouched", file=sys.stderr)
                return 1
    try:
        _, db = extract(html, "DB")
        _, old_rom = extract(html, "ROM")
        _, old_url = extract(html, "ROMURL")
        _, old_nogapps = extract(html, "NOGAPPS")
    except ValueError as e:
        print(f"error: {e}; leaving the file untouched", file=sys.stderr)
        return 1

    combos = []
    for codename, value in db.items():
        for ver in value[2]:
            combos.append((codename, str(ver)))
    combos.sort(key=lambda c: (c[0], -int(c[1])))
    total = len(combos)
    print(f"combos to resolve: {total}", flush=True)

    new_rom, new_url, new_nogapps = {}, {}, {}
    counts = {"resolved": 0, "vanilla": 0, "kept": 0, "conflicted": 0,
              "failed": 0, "absent": 0}
    conflict_list, failed_list = [], []

    def keep_existing(codename, ver):
        """Carry the combo's embedded values over unchanged."""
        kept = False
        if ver in (old_rom.get(codename) or {}):
            new_rom.setdefault(codename, {})[ver] = \
                old_rom[codename][ver]
            if ver in (old_url.get(codename) or {}):
                new_url.setdefault(codename, {})[ver] = \
                    old_url[codename][ver]
            kept = True
        if ver in (old_nogapps.get(codename) or {}):
            new_nogapps.setdefault(codename, {})[ver] = \
                old_nogapps[codename][ver]
            kept = True
        return kept

    for i, (codename, ver) in enumerate(combos, 1):
        _RECORD["ota"] = {}
        _RECORD["fetch_total"] = 0
        _RECORD["fetch_errors"] = 0
        result = update_roms.resolve(codename, ver)
        ota_gapps_status = _RECORD["ota"].get("gapps")
        rss_dead = (_RECORD["fetch_total"] > 0
                    and _RECORD["fetch_errors"] == _RECORD["fetch_total"]
                    and result["source"] is None
                    and not result["candidates"]
                    and not result["loose_names"])

        if result["ok"]:
            new_rom.setdefault(codename, {})[ver] = result["pick"]
            new_url.setdefault(codename, {})[ver] = result["url"]
            counts["resolved"] += 1
        elif result["provenance"] == "conflict":
            counts["conflicted"] += 1
            kept = keep_existing(codename, ver)
            if kept:
                counts["kept"] += 1
            conflict_list.append(
                f"{codename}/{ver} (ota={result['ota_filename']} "
                f"rss={result['rss_filename']}; "
                f"{'existing value kept' if kept else 'no existing value'})")
        elif result["vanilla"] and ota_gapps_status == "absent" \
                and not result["rss_filename"]:
            # Clean vanilla-only: OTA definitively has no GAPPS build
            # and RSS produced no (withheld) GAPPS pick either.
            van = result["vanilla"]
            new_nogapps.setdefault(codename, {})[ver] = {
                "filename": van["filename"],
                "url": van["url"],
                "rss_kept": bool(result["rss_filename"]),
            }
            counts["vanilla"] += 1
        elif ota_gapps_status == "error" or rss_dead:
            counts["failed"] += 1
            failed_list.append(f"{codename}/{ver}")
            if keep_existing(codename, ver):
                counts["kept"] += 1
        else:
            # Clean negative (sources reachable, nothing published) or
            # an ambiguous withheld state: never drop embedded data.
            if keep_existing(codename, ver):
                counts["kept"] += 1
            else:
                counts["absent"] += 1
        if i % 50 == 0:
            print(f"  {i}/{total}", flush=True)

    # Carry over entries for combos no longer in the device DB.
    combo_set = set(combos)
    orphans = 0
    for source, target in ((old_rom, new_rom), (old_url, new_url),
                           (old_nogapps, new_nogapps)):
        for codename, vers in source.items():
            for ver in vers:
                if (codename, ver) not in combo_set:
                    target.setdefault(codename, {})[ver] = vers[ver]
                    orphans += 1
    if orphans:
        print(f"carried over {orphans} entries for combos no longer "
              "in the device DB")

    print(f"resolved: {counts['resolved']}, vanilla-only: "
          f"{counts['vanilla']}, kept existing: {counts['kept']} "
          f"(conflicts: {counts['conflicted']}, network failures: "
          f"{counts['failed']}), absent: {counts['absent']}")
    for c in conflict_list:
        print(f"  CONFLICT withheld: {c}")
    for f in failed_list:
        print(f"  FAILED (network) kept existing value: {f}")

    if total and counts["failed"] / total > ABORT_FRACTION:
        print(f"error: {counts['failed']}/{total} combos failed due to "
              "network errors (>20%); leaving the file untouched",
              file=sys.stderr)
        return 1

    new_html = html
    for name, data in (("ROM", new_rom), ("ROMURL", new_url),
                       ("NOGAPPS", new_nogapps)):
        m = BLOCK_RE[name].search(new_html)
        new_html = BLOCK_RE[name].sub(
            lambda _, d=data: m.group(1) + dump(d) + m.group(3),
            new_html, count=1)

    # Validate before writing: markers intact, JSON parses, and nothing
    # outside the three blocks changed.
    try:
        for name in BLOCKS:
            extract(new_html, name)
    except ValueError as e:
        print(f"error: rebuilt file failed validation: {e}; "
              "leaving the file untouched", file=sys.stderr)
        return 1

    def outside(text):
        for name in ("ROM", "ROMURL", "NOGAPPS"):
            text = BLOCK_RE[name].sub(
                lambda mo: mo.group(1) + mo.group(3), text, count=1)
        return text

    if outside(new_html) != outside(html):
        print("error: content outside the ROM blocks changed; "
              "leaving the file untouched", file=sys.stderr)
        return 1
    js = check_js(new_html)
    print(f"JS syntax check: {js}")
    if js.startswith("script #"):
        print("error: rebuilt file failed the JS check; "
              "leaving the file untouched", file=sys.stderr)
        return 1

    if new_html == html:
        print("no change")
        return 0
    with open(index_path, "w", encoding="utf-8") as fh:
        fh.write(new_html)
    print(f"{index_path} updated")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
