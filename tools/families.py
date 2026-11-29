#!/usr/bin/env python3
"""List the picture-record sets in a ZV-E10 II coprocessor image.

Each set starts with (W+8, H+8, 0, 0) followed by (W+8, H+8, bx, by) and then
around thirteen sub-records that a drive mode picks from. One set per sensor
window, so the list is a map of the windows this body can carry a picture for.

  ZV_CPAPP=path/to/cpapp-b.bin python3 families.py > ../data/record_families.csv

Offsets are file offsets in cpapp-b.bin from firmware 1.02. See
docs/10-record-families.md for what the columns mean and what is still
unproven about them.
"""
import os
import struct
import sys

import signal

signal.signal(signal.SIGPIPE, signal.SIG_DFL)   # quiet when piped into head

LO, HI = 0xBB0000, 0xBD5000
GAP = 0x600          # sub-records sit within a few tens of bytes; sets are page-ish apart


def heads(Z):
    out = []
    for o in range(LO, HI - 16, 2):
        w, h, z1, z2, w2, h2, bx, by = struct.unpack_from('<8H', Z, o)
        if w != w2 or h != h2 or z1 or z2:
            continue
        if not (1500 < w < 4000 and 300 < h < 4600):
            continue
        if not (0 < bx < 200 and 0 < by < 200):
            continue
        out.append(o)
    return out


def main():
    path = os.environ.get('ZV_CPAPP')
    if not path:
        sys.exit('set ZV_CPAPP to your extracted cpapp-b.bin')
    Z = open(path, 'rb').read()
    if len(Z) < 0xE00000:
        sys.exit('image is %#x bytes, which is not this body' % len(Z))

    # keep the first head of each run; a later head inside GAP is a sub-record
    sets = []
    for o in heads(Z):
        if sets and o - sets[-1] <= GAP:
            continue
        sets.append(o)

    print('offset,half_width,record_height,border_x,border_y')
    for o in sets:
        w, h, _, _, _, _, bx, by = struct.unpack_from('<8H', Z, o)
        print('%#08x,%d,%d,%d,%d' % (o, w - 8, h - 8, bx, by))


if __name__ == '__main__':
    main()
