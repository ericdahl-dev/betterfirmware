# Korg firmware tools

`korg_vsb.py FILE.vsb` - read-only parser for Korg's `.vsb` firmware update
container: lists sections and versions and reports entropy. Standard-library
Python 3; run with `python3 -I`. It never talks to a device.

Korg has never published SQ-1 firmware. The parser was written against the MS-20M
Kit updater (the closest public example of the format) and is documented in
[`research/devices/korg-sq1.md`](../../research/devices/korg-sq1.md). No vendor
files are committed.
