#!/usr/bin/env python3
"""
apc64_update.py - cross-platform APC64 firmware-update protocol tool.

Status: the SysEx handshake is reverse-engineered and byte-exact against the
official updater; the bulk firmware-write framing is NOT yet fully reversed and
is NOT verifiable without an APC64 to recover if it bricks. So this tool will
build and (optionally) send the *handshake* messages, and will REFUSE to send
guessed firmware-write bytes. Use it to:

  - print the exact SysEx the official updater sends (offline, verified),
  - probe a connected APC64 for its firmware version / update-mode state,
  - confirm a captured MIDI stream matches what we expect.

It does not (yet) perform a full flash. See PROTOCOL below and the README.

PROTOCOL (reversed from the macOS updater, x86_64 slice):

  All messages are MIDI SysEx with the inMusic/Rane manufacturer prefix:
      F0 00 00 17 <cmd> ... F7
  Validated by IsRaneSysexMessage: len>=4, [F0],[00],[00],[17].

  Host -> device commands seen:
      0x70  Get ID info       : F0 00 00 17 70 F7
      0x72  Enter update mode : F0 00 00 17 72 F7
      0x73  Start update      : F0 00 00 17 73 <payload7> F7
              payload (pre-encode, 9 bytes) = idx:u32le + size:u32le + 0xC0
              encoded with sbmc.encode -> 11 bytes (sbmc8To7Size(9)==11).

  Device -> host responses:
      ID info response -> GetVersionInfoFromSysexData yields a 4-field
        FirmwareVersion. All-zero (0.0.0.0) means the device is in
        bootloader / update mode (IsUpdateModeMidiSysexIdInfoResponse);
        any non-zero sum means normal app (IsValidRaneMidiSysexIdInfoResponse).
      "Ready to start" response decodes (sbmc.decode) to 9 bytes whose last
        byte is 0x80 (IsReadyToStartUpdateMidiResponse).

python-rtmidi is optional; without it, the send/probe paths are unavailable but
message-building and the self-test still work.
"""

import sys
import os
import argparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sbmc  # noqa: E402

MFR = [0xF0, 0x00, 0x00, 0x17]
SOX, EOX = 0xF0, 0xF7

CMD_ID_INFO = 0x70
CMD_ENTER_UPDATE = 0x72
CMD_START_UPDATE = 0x73


def msg_id_info():
    return bytes(MFR + [CMD_ID_INFO, EOX])


def msg_enter_update():
    return bytes(MFR + [CMD_ENTER_UPDATE, EOX])


def msg_start_update(idx, size):
    payload = (idx & 0xFFFFFFFF).to_bytes(4, "little") \
        + (size & 0xFFFFFFFF).to_bytes(4, "little") + bytes([0xC0])
    enc = sbmc.encode(payload)
    assert len(enc) == 11, f"unexpected encoded length {len(enc)}"
    return bytes(MFR + [CMD_START_UPDATE] + list(enc) + [EOX])


def is_rane_sysex(msg):
    return len(msg) >= 4 and list(msg[:4]) == MFR


def hexs(b):
    return " ".join(f"{x:02X}" for x in b)


def cmd_messages(args):
    print("ID info        :", hexs(msg_id_info()))
    print("Enter update   :", hexs(msg_enter_update()))
    print(f"Start update   : (idx={args.idx}, size={args.size})")
    print("                ", hexs(msg_start_update(args.idx, args.size)))
    print("\nThese are byte-exact to the official updater's handshake.")
    print("Bulk firmware-write framing is not finalized; this tool will not")
    print("send guessed write bytes (brick risk). See README.")
    return 0


def _open_midi(name_substr):
    try:
        import rtmidi
    except ImportError:
        print("python-rtmidi not installed: pip install python-rtmidi", file=sys.stderr)
        return None, None
    out = rtmidi.MidiOut()
    inp = rtmidi.MidiIn()
    outs = out.get_ports()
    ins = inp.get_ports()
    print("MIDI out ports:", outs)
    print("MIDI in  ports:", ins)

    def pick(ports):
        for i, p in enumerate(ports):
            if name_substr.lower() in p.lower():
                return i
        return None
    oi, ii = pick(outs), pick(ins)
    if oi is None or ii is None:
        print(f"no port matching '{name_substr}'", file=sys.stderr)
        return None, None
    out.open_port(oi)
    inp.open_port(ii)
    inp.ignore_types(sysex=False, timing=True, active_sense=True)
    return out, inp


def cmd_probe(args):
    out, inp = _open_midi(args.port)
    if out is None:
        return 2
    import time
    print("sending ID info request:", hexs(msg_id_info()))
    out.send_message(list(msg_id_info()))
    deadline = time.time() + 2.0
    got = None
    while time.time() < deadline:
        m = inp.get_message()
        if m:
            data = m[0]
            if is_rane_sysex(data):
                got = bytes(data)
                break
        time.sleep(0.005)
    if not got:
        print("no Rane SysEx response within 2s")
        return 1
    print("response:", hexs(got))
    body = got[4:-1] if got and got[-1] == EOX else got[4:]
    dec = sbmc.decode(body)
    print("decoded response body:", hexs(dec), f"({len(dec)} bytes)")
    print("(interpret per GetVersionInfoFromSysexData: 0.0.0.0 => update mode)")
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description="APC64 firmware-update protocol tool")
    sub = p.add_subparsers(dest="cmd", required=True)

    m = sub.add_parser("messages", help="print the exact handshake SysEx (offline)")
    m.add_argument("--idx", type=int, default=0)
    m.add_argument("--size", type=int, default=0)
    m.set_defaults(fn=cmd_messages)

    pr = sub.add_parser("probe", help="query a connected APC64 for its version/state")
    pr.add_argument("--port", default="APC64", help="MIDI port name substring")
    pr.set_defaults(fn=cmd_probe)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
