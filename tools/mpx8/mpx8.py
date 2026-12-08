#!/usr/bin/env python3
"""
mpx8.py - inspect and unpack the Akai MPX8 firmware update (MPX8_UPD.DAT).

The MPX8 (Medeli OEM, "A2" sound chip, external 8 Mbit NOR flash) ships an
unencrypted update: a 256-byte header, a 1 MB flash payload, and a "1MB.ini"
flash-programming trailer. Integrity is a plain 32-bit byte-sum of the payload.

  mpx8.py info     MPX8_UPD.DAT              # header, container fields, verify checksum
  mpx8.py flash    MPX8_UPD.DAT flash.bin    # write the 1 MB payload
  mpx8.py samples  MPX8_UPD.DAT outdir/      # extract the factory sample bank to WAVs

Sample-bank decoding is from the reverse-engineering by a separate session;
sample rate (44.1 kHz) is assumed from the firmware's WAV template, unconfirmed.
You supply the firmware (download the updater from Akai); nothing vendor is shipped.
"""
import sys
import os
import struct
import wave
import argparse

HDR_FIELDS_OFF = 0xF0


def parse(data):
    off, size, cksum, unk = struct.unpack_from("<IIII", data, HDR_FIELDS_OFF)
    payload = data[off:off + size]
    return dict(off=off, size=size, cksum=cksum, unk=unk, payload=payload,
                computed=sum(payload) & 0xFFFFFFFF,
                trailer=data[off + size:])


def cmd_info(a):
    data = open(a.dat, "rb").read()
    p = parse(data)
    print(f"{a.dat}: {len(data)} bytes")
    hdr = data[:0x100]
    for s in (b"Medeli", b"AKAI MPX8", b"V1.1.01", b"20130609", b"A2_ISP.BIN", b"1MB.ini"):
        if s in hdr:
            print(f"  header: {s.decode()}")
    print(f"  payload: offset 0x{p['off']:x}  size 0x{p['size']:x}  "
          f"trailer {len(p['trailer'])} bytes (1MB.ini flash script)")
    ok = p["computed"] == p["cksum"]
    print(f"  checksum: stored 0x{p['cksum']:08X}  computed 0x{p['computed']:08X}  "
          f"[{'OK' if ok else 'MISMATCH'}]   field4=0x{p['unk']:x}")
    return 0 if ok else 1


def cmd_flash(a):
    data = open(a.dat, "rb").read()
    p = parse(data)
    open(a.out, "wb").write(p["payload"])
    print(f"wrote {len(p['payload'])} bytes to {a.out} "
          f"(byte-sum 0x{p['computed']:08X})")
    return 0


def _ptrs(d, a):
    """Pointer list: u32 word-addresses (flash byte = value*2), ending when the
    high half-word is no longer 3."""
    r = []
    a += 2
    while a + 4 <= len(d):
        v = struct.unpack_from("<I", d, a)[0]
        if v >> 16 != 3:
            return r
        r.append(v * 2)
        a += 4
    return r


def _wav(path, pcm, rate=44100):
    with wave.open(path, "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(rate)
        f.writeframes(pcm)


def cmd_samples(a):
    data = open(a.dat, "rb").read()
    d = parse(data)["payload"]        # work on the 1 MB flash image
    os.makedirs(a.outdir, exist_ok=True)
    nb = d.find(b"808 Kick")
    names = [d[nb + 8 * k:nb + 8 * k + 8].rstrip(b"\0").decode("latin1")
             for k in range(21)] if nb != -1 else []
    groups = [("A", list(dict.fromkeys(_ptrs(d, 0x7022C)))),
              ("B", _ptrs(d, 0x7028C))]
    lo, hi = None, 0
    n = 0
    for grp, lst in groups:
        for i, r in enumerate(lst):
            if r + 22 > len(d):
                continue
            w = struct.unpack_from("<11H", d, r)
            s = (w[5] << 16 | w[6]) >> 3
            e = (w[9] << 16 | w[10]) >> 3
            lo = s if lo is None else min(lo, s)
            hi = max(hi, e)
            nm = names[i] if grp == "A" and i < len(names) else "unnamed"
            loop = "loop" if w[3] & 0x8000 else "oneshot"
            fn = f"{grp}{i+1:02d}_{nm.replace(' ', '_')}_{loop}.wav"
            _wav(os.path.join(a.outdir, fn), d[s:e])
            print(f"  {fn}  @0x{s:x}  {(e-s)/88200:.3f}s")
            n += 1
    if lo is not None:
        _wav(os.path.join(a.outdir, "ZZ_full_sample_bank.wav"), d[lo:hi])
    print(f"extracted {n} samples (+full bank) to {a.outdir}/  "
          f"[rate assumed 44100 Hz]")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Akai MPX8 firmware tool")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("info"); s.add_argument("dat"); s.set_defaults(fn=cmd_info)
    s = sub.add_parser("flash"); s.add_argument("dat"); s.add_argument("out"); s.set_defaults(fn=cmd_flash)
    s = sub.add_parser("samples"); s.add_argument("dat"); s.add_argument("outdir"); s.set_defaults(fn=cmd_samples)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
