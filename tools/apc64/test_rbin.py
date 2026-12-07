#!/usr/bin/env python3
"""
Tests for rbin.py. Needs a real APC64 firmware image (not shipped here).

  APC64_RBIN=/path/to/UpdateImage.rbin python3 test_rbin.py

Skips cleanly (exit 0) if no image is provided.
"""
import os, sys, tempfile, hashlib, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rbin  # noqa: E402


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def main():
    img = os.environ.get("APC64_RBIN")
    if not img or not os.path.exists(img):
        print("SKIP: set APC64_RBIN=/path/to/UpdateImage.rbin to run these tests")
        return 0

    tmp = tempfile.mkdtemp(prefix="rbin_test_")
    try:
        # 1. parse + all region CRCs valid
        blocks = rbin.parse(open(img, "rb").read())
        assert blocks, "no blocks parsed"
        for b in blocks:
            for i, r in enumerate(b["regions"]):
                assert r["crc_ok"], f"region {b['block_index']}.{i} CRC invalid in source"
        print(f"PASS: parsed {len(blocks)} block(s), all region CRCs valid")

        # 2. unpack -> pack is byte-identical
        out = os.path.join(tmp, "out")
        rbin.main(["unpack", img, out])
        repacked = os.path.join(tmp, "repacked.rbin")
        rbin.main(["pack", out, repacked])
        assert sha(repacked) == sha(img), "round-trip not byte-identical"
        print("PASS: unpack -> pack is byte-identical")

        # 3. edit a region -> pack recomputes CRC -> verify passes, bytes differ
        b0 = blocks[0]
        rfile = None
        import json
        man = json.load(open(os.path.join(out, "manifest.json")))
        rfile = os.path.join(out, man["blocks"][0]["regions"][0]["file"])
        data = bytearray(open(rfile, "rb").read())
        data[100] ^= 0xFF
        open(rfile, "wb").write(data)
        patched = os.path.join(tmp, "patched.rbin")
        rbin.main(["pack", out, patched])
        assert sha(patched) != sha(img), "patched image should differ"
        rc = rbin.main(["verify", patched])
        assert rc == 0, "patched image failed CRC verify (recompute broken)"
        print("PASS: edit region -> repack recomputes CRC -> verify ok")

        print("\nALL TESTS PASSED")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
