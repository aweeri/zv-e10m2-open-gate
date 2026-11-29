#!/usr/bin/env python3
"""The kits' record model, in plain Python.

The published open gate builders do not copy bytes: they treat every u16 of a
picture record as a linear function of a few geometry quantities, fit the
coefficients from two stock record variants, and predict a third.

  rules = fit(base_record, other_record, frm=(H,p,f2), to=(H,p,f2))
  predicted = apply(rules, base_record, frm, target)

Rules available, matching build_og_fx30.py: H, H/2, H/4, p, 2f2, H+2f2.

A record is then assembled by the caller with the kit's relations:

  frame = (5976, H)
  crop  = (12, 4, 5952, H - 8)

Run with ZV_CPAPP set to fit the two copies of this body's 13-entry table against
each other. That fit is meaningless, because both copies describe the same height,
which is the whole problem this body presents.
"""
import os
import struct

QUANTS = ('H', 'p', '2f2', 'H+2f2')


def deltas(frm, to):
    dH, dp, df2 = to[0] - frm[0], to[1] - frm[1], to[2] - frm[2]
    return {'H': dH, 'p': dp, '2f2': 2 * df2, 'H+2f2': dH + 2 * df2}


def u16(blob, off):
    return struct.unpack_from('<H', blob, off)[0]


def fit(base, other, frm, to, size=None):
    size = size or min(len(base), len(other))
    d = deltas(frm, to)
    rules, unexplained = {}, []
    for off in range(0, size - 1, 2):
        a, b = u16(base, off), u16(other, off)
        if a == b:
            continue
        hit = None
        for kind in QUANTS:
            if d[kind] and (b - a) % d[kind] == 0:
                hit = (kind, (b - a) // d[kind])
                break
        if hit:
            rules[off] = hit
        else:
            unexplained.append((off, a, b))
    return rules, unexplained


def apply(rules, base, frm, to, size=None):
    size = size or len(base)
    d = deltas(frm, to)
    out = bytearray(base)
    for off, (kind, k) in rules.items():
        v = u16(base, off) + k * d[kind]
        if not 0 <= v < 0x10000:
            raise ValueError('field %#x goes out of range (%d)' % (off, v))
        struct.pack_into('<H', out, off, v)
    return bytes(out)


def main():
    path = os.environ.get('ZV_CPAPP')
    if not path:
        raise SystemExit('set ZV_CPAPP to your extracted cpapp-b.bin')
    Z = open(path, 'rb').read()
    # the two copies of the 13-entry picture record table
    a, b = Z[0xBC25A0:0xBC25A0 + 0x170], Z[0xBC3158:0xBC3158 + 0x170]
    frm, to = (3348, 68, 41), (3356, 68, 41)
    rules, unexplained = fit(a, b, frm, to)
    print('fields that scale with the height: %d' % len(rules))
    print('fields that do not: %d' % len(unexplained))
    for off, (kind, k) in sorted(rules.items())[:12]:
        print('  +%03x  %s * %d   (%d -> %d)' % (off, kind, k, u16(a, off), u16(b, off)))
    print()
    print('Reminder: both copies describe the same window height, so this fit is a')
    print('demonstration of the machinery, not a usable model for this body.')


if __name__ == '__main__':
    main()
