#!/usr/bin/env python3
"""
scales.py - find and dump the APC64 scale table from a firmware image.

The firmware stores each musical scale as a precomputed note-map: the ascending
list of every allowed MIDI note from 0..127 for that scale (Chromatic = all 128
bytes 00..7f; a 7-note scale = ~75 bytes; a pentatonic = ~54). An index table of
{ptr:u32, len:u32} entries points at each note-map.

This tool auto-locates that index table (no hardcoded offsets, so it survives
firmware revisions): it scans for a run of {ptr, len} entries whose pointers hit
a contiguous blob of strictly-ascending note arrays. It then prints each scale's
note set (octave-0 pitch classes) and length.

  python3 scales.py UpdateImage.rbin        # dump all scales
  python3 scales.py UpdateImage.rbin --raw  # also print every note-map byte

Editing scales (patch workflow): change a note-map's bytes in place (keep the
same length) and repack with rbin.py - the per-region CRC is recomputed, so the
device's integrity check still passes. Adding scales or changing a length means
rewriting the blob + its index entries + the count. (Whether the device's secure
boot accepts a modified image is a separate, hardware-only question.)
"""
import sys
import os
import struct
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rbin  # noqa: E402

PC_NAMES = {0: "C", 1: "C#", 2: "D", 3: "D#", 4: "E", 5: "F",
            6: "F#", 7: "G", 8: "G#", 9: "A", 10: "A#", 11: "B"}

# signature (octave-0 pitch classes) -> scale name, for labeling
KNOWN = {
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11): "Chromatic",
    (0, 2, 4, 5, 7, 9, 11): "Major",
    (0, 2, 3, 5, 7, 8, 10): "Minor",
    (0, 2, 3, 5, 7, 9, 10): "Dorian",
    (0, 1, 3, 5, 7, 8, 10): "Phrygian",
    (0, 2, 4, 6, 7, 9, 11): "Lydian",
    (0, 2, 4, 5, 7, 9, 10): "Mixolydian",
    (0, 1, 3, 5, 6, 8, 10): "Locrian",
    (0, 2, 3, 5, 7, 8, 11): "HarmMinor",
    (0, 2, 3, 5, 7, 9, 11): "MelodicMinor",
    (0, 3, 5, 6, 7, 10): "Blues",
    (0, 2, 4, 7, 9): "MajPentatonic",
    (0, 3, 5, 7, 10): "MinPentatonic",
    (0, 1, 4, 5, 7, 8, 11): "DoubleHarm",
    (0, 2, 3, 6, 7, 8, 11): "HungarianMin",
    (0, 2, 4, 6, 8, 10): "WholeTone",
}


def load_image(path):
    raw = open(path, "rb").read()
    blocks = rbin.parse(raw)
    segs = []  # (load_addr, bytes)
    for b in blocks:
        for r in b["regions"]:
            seg = raw[b["file_off"] + r["data_off"]:
                      b["file_off"] + r["data_off"] + r["stored_len"]]
            segs.append((r["load_addr"], seg))
    return segs


def read_at(segs, va, length):
    for load, seg in segs:
        if load <= va < load + len(seg):
            o = va - load
            return seg[o:o + length]
    return None


def is_ascending_notes(b):
    return len(b) >= 4 and all(0 <= x <= 127 for x in b) and all(b[i] < b[i + 1] for i in range(len(b) - 1))


def find_index_table(segs):
    """Return list of (ptr, length) for the scale index table, or []."""
    for load, seg in segs:
        for o in range(0, len(seg) - 7, 4):
            # candidate run of {ptr,len}
            entries = []
            oo = o
            while oo + 8 <= len(seg):
                ptr, ln = struct.unpack_from("<II", seg, oo)
                if not (1 <= ln <= 128):
                    break
                arr = read_at(segs, ptr, ln)
                if arr is None or not is_ascending_notes(arr):
                    break
                entries.append((ptr, ln))
                oo += 8
            if len(entries) >= 8:   # a real scale table has many
                return entries
    return []


def main(argv=None):
    p = argparse.ArgumentParser(description="dump APC64 scale table")
    p.add_argument("image")
    p.add_argument("--raw", action="store_true")
    args = p.parse_args(argv)
    segs = load_image(args.image)
    table = find_index_table(segs)
    if not table:
        print("scale index table not found")
        return 1
    print(f"scale index table: {len(table)} entries "
          f"(the firmware precomputes each scale type for all 12 root keys)\n")
    for i, (ptr, ln) in enumerate(table):
        arr = read_at(segs, ptr, ln)
        root = arr[0] % 12
        intervals = tuple(sorted(set((x - root) % 12 for x in arr)))
        name = KNOWN.get(intervals, "?")
        notes = " ".join(PC_NAMES[(root + iv) % 12] for iv in intervals)
        print(f"  [{i:3}] 0x{ptr:08x}  len {ln:3}  key {PC_NAMES[root]:2} "
              f"{name:14} {{{notes}}}")
        if args.raw:
            print("        " + " ".join(f"{x:02x}" for x in arr))
    print("\nedit a note-map in place (same length) and repack with rbin.py to patch a scale.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
