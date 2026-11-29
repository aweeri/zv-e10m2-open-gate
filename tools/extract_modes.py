#!/usr/bin/env python3
"""Print the sensor mode table of a ZV-E10 II coprocessor image.

  ZV_CPAPP=path/to/cpapp-b.bin python3 extract_modes.py > modes.csv

Every offset here was established on firmware 1.02. If the image is a different
build the table will not line up and the script says so instead of printing noise.
"""
import os
import struct
import sys

IDS = 0xC53B48
CROP = 0xC53BC4
S0 = 0xD4CB8E
S1 = 0xD4D028
LC = 0xD4D4C2
RO = 0xD4D674
GEO = 0xC0035C
MODES = 31


def main():
    path = os.environ.get('ZV_CPAPP')
    if not path:
        sys.exit('set ZV_CPAPP to your extracted cpapp-b.bin')
    Z = open(path, 'rb').read()
    if len(Z) < 0xE00000:
        sys.exit('image is %#x bytes, which is not this body' % len(Z))

    ids = [struct.unpack_from('<I', Z, IDS + 4 * i)[0] for i in range(MODES)]
    bad = [hex(m) for m in ids if m == 0 or m > 0xFFFF]
    if bad:
        sys.exit('mode id table does not look right: %s' % bad[:5])

    # the body's own class table, pairs of (mode, class)
    cls = {}
    for r in range(0, 0x120, 8):
        o = 0xC58B40 + r
        m, c = struct.unpack_from('<II', Z, o)
        if m:
            cls[m] = c

    print('mode_id,index,stream0_width,stream0_height,ratio,crop_row,lc_row,f2,readout_len,geo_row,class')
    for i, m in enumerate(ids):
        o = S0 + 38 * i
        w = struct.unpack_from('<H', Z, o + 8)[0]
        h = struct.unpack_from('<H', Z, o + 26)[0]
        crop_row = struct.unpack_from('<H', Z, CROP + 20 * i + 6)[0]
        lc_row = struct.unpack_from('<H', Z, LC + 14 * i + 8)[0]
        f2 = struct.unpack_from('<H', Z, RO + 14 * i + 4)[0]
        ro6 = struct.unpack_from('<H', Z, RO + 14 * i + 12)[0]
        geo_row = ''
        for k in range(25):
            og = GEO + 12 * k
            if struct.unpack_from('<I', Z, og)[0] == m:
                geo_row = struct.unpack_from('<H', Z, og + 10)[0]
                break
        ratio = '%.4f' % (w / h) if h else ''
        print('%s,%d,%d,%d,%s,%d,%d,%d,%d,%s,%s'
              % (hex(m), i, w, h, ratio, crop_row, lc_row, f2, ro6, geo_row, cls.get(m, '')))


if __name__ == '__main__':
    main()
