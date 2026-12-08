#!/usr/bin/env python3
"""Offline tests for the SBMC codec and the handshake message builder.
No firmware file and no hardware needed; these are fully self-contained."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sbmc            # noqa: E402
import apc64_update    # noqa: E402


def test_codec_roundtrip_and_size():
    for n in range(0, 513):
        d = os.urandom(n)
        e = sbmc.encode(d)
        assert sbmc.decode(e) == d, f"roundtrip fail n={n}"
        assert len(e) == sbmc.encode_size(n), f"size fail n={n}"
    print("PASS: SBMC roundtrip 0..512 and sizes match vendor sbmc8To7Size")


def test_known_vectors():
    # 7 already-7-bit bytes -> leading hi byte 0, then the bytes unchanged
    low = bytes(range(0, 7))
    assert sbmc.encode(low) == bytes([0x00]) + low
    # one 0x80 byte -> hi bit0 set, data 0x00
    assert sbmc.encode(bytes([0x80])) == bytes([0x01, 0x00])
    # vendor size vectors
    assert sbmc.encode_size(9) == 11
    assert sbmc.encode_size(7) == 8
    assert sbmc.encode_size(1) == 2
    print("PASS: SBMC known vectors")


def test_handshake_messages():
    assert list(apc64_update.msg_id_info()) == [0xF0, 0x00, 0x00, 0x17, 0x70, 0xF7]
    assert list(apc64_update.msg_enter_update()) == [0xF0, 0x00, 0x00, 0x17, 0x72, 0xF7]
    su = apc64_update.msg_start_update(1, 123456)
    assert su[:5] == bytes([0xF0, 0x00, 0x00, 0x17, 0x73])
    assert su[-1] == 0xF7
    assert len(su) == 5 + 11 + 1  # header + encoded(9) + EOX
    # the encoded middle must decode back to idx:u32le size:u32le 0xC0
    body = su[5:-1]
    dec = sbmc.decode(body)
    assert dec == (1).to_bytes(4, "little") + (123456).to_bytes(4, "little") + bytes([0xC0])
    print("PASS: handshake messages byte-exact + START payload round-trips")


def main():
    test_codec_roundtrip_and_size()
    test_known_vectors()
    test_handshake_messages()
    print("\nALL TESTS PASSED")
    return 0


if __name__ == "__main__":
    sys.exit(main())
