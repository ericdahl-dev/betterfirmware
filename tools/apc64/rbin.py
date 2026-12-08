#!/usr/bin/env python3
"""
rbin.py - unpack / repack / verify Akai APC64 ".rbin" firmware images.

The APC64 firmware (UpdateImage.rbin, inside the official updater app) is an
inMusic "!Rbn" container. This tool reverses that format so the firmware can be
inspected and rebuilt.

Format (reverse-engineered, all little-endian), verified byte-exact against
firmware 1.2.1.6:

  A file is a sequence of BLOCKS laid end to end. Each block:

    offset  size  field
    0       4     magic "!Rbn"
    4       32    banner  ("Copyright 2024 inMusic Brands\0...")
    36      4     format_id   (constant 0x09e80053)
    40      4     block_index (0, 1, ...)
    44      4     block_type  (0x0102xxxx; purpose not fully known)
    48      16    summary descriptor: {load_addr, mem_size, summary_crc, block_total}
    64      4     region_count N
    68      16*N  region descriptors, each {load_addr, mem_size, crc32, data_off}
    68+16N  ...   region data (concatenated, in descriptor order)

  Next block starts at block_start + block_total (summary.block_total, @ byte 60).

  Each region's CRC is a standard zlib CRC32 over its STORED bytes:
    stored[i] = file[block_start + data_off[i] : block_start + data_off[i+1]]
  for i < N-1, and for the last region up to block_start + block_total.
  (mem_size is the size in device memory and can exceed the stored length for
  the final region; the CRC always covers the stored bytes.)

  The device bootloader checks these per-region CRC32s ("Invalid CRC in Region
  %u" in the updater). The block summary CRC @ byte 56 equals the region CRC for
  single-region blocks; for multi-region blocks its exact coverage is host-side
  metadata and is recomputed-as-unknown (see pack --strict).

Commands:
  info    <image.rbin>                 list blocks/regions, verify CRCs
  verify  <image.rbin>                 exit non-zero if any region CRC is wrong
  unpack  <image.rbin> <outdir>        extract regions + manifest.json
  pack    <indir> <out.rbin>           rebuild from a manifest dir

Round-trip is byte-exact: `unpack` then `pack` reproduces the input file.
"""

import sys, os, json, zlib, struct, argparse, hashlib

MAGIC = b"!Rbn"
FORMAT_ID = 0x09E80053
BANNER = b"Copyright 2024 inMusic Brands"


def _u32(b, o):
    return struct.unpack_from("<I", b, o)[0]


def crc32(b):
    return zlib.crc32(b) & 0xFFFFFFFF


def parse(data):
    """Return a list of block dicts with fully parsed region tables."""
    blocks = []
    off = 0
    while off < len(data):
        if data[off:off + 4] != MAGIC:
            raise ValueError(f"no !Rbn magic at offset {off}")
        banner = data[off + 4:off + 36].split(b"\x00")[0]
        format_id = _u32(data, off + 36)
        block_index = _u32(data, off + 40)
        block_type = _u32(data, off + 44)
        s_load, s_mem, s_crc, block_total = struct.unpack_from("<IIII", data, off + 48)
        n = _u32(data, off + 64)
        regions = []
        for i in range(n):
            ro = off + 68 + 16 * i
            load, mem, crc, data_off = struct.unpack_from("<IIII", data, ro)
            regions.append(dict(load_addr=load, mem_size=mem, crc=crc, data_off=data_off))
        # stored lengths from consecutive data_offs; last runs to block_total
        for i, r in enumerate(regions):
            start = r["data_off"]
            end = regions[i + 1]["data_off"] if i + 1 < n else block_total
            r["stored_len"] = end - start
            seg = data[off + start:off + start + r["stored_len"]]
            r["crc_ok"] = (crc32(seg) == r["crc"])
        blocks.append(dict(
            file_off=off, banner=banner.decode("latin1"), format_id=format_id,
            block_index=block_index, block_type=block_type,
            summary=dict(load_addr=s_load, mem_size=s_mem, crc=s_crc, block_total=block_total),
            region_count=n, regions=regions, raw_header=data[off:off + 68 + 16 * n],
        ))
        off += block_total
    if off != len(data):
        raise ValueError(f"trailing {len(data)-off} bytes after last block")
    return blocks


def cmd_info(args):
    data = open(args.image, "rb").read()
    blocks = parse(data)
    print(f"{args.image}: {len(data)} bytes, {len(blocks)} block(s), "
          f"sha256 {hashlib.sha256(data).hexdigest()[:16]}")
    all_ok = True
    for b in blocks:
        print(f"\nblock {b['block_index']}  @0x{b['file_off']:06x}  "
              f"type 0x{b['block_type']:08x}  {b['region_count']} region(s)  "
              f"'{b['banner']}'")
        for i, r in enumerate(b["regions"]):
            ok = "OK " if r["crc_ok"] else "BAD"
            all_ok &= r["crc_ok"]
            print(f"  region {i}: load 0x{r['load_addr']:08x}  "
                  f"stored {r['stored_len']:>7} B  mem {r['mem_size']:>7} B  "
                  f"crc32 0x{r['crc']:08x} [{ok}]")
    print("\nall region CRCs valid" if all_ok else "\nCRC FAILURES present")
    return 0 if all_ok else 1


def cmd_verify(args):
    data = open(args.image, "rb").read()
    blocks = parse(data)
    bad = [(b["block_index"], i) for b in blocks for i, r in enumerate(b["regions"]) if not r["crc_ok"]]
    if bad:
        print("CRC failures:", bad)
        return 1
    print("ok: all region CRCs valid")
    return 0


def cmd_unpack(args):
    data = open(args.image, "rb").read()
    blocks = parse(data)
    os.makedirs(args.outdir, exist_ok=True)
    manifest = dict(source=os.path.basename(args.image),
                    source_sha256=hashlib.sha256(data).hexdigest(),
                    size=len(data), blocks=[])
    for b in blocks:
        bdir = f"block{b['block_index']}"
        os.makedirs(os.path.join(args.outdir, bdir), exist_ok=True)
        # preserve the exact header bytes so pack can be byte-identical
        hdr_name = os.path.join(bdir, "header.bin")
        open(os.path.join(args.outdir, hdr_name), "wb").write(b["raw_header"])
        bm = dict(block_index=b["block_index"], banner=b["banner"],
                  format_id=b["format_id"], block_type=b["block_type"],
                  summary=b["summary"], header=hdr_name, regions=[])
        for i, r in enumerate(b["regions"]):
            seg = data[b["file_off"] + r["data_off"]:
                       b["file_off"] + r["data_off"] + r["stored_len"]]
            rn = os.path.join(bdir, f"region{i}_0x{r['load_addr']:08x}.bin")
            open(os.path.join(args.outdir, rn), "wb").write(seg)
            bm["regions"].append(dict(index=i, load_addr=r["load_addr"],
                                      mem_size=r["mem_size"], crc=r["crc"],
                                      data_off=r["data_off"], file=rn,
                                      stored_len=r["stored_len"]))
        manifest["blocks"].append(bm)
    json.dump(manifest, open(os.path.join(args.outdir, "manifest.json"), "w"), indent=2)
    print(f"unpacked {len(blocks)} block(s) to {args.outdir}/")
    return 0


def cmd_pack(args):
    m = json.load(open(os.path.join(args.indir, "manifest.json")))
    out = bytearray()
    for b in m["blocks"]:
        hdr = bytearray(open(os.path.join(args.indir, b["header"]), "rb").read())
        n = len(b["regions"])
        # read region data, recompute per-region CRC32, patch descriptors
        datas = []
        data_off = 68 + 16 * n
        changed = False
        for i, r in enumerate(b["regions"]):
            seg = open(os.path.join(args.indir, r["file"]), "rb").read()
            datas.append(seg)
            new_crc = crc32(seg)
            if new_crc != r["crc"] or len(seg) != r["stored_len"]:
                changed = True
            # descriptor i at header offset 68 + 16*i : {load, mem, crc, data_off}
            do = 68 + 16 * i
            struct.pack_into("<I", hdr, do + 8, new_crc)        # crc32
            struct.pack_into("<I", hdr, do + 12, data_off)      # data_off
            # keep mem_size unless the stored data grew past it
            mem = max(r["mem_size"], len(seg))
            struct.pack_into("<I", hdr, do + 4, mem)
            data_off += len(seg)
        block_total = 68 + 16 * n + sum(len(d) for d in datas)
        struct.pack_into("<I", hdr, 60, block_total)            # summary.block_total
        # summary descriptor mirrors region 0 for single-region blocks
        if n == 1:
            struct.pack_into("<I", hdr, 56, crc32(datas[0]))    # summary crc
            struct.pack_into("<I", hdr, 52, max(b["regions"][0]["mem_size"], len(datas[0])))
        elif changed and args.strict:
            raise SystemExit(
                "pack --strict: multi-region block changed and the summary CRC "
                "(byte 56) formula is not yet reversed. Re-run without --strict "
                "to keep the original summary bytes (the device checks per-region "
                "CRCs, which are recomputed correctly).")
        out += hdr + b"".join(datas)
    open(args.out, "wb").write(out)
    h = hashlib.sha256(out).hexdigest()
    print(f"packed {len(m['blocks'])} block(s) -> {args.out} ({len(out)} bytes, sha256 {h[:16]})")
    if "source_sha256" in m:
        print("byte-identical to source" if h == m["source_sha256"]
              else "NOTE: differs from source (expected if you edited a region)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="Akai APC64 .rbin firmware tool")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("info"); s.add_argument("image"); s.set_defaults(fn=cmd_info)
    s = sub.add_parser("verify"); s.add_argument("image"); s.set_defaults(fn=cmd_verify)
    s = sub.add_parser("unpack"); s.add_argument("image"); s.add_argument("outdir"); s.set_defaults(fn=cmd_unpack)
    s = sub.add_parser("pack"); s.add_argument("indir"); s.add_argument("out")
    s.add_argument("--strict", action="store_true",
                   help="refuse to repack a changed multi-region block until the "
                        "summary CRC is reversed")
    s.set_defaults(fn=cmd_pack)
    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
