#!/usr/bin/env python3
"""Build "Sample Explorer.html" inside a Splice folder.

Usage:  python3 build.py ~/Splice [another/Splice/folder ...]

Optional. index.html already works on its own through its "Open folder"
button. This script instead bakes an index into a copy of the page, so it
opens instantly with no folder prompt and uses the richer metadata (BPM, key,
tags, type) from the Splice desktop app's local database, which is opened
read-only. It scans the folder for audio files, computes a small waveform for
each .wav, and writes one self-contained HTML file into the folder. Files the
database does not know fall back to metadata guessed from their names.
Re-run it after downloading new samples.

The database location is the macOS one. On other systems the script still
works, using file names only.
"""
import datetime
import glob
import json
import os
import re
import sqlite3
import struct
import sys
from array import array

HERE = os.path.dirname(os.path.abspath(__file__))
DB_GLOB = os.path.expanduser(
    "~/Library/Application Support/com.splice.Splice/users/default/*/sounds.db")
OUT_NAME = "Sample Explorer.html"
PEAKS = 56
FLATS = {"db": "c#", "eb": "d#", "gb": "f#", "ab": "g#", "bb": "a#"}


def load_db():
    """Return {relative path under the Splice folder: metadata dict}."""
    meta = {}
    dbs = sorted(glob.glob(DB_GLOB), key=os.path.getsize)  # biggest last, so it wins
    for db in dbs:
        try:
            con = sqlite3.connect("file:%s?mode=ro" % db, uri=True)
            con.row_factory = sqlite3.Row
            packs = {r["uuid"]: r for r in con.execute("select * from packs")}
            for r in con.execute("select * from samples"):
                lp = r["local_path"] or ""
                if "/sounds/packs/" not in lp:   # the Splice folder itself can have any name
                    continue
                rel = "sounds/packs/" + lp.split("/sounds/packs/", 1)[1]
                pack = packs.get(r["pack_uuid"])
                meta[rel] = {
                    "b": r["bpm"] or 0,
                    "k": (r["audio_key"] or "").lower(),
                    "m": {"min": "minor"}.get(r["chord_type"] or "", r["chord_type"] or ""),
                    "d": (r["duration"] or 0) / 1000.0,
                    "t": r["sample_type"] or "",
                    "g": [t.strip() for t in (r["tags"] or "").split(",") if t.strip()],
                    "pk": (pack["name"] if pack else "") or "",
                    "pg": (pack["genre"] if pack else "") or "",
                    "pv": r["provider_name"] or "",
                    "pu": pack_path(pack),
                    "dt": (r["purchased_at"] or "")[:10],
                }
            con.close()
        except sqlite3.Error as e:
            print("  could not read %s: %s" % (db, e))
    return meta


def pack_path(pack):
    """<provider>/<pack> as used in the pack's web address on splice.com, or ''."""
    if not pack or not pack["permalink"] or not pack["provider_name"]:
        return ""
    return re.sub(r"[^a-z0-9]+", "-", pack["provider_name"].lower()).strip("-") + "/" + pack["permalink"]


def guess_from_name(rel):
    """Fallback metadata for files the Splice database does not know."""
    stem = os.path.splitext(os.path.basename(rel))[0]
    out = {"b": 0, "k": "", "m": "", "d": 0, "t": "", "g": [], "pk": "", "pg": "",
           "pv": "", "pu": "", "dt": ""}
    for mo in re.finditer(r"(?<![0-9A-Za-z])(\d{2,3})(?:bpm)?(?![0-9])", stem, re.I):
        v = int(mo.group(1))
        if 50 <= v <= 220:
            out["b"] = v
            break
    mo = re.search(r"(?:^|[_\-\s])([A-G][#b]?)(maj|min|m)?$", stem)
    if mo:
        k = mo.group(1).lower()
        out["k"] = FLATS.get(k, k)
        out["m"] = {"maj": "major", "min": "minor", "m": "minor"}.get(mo.group(2) or "", "")
    parts = rel.split("/")
    if len(parts) > 2 and parts[0] == "sounds" and parts[1] == "packs":
        out["pk"] = parts[2]
    low = rel.lower()
    out["t"] = "oneshot" if re.search(r"one[_\- ]?shot", low) else ("loop" if out["b"] else "")
    return out


def wav_info(path):
    """Return (duration seconds, hex peak string) or (0, '') if unreadable."""
    try:
        with open(path, "rb") as f:
            head = f.read(12)
            if head[:4] != b"RIFF" or head[8:12] != b"WAVE":
                return 0, ""
            fmt = None
            while True:
                ch = f.read(8)
                if len(ch) < 8:
                    return 0, ""
                cid, size = ch[:4], struct.unpack("<I", ch[4:])[0]
                if cid == b"fmt ":
                    fmt = f.read(size)
                    if size % 2:
                        f.read(1)
                elif cid == b"data":
                    start = f.tell()
                    break
                else:
                    f.seek(size + (size % 2), 1)
            if not fmt:
                return 0, ""
            tag, chans, rate = struct.unpack("<HHI", fmt[:8])
            bits = struct.unpack("<H", fmt[14:16])[0]
            if tag == 0xFFFE and len(fmt) >= 26:
                tag = struct.unpack("<H", fmt[24:26])[0]
            bps = bits // 8
            frame = bps * chans
            if not frame or not rate:
                return 0, ""
            size = min(size, os.path.getsize(path) - start)
            frames = size // frame
            if frames <= 0:
                return 0, ""
            dur = frames / rate
            vals = []
            seg = max(1, frames // PEAKS)
            take = min(seg, 512)
            for i in range(PEAKS):
                f.seek(start + (i * frames // PEAKS) * frame)
                buf = f.read(take * frame)
                if not buf:
                    vals.append(0.0)
                    continue
                if tag == 3 and bps == 4:
                    n = len(buf) // 4
                    fl = struct.unpack("<%df" % n, buf[:n * 4])
                    vals.append(min(1.0, max(abs(x) for x in fl)))
                elif bps == 1:
                    vals.append(max(abs(b - 128) for b in buf) / 128.0)
                else:
                    top = array("b", buf[bps - 1::bps])  # most significant byte
                    vals.append(max(max(top), -min(top)) / 128.0)
            mx = max(vals) or 1.0
            return dur, "".join("%x" % min(15, int(round(v / mx * 15))) for v in vals)
    except (OSError, struct.error):
        return 0, ""


def build(root, meta, template):
    root = os.path.abspath(root)
    samples = []
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for name in sorted(fn):
            if not name.lower().endswith((".wav", ".aif", ".aiff", ".mp3", ".flac", ".m4a")):
                continue
            if name.startswith("."):
                continue
            full = os.path.join(dp, name)
            rel = os.path.relpath(full, root)
            m = dict(meta.get(rel) or guess_from_name(rel))
            dur, peaks = wav_info(full) if name.lower().endswith(".wav") else (0, "")
            if dur:
                m["d"] = dur
            m["d"] = round(m["d"], 2)
            m["w"] = peaks
            m["p"] = rel
            if not m["t"]:
                m["t"] = "loop" if m["b"] else "oneshot"
            samples.append(m)
    data = {
        "built": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "samples": samples,
    }
    blob = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    out = os.path.join(root, OUT_NAME)
    with open(out, "w", encoding="utf-8") as f:
        f.write(template.replace("/*__DATA__*/null", blob))
    known = sum(1 for s in samples if s["p"] in meta)
    print("%s\n  %d samples (%d with Splice metadata), %.0f KB" % (
        out, len(samples), known, os.path.getsize(out) / 1024))


def main():
    roots = sys.argv[1:]
    if not roots:
        sys.exit(__doc__)
    with open(os.path.join(HERE, "index.html"), encoding="utf-8") as f:
        template = f.read()
    meta = load_db()
    print("Splice database: %d samples" % len(meta))
    for r in roots:
        if os.path.isdir(r):
            build(r, meta, template)
        else:
            print("not a folder, skipped: %s" % r)


if __name__ == "__main__":
    main()
