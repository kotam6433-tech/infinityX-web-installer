#!/usr/bin/env python3
"""Resolve the newest GAPPS ROM zip for an Infinity X device.

Usage:
    python3 update_roms.py <codename> <version> [--json]

Given a device codename and Android version (17 / 16 / 15), return the
filename of the newest GAPPS build.

CHANGE (2026-11-24): the official OTA metadata is now the PRIMARY source;
the SourceForge RSS resolver is kept as a cross-check. Previously this
tool inferred the newest file from RSS alone, which forced it to withhold
11 combos whose folders mix non-standard GAPPS names and could not see
builds whose folders are empty/misnamed on SourceForge (sweet/15 lives
under an uppercase GAPPS/ folder; 7 Pixel /15 gapps folders are empty).

Data sources:
  1. PRIMARY — official OTA metadata in the ProjectInfinity-X/
     official_devices repo, per branch (17 -> "17", 16 -> "16",
     15 -> "master"):
       https://raw.githubusercontent.com/ProjectInfinity-X/
         official_devices/<branch>/gapps/<codename>.json
     response[0] carries filename, download (official URL), md5, size.
  2. CROSS-CHECK — SourceForge RSS feed for
     files/<codename>/<version>/gapps/ (with the folder HTML as fallback),
     parsed with the filename rules below.

Combination rules (same as the 2026-11-24 map rebuild):
  - The RSS pick only counts when the folder contains no unparsed GAPPS
    names and the pubDate cross-check does not disagree — the original
    resolver's withhold rules. A withheld RSS pick is treated as "no RSS
    pick" (this is how marble/17 resolves: RSS sees only the parseable
    4.0 because the true 4.1/4.2 files use a mixed-case -GAPPS-Official
    suffix, so RSS is withheld and the OTA pick stands).
  - OTA and RSS agree        -> pick, provenance "confirmed"
  - OTA and RSS DISAGREE     -> WITHHOLD (ok=False, provenance "conflict";
                                both filenames are reported for review).
                                Note: in the 2026-11-24 rebuild all 4
                                conflicts had a NEWER file on RSS, i.e.
                                the OTA JSON lagged — still withheld.
  - OTA only                 -> pick, provenance "ota"
  - RSS only                 -> pick, provenance "rss"
  - Neither                  -> check vanilla/<codename>.json on the
                                branch; if present the combo is reported
                                as vanilla-only (ok=False, "vanilla" set).

Filename rule (two date formats exist in the wild):
    Project_Infinity-X-<romver>-<codename>-<DD.MM.YYYY>-GAPPS-OFFICIAL.zip
    Project_Infinity-X-<romver>-<codename>-<YYYYMMDD>-<HHMM>-GAPPS-OFFICIAL.zip
The dotted format is used by current builds; the timestamp format by the
Android 15 era (ROM 2.x) and some current maintainers, so both must parse
or the resolver silently misses the true newest file.
Newest = highest ROM version tuple, then newest build date.  When RSS
pubDates are available the pick is cross-checked against them and any
disagreement is reported in the result (field ``pubdate_agrees``).

Standard library only.
"""

import json
import re
import sys
import time
import urllib.request
import urllib.error
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

PROJECT = "infinity-x"
RAW_BASE = ("https://raw.githubusercontent.com/ProjectInfinity-X/"
            "official_devices")
BRANCH_FOR_VERSION = {"17": "17", "16": "16", "15": "master"}
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
TIMEOUT = 60
RETRIES = 3

# Standard patterns; codename captured so odd names still parse.
# Groups: 1=romver, 2=codename, 3-5=DD MM YYYY (dotted format),
#         6-8=YYYY MM DD, 9-10=HH MM (timestamp format, time optional).
NAME_RE = re.compile(
    r"^Project_Infinity-X-(\d+(?:\.\d+)*)-(.+)-"
    r"(?:(\d{2})\.(\d{2})\.(\d{4})"
    r"|(\d{4})(\d{2})(\d{2})(?:-(\d{2})(\d{2}))?)"
    r"-GAPPS-OFFICIAL\.zip$"
)
# Loose pattern used only to inventory non-standard names in a folder.
LOOSE_RE = re.compile(r"[A-Za-z0-9._-]*GAPPS[A-Za-z0-9._-]*\.zip")


def folder_path(codename, version):
    return f"/{codename}/{version}/gapps"


def folder_url(codename, version):
    return ("https://sourceforge.net/projects/infinity-x/files"
            f"{folder_path(codename, version)}/")


def rss_url(codename, version):
    return ("https://sourceforge.net/projects/infinity-x/rss?path="
            f"{folder_path(codename, version)}")


def fetch(url):
    """GET with browser UA and retries. Returns (text, error_str)."""
    last_err = None
    for attempt in range(RETRIES):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                return resp.read().decode("utf-8", "replace"), None
        except Exception as e:  # noqa: BLE001 - report whatever happened
            last_err = f"{type(e).__name__}: {e}"
            if attempt < RETRIES - 1:
                time.sleep(3 * (attempt + 1))
    return None, last_err


def fetch_ota(codename, version, kind="gapps"):
    """Fetch official OTA metadata (kind = 'gapps' or 'vanilla').

    Returns (entry, status): entry is response[0] (dict) or None;
    status is 'ok', 'absent' (HTTP 404) or 'error'.
    """
    branch = BRANCH_FOR_VERSION.get(str(version))
    if branch is None:
        return None, "error"
    url = f"{RAW_BASE}/{branch}/{kind}/{codename}.json"
    for attempt in range(RETRIES):
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8", "replace"))
                resp_list = data.get("response") or []
                return (resp_list[0] if resp_list else None), "ok"
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None, "absent"
            if attempt < RETRIES - 1:
                time.sleep(3 * (attempt + 1))
        except Exception:  # noqa: BLE001
            if attempt < RETRIES - 1:
                time.sleep(3 * (attempt + 1))
    return None, "error"


def parse_name(name, codename):
    """Parse a candidate filename.

    Returns dict with keys name, romver (tuple), date (datetime) or None
    fields when the name does not follow the standard pattern.
    """
    m = NAME_RE.match(name)
    if not m:
        return None
    g = m.groups()
    romver_s, name_codename = g[0], g[1]
    if name_codename != codename:
        # Folder RSS can leak sibling paths; also allow case-only mismatch
        # but flag it so callers can decide.
        if name_codename.lower() != codename.lower():
            return None
    try:
        if g[2] is not None:  # dotted DD.MM.YYYY
            dd, mm, yyyy = int(g[2]), int(g[3]), int(g[4])
            hh = mi = 0
        else:  # timestamp YYYYMMDD[-HHMM]
            yyyy, mm, dd = int(g[5]), int(g[6]), int(g[7])
            hh = int(g[8]) if g[8] else 0
            mi = int(g[9]) if g[9] else 0
        date = datetime(yyyy, mm, dd, hh, mi, tzinfo=timezone.utc)
    except ValueError:
        return None
    romver = tuple(int(p) for p in romver_s.split("."))
    return {"name": name, "romver": romver, "date": date,
            "codename_in_name": name_codename}


def candidates_from_rss(xml_text, codename):
    """Extract candidate entries from an RSS document.

    Returns (candidates, loose_names) where candidates are parse_name()
    dicts augmented with 'pubdate' (datetime or None), and loose_names are
    GAPPS zip filenames that did not match the standard pattern.
    """
    cands, loose = [], []
    root = ET.fromstring(xml_text)
    for item in root.iter("item"):
        title_el = item.find("title")
        if title_el is None or not title_el.text:
            continue
        path = title_el.text.strip()
        name = path.rsplit("/", 1)[-1]
        if not name.endswith(".zip") or "GAPPS" not in name:
            continue
        pubdate = None
        pd_el = item.find("pubDate")
        if pd_el is not None and pd_el.text:
            try:
                pubdate = parsedate_to_datetime(pd_el.text.strip())
                if pubdate is not None and pubdate.tzinfo is None:
                    pubdate = pubdate.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                pubdate = None
        parsed = parse_name(name, codename)
        if parsed:
            parsed["pubdate"] = pubdate
            cands.append(parsed)
        else:
            loose.append(name)
    return cands, loose


def candidates_from_html(html_text, codename):
    """Extract candidate entries from a folder listing page (no pubDates)."""
    cands, loose = [], []
    seen = set()
    for name in LOOSE_RE.findall(html_text):
        if name in seen:
            continue
        seen.add(name)
        parsed = parse_name(name, codename)
        if parsed:
            parsed["pubdate"] = None
            cands.append(parsed)
        else:
            loose.append(name)
    return cands, loose


def pick_newest(cands):
    """Newest = max by (romver tuple, build date)."""
    if not cands:
        return None
    return max(cands, key=lambda c: (c["romver"], c["date"]))


def resolve_rss(codename, version):
    """The original RSS-based resolution. Returns (pick_name, info dict)."""
    info = {"source": None, "candidates": [], "loose_names": [],
            "pubdate_agrees": None, "errors": []}
    cands, loose, source = [], [], None

    xml_text, err = fetch(rss_url(codename, version))
    if xml_text:
        try:
            cands, loose = candidates_from_rss(xml_text, codename)
            source = "rss"
        except ET.ParseError as e:
            info["errors"].append(f"rss parse: {e}")
    else:
        info["errors"].append(f"rss fetch: {err}")

    if not cands:
        html_text, err = fetch(folder_url(codename, version))
        if html_text:
            h_cands, h_loose = candidates_from_html(html_text, codename)
            if h_cands:
                cands, loose, source = h_cands, h_loose, "html"
            else:
                loose = loose or h_loose
        else:
            info["errors"].append(f"html fetch: {err}")

    info["source"] = source
    info["candidates"] = sorted(c["name"] for c in cands)
    info["loose_names"] = sorted(set(loose))
    pick = pick_newest(cands)
    if pick:
        dated = [c for c in cands if c.get("pubdate")]
        if dated:
            by_pubdate = max(dated, key=lambda c: c["pubdate"])
            info["pubdate_agrees"] = (by_pubdate["name"] == pick["name"])
        return pick["name"], info
    return None, info


def resolve(codename, version):
    """Resolve the newest GAPPS zip filename for codename/version.

    OTA metadata is primary; the RSS resolver cross-checks it (see the
    module docstring for the combination rules). Returns a result dict;
    never raises for network/parse problems — inspect result['ok'] and
    result['error'].
    """
    result = {
        "codename": codename,
        "version": str(version),
        "folder_url": folder_url(codename, version),
        "source": None,
        "candidates": [],
        "loose_names": [],
        "pick": None,
        "pubdate_agrees": None,
        "ok": False,
        "error": None,
        # OTA-primary fields (added 2026-11-24):
        "provenance": None,   # confirmed | ota | rss | conflict | None
        "ota_filename": None,
        "rss_filename": None,
        "rss_withheld": None,
        "url": None,
        "md5": None,
        "size": None,
        "vanilla": None,
    }

    ota, ota_status = fetch_ota(codename, version, "gapps")
    if ota:
        result["ota_filename"] = ota.get("filename")

    rss_pick, rss_info = resolve_rss(codename, version)
    result["source"] = rss_info["source"]
    result["candidates"] = rss_info["candidates"]
    result["loose_names"] = rss_info["loose_names"]
    result["pubdate_agrees"] = rss_info["pubdate_agrees"]
    result["rss_filename"] = rss_pick
    # Apply the original withhold rules to the RSS side: unparsed GAPPS
    # names in the folder, or a pubDate disagreement, mean the RSS pick
    # is not trustworthy enough to confirm or contradict the OTA pick.
    if rss_pick and rss_info["loose_names"]:
        result["rss_withheld"] = ("unparsed GAPPS names in folder: "
                                  + ", ".join(rss_info["loose_names"]))
        rss_pick = None
    elif rss_pick and rss_info["pubdate_agrees"] is False:
        result["rss_withheld"] = "pubDate cross-check disagrees"
        rss_pick = None

    if ota and rss_pick:
        if ota.get("filename") == rss_pick:
            result["provenance"] = "confirmed"
            result["pick"] = ota.get("filename")
            result["url"] = ota.get("download")
            result["md5"] = ota.get("md5")
            result["size"] = ota.get("size")
            result["ok"] = True
        else:
            result["provenance"] = "conflict"
            result["error"] = (
                f"OTA/RSS disagreement (withheld for review): "
                f"ota={ota.get('filename')} rss={rss_pick}")
    elif ota:
        result["provenance"] = "ota"
        result["pick"] = ota.get("filename")
        result["url"] = ota.get("download")
        result["md5"] = ota.get("md5")
        result["size"] = ota.get("size")
        result["ok"] = True
    elif rss_pick:
        result["provenance"] = "rss"
        result["pick"] = rss_pick
        result["url"] = (folder_url(codename, version)
                         + rss_pick + "/download")
        result["ok"] = True
    else:
        vanilla, _vstatus = fetch_ota(codename, version, "vanilla")
        if vanilla:
            result["vanilla"] = {
                "filename": vanilla.get("filename"),
                "url": vanilla.get("download"),
            }
            result["error"] = ("no GAPPS build published for this combo; "
                               "vanilla only")
        else:
            errs = rss_info["errors"]
            if ota_status == "error":
                errs = ["ota fetch: error"] + errs
            result["error"] = "; ".join(errs) if errs else \
                "no GAPPS build found in OTA metadata or SourceForge folder"
    return result


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        print(__doc__)
        return 2
    codename, version = args
    result = resolve(codename, version)
    if "--json" in argv:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        if result["ok"]:
            print(result["pick"])
            print(f"# source={result['source']} "
                  f"provenance={result['provenance']} "
                  f"candidates={len(result['candidates'])} "
                  f"pubdate_agrees={result['pubdate_agrees']}",
                  file=sys.stderr)
        else:
            print(f"ERROR: {result['error']}", file=sys.stderr)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
