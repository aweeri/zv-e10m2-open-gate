#!/usr/bin/env python3
"""Re-derive the numbers this repository quotes, from your own copy of the firmware.

  ZV_CPAPP=path/to/cpapp-b.bin python3 check_facts.py

Exits non-zero if anything does not match, so it is safe to run in CI against a
build you extracted yourself.
"""
import csv
import os
import struct
import sys

IDS, CROP, S0, S1, LC, RO, GEO = 0xC53B48, 0xC53BC4, 0xD4CB8E, 0xD4D028, 0xD4D4C2, 0xD4D674, 0xC0035C
RECORDS = 0xBC25A0
ASPECT = 0xBFFCD0
fail = 0


def check(name, got, want):
    global fail
    ok = got == want
    print('%-46s %-28s %s' % (name, str(got), 'ok' if ok else 'MISMATCH (expected %s)' % str(want)))
    if not ok:
        fail += 1


def main():
    path = os.environ.get('ZV_CPAPP')
    if not path:
        sys.exit('set ZV_CPAPP to your extracted cpapp-b.bin')
    Z = open(path, 'rb').read()

    check('coprocessor image size', len(Z), 17387368)

    ids = [struct.unpack_from('<I', Z, IDS + 4 * i)[0] for i in range(31)]
    check('number of sensor modes', len(ids), 31)
    check('first three mode ids', [hex(m) for m in ids[:3]], ['0x7e0', '0x7e2', '0x830'])

    def row(mode):
        i = ids.index(mode)
        o = S0 + 38 * i
        return struct.unpack_from('<H', Z, o + 8)[0], struct.unpack_from('<H', Z, o + 26)[0]

    check('stock 4K window (mode 0x8c0)', row(0x8C0), (5952, 3348))
    check('line-360 mode 0x820', row(0x820), (5612, 3156))
    check('full gate mode 0xa000', row(0xA000), (6192, 4128))
    check('2x2 binned 3:2 mode 0x5002', row(0x5002), (3096, 2064))
    check('3x3 binned 3:2 mode 0x5020', row(0x5020), (2064, 1374))

    threes = sorted(hex(ids[i]) for i in range(31)
                    if row(ids[i])[1] and abs(row(ids[i])[0] / row(ids[i])[1] - 1.5) < 0.01)
    check('modes that are 3:2', threes,
          ['0x5002', '0x5020', '0x5220', '0x8000', '0xa000', '0xa100'])

    rec = Z[RECORDS:RECORDS + 0x400]
    check('3348 occurrences in the record table', rec.count(struct.pack('<H', 3348)), 13)

    # the record sets: one per sensor window, see docs/10-record-families.md
    FAMILIES = {0xBBDF88: (3008, 3140, 12, 4), 0xBC0E68: (2880, 3156, 12, 4),
                0xBC25D8: (3008, 3348, 12, 4), 0xBC8F50: (2064, 1374, 4, 4),
                0xBCA6C0: (3136, 4160, 26, 20)}
    for off, want in sorted(FAMILIES.items()):
        w, h, z1, z2, w2, h2, bx, by = struct.unpack_from('<8H', Z, off)
        head_ok = (w, h, z1, z2) == (w2, h2, 0, 0)
        check('record set at %#08x' % off, (w - 8, h - 8, bx, by), want)
        check('  ...head shape %#08x' % off, head_ok, True)

    check('0xBC25A0 and 0xBC3158 are two runs, not a copy',
          Z[0xBC25A0:0xBC35A0] == Z[0xBC3158:0xBC4158], False)

    # the aspect table is 16-byte entries of (id, 0, numerator, denominator, ...)
    asp = [struct.unpack_from('<HH', Z, ASPECT + 16 * i + 4) for i in range(0x1b0 // 16)]
    check('no 3:2 entry in the aspect table', (3, 2) in asp, False)
    check('the aspect table does carry 16:9', (16, 9) in asp, True)

    print()
    if fail:
        print('%d check(s) failed. Wrong firmware version, or not this body.' % fail)
        sys.exit(1)
    print('all checks passed')


if __name__ == '__main__':
    main()
