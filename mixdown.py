#!/usr/bin/env python3
"""Render Sample Explorer groups to MP3, so you can send them to someone.

Usage:
  python3 mixdown.py --root ~/Splice --data groups.json [--out DIR] [--seconds 45] [group name ...]

  --root     your Splice folder (the one containing "sounds")
  --data     the groups file: sample-explorer-data.json from your save folder,
             or a file made with the Export button
             (default: <root>/presets/sample-explorer-data.json)
  --out      where the MP3s go (default: ./mixdowns)
  --seconds  roughly how long each mix should be (default 45); it is rounded
             up to a whole number of 4-bar phrases
  names      only render groups whose name contains one of these words

Each group is mixed the way the page plays it: loops are stretched to the
group's tempo without changing pitch and repeated, one-shots retrigger every
bar. Needs ffmpeg on your PATH.
"""
import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build  # noqa: E402  (metadata helpers shared with the index builder)

RATE = 44100


def fold(bpm, target):
    """Double or halve bpm until it is close to target, like the page does."""
    while bpm < target / 1.42:
        bpm *= 2
    while bpm > target * 1.42:
        bpm /= 2
    return bpm


def chain(index, meta, dur, tempo, total):
    """ffmpeg filter chain for one layer; returns (filter text, description)."""
    bar = 240.0 / tempo
    head = "[%d:a]aresample=%d,aformat=channel_layouts=stereo" % (index, RATE)
    bpm = meta["b"]
    if meta["t"] == "loop" and bpm and dur:
        bars = max(1, round(dur * bpm / 240.0))
        length = bars * 240.0 / bpm                    # the loop's musical length, in its own tempo
        rate = tempo / fold(bpm, tempo)
        out_len = length / rate
        f = "%s,apad=whole_dur=%.6f,atrim=duration=%.6f" % (head, length, length)
        if abs(rate - 1) > 0.0005:
            f += ",atempo=%.6f" % rate
        f += ",atrim=duration=%.6f,asetpts=N/SR/TB" % out_len
        note = "%g bpm loop, %d bar%s" % (bpm, bars, "" if bars == 1 else "s")
        if abs(rate - 1) > 0.0005:
            note += ", stretched %+.0f%%" % ((rate - 1) * 100)
    elif meta["t"] == "loop":
        out_len = dur or bar * 4
        f = "%s,atrim=duration=%.6f,asetpts=N/SR/TB" % (head, out_len)
        note = "loop, free tempo"
    else:
        out_len = bar
        f = "%s,apad=whole_dur=%.6f,atrim=duration=%.6f,asetpts=N/SR/TB" % (head, bar, bar)
        note = "one-shot, every bar"
    size = int(math.ceil(out_len * RATE)) + 8
    f += ",aloop=loop=-1:size=%d,atrim=duration=%.6f" % (size, total)
    return f, note


def render(group, root, db, out_dir, seconds):
    layers = []
    for rel in group.get("items", []):
        path = os.path.join(root, rel)
        if not os.path.exists(path):
            print("   missing, skipped: %s" % rel)
            continue
        meta = dict(db.get(rel) or build.guess_from_name(rel))
        dur, _ = build.wav_info(path)
        dur = dur or meta.get("d") or 0
        if not meta.get("t"):
            meta["t"] = "loop" if meta.get("b") else "oneshot"
        layers.append((path, meta, dur))
    if not layers:
        print("   nothing to render")
        return None
    tempo = group.get("bpm") or next((m["b"] for _, m, _ in layers if m["t"] == "loop" and m["b"]), 0) or 90
    phrase = 4 * 240.0 / tempo
    total = max(1, math.ceil(seconds / phrase)) * phrase
    parts, labels, notes = [], [], []
    for i, (path, meta, dur) in enumerate(layers):
        f, note = chain(i, meta, dur, tempo, total)
        parts.append("%s,volume=%.4f[a%d]" % (f, 1.0 / math.sqrt(len(layers)), i))
        labels.append("[a%d]" % i)
        notes.append("%s (%s)" % (os.path.basename(path), note))
    graph = ";".join(parts) + ";%samix=inputs=%d:normalize=0:duration=longest,alimiter=limit=0.94,afade=t=in:d=0.02,afade=t=out:st=%.3f:d=2.5[out]" % (
        "".join(labels), len(layers), total - 2.5)
    name = re.sub(r'[\\/:*?"<>|]+', " ", group.get("name") or "Group").strip() or "Group"
    out = os.path.join(out_dir, "%s - %g bpm.mp3" % (name, tempo))
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y"]
    for path, _, _ in layers:
        cmd += ["-i", path]
    cmd += ["-filter_complex", graph, "-map", "[out]", "-t", "%.3f" % total, "-c:a", "libmp3lame", "-b:a", "192k",
            "-metadata", "title=%s" % name, "-metadata", "comment=%s" % " + ".join(n.split(" (")[0] for n in notes), out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        print("   ffmpeg failed: %s" % r.stderr.strip()[-400:])
        return None
    print("   %s  (%.0fs at %g bpm)" % (out, total, tempo))
    for n in notes:
        print("      %s" % n)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--data")
    ap.add_argument("--out", default="mixdowns")
    ap.add_argument("--seconds", type=float, default=45)
    ap.add_argument("names", nargs="*")
    a = ap.parse_args()
    if not shutil.which("ffmpeg"):
        sys.exit("ffmpeg is not installed. On a Mac: brew install ffmpeg")
    root = os.path.abspath(os.path.expanduser(a.root))
    data = os.path.expanduser(a.data) if a.data else os.path.join(root, "presets", "sample-explorer-data.json")
    if not os.path.exists(data):
        sys.exit("No groups file at %s. Pass --data with your sample-explorer-data.json or an exported file." % data)
    with open(data, encoding="utf-8") as f:
        groups = json.load(f).get("groups", [])
    if a.names:
        groups = [g for g in groups if any(n.lower() in (g.get("name") or "").lower() for n in a.names)]
    if not groups:
        sys.exit("No matching groups.")
    out_dir = os.path.abspath(os.path.expanduser(a.out))
    os.makedirs(out_dir, exist_ok=True)
    db = build.load_db()
    done = 0
    for g in groups:
        print("%s" % (g.get("name") or "Group"))
        done += bool(render(g, root, db, out_dir, a.seconds))
    print("%d of %d groups rendered to %s" % (done, len(groups), out_dir))


if __name__ == "__main__":
    main()
