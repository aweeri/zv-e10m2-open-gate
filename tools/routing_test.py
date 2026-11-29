#!/usr/bin/env python3
"""Generate a site list that points one movie mode at another sensor mode.

Used for the binned 3:2 experiment: copy the rows of a binned 3:2 mode (0x5002,
0x5020, 0x5220) into the slots of a movie mode, across crop, stream-0, stream-1,
LC, read-out and the geometry table.

  ZV_CPAPP=... python3 routing_test.py --src 0x5020 --dst 0x8c0 --out sites.json

Result, measured on firmware 1.02: nothing changes. The camera boots, records,
and the picture is still the stock 16:9 window. The rows are not what programs the
sensor on this body. It is included because reproducing a negative result is
useful, and because the same generator works for any table-to-table experiment.
"""
import argparse
import json
import os
import struct

IDS, CROP, S0, S1, LC, RO, GEO = 0xC53B48, 0xC53BC4, 0xD4CB8E, 0xD4D028, 0xD4D4C2, 0xD4D674, 0xC0035C
TABLES = (('crop', CROP, 20), ('stream0', S0, 38), ('stream1', S1, 38),
          ('lc', LC, 14), ('readout', RO, 14))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default='0x5020')
    ap.add_argument('--dst', default='0x8c0')
    ap.add_argument('--out', default='sites.json')
    a = ap.parse_args()
    path = os.environ.get('ZV_CPAPP')
    if not path:
        raise SystemExit('set ZV_CPAPP to your extracted cpapp-b.bin')

    Z = open(path, 'rb').read()
    ids = [struct.unpack_from('<I', Z, IDS + 4 * i)[0] for i in range(31)]
    src, dst = int(a.src, 0), int(a.dst, 0)
    si, di = ids.index(src), ids.index(dst)

    cells = []
    for name, base, size in TABLES:
        so, do = base + size * si, base + size * di
        n = 0
        for k in range(size):
            if Z[do + k] != Z[so + k]:
                cells.append([hex(do + k), '%02x' % Z[do + k], '%02x' % Z[so + k]])
                n += 1
        print('%s: %d bytes differ' % (name, n))

    gsrc = gdst = None
    for r in range(25):
        o = GEO + 12 * r
        m = struct.unpack_from('<I', Z, o)[0]
        if m == src:
            gsrc = o
        if m == dst:
            gdst = o
    if gsrc and gdst:
        for k in range(12):
            if Z[gdst + k] != Z[gsrc + k]:
                cells.append([hex(gdst + k), '%02x' % Z[gdst + k], '%02x' % Z[gsrc + k]])
        print('geometry row: copied')

    json.dump({'/cp/cpapp-b.bin': cells}, open(a.out, 'w'), indent=1)
    print('cells: %d -> %s' % (len(cells), a.out))


if __name__ == '__main__':
    main()
