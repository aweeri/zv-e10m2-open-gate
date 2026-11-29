#!/usr/bin/env python3
"""Compare picture-record sets and emit a candidate for a window that does not exist yet.

Comparing the two 5952-wide sets (0xbbdf88 at 3140 rows and 0xbc25d8 at 3348 rows) is the
cleanest experiment this body allows: same width, same border, same class, so every field
that differs between them differs because of height alone, and nothing else.

  ZV_CPAPP=... python3 set_model.py diff 0xbbdf88 0xbc25d8
  ZV_CPAPP=... python3 set_model.py emit 0xbc25d8 --height 3968

What `diff` shows: 36 fields move with height exactly one for one, and 27 move by a small
fraction of the height (-4/13, -5/52, -10/13, -5/26, 1/52). The second group cannot be
extrapolated to a new height, because a fraction of 3968 is not an integer, which says the
camera computes those fields rather than storing them. So `emit` moves only the first group
and leaves the rest alone, and says so.

That is a candidate record set, not a proven one. Nothing here has been written to a camera.
"""
import argparse
import os
import struct
import sys
from fractions import Fraction
from typing import Any

import signal

signal.signal(signal.SIGPIPE, signal.SIG_DFL)   # quiet when piped into head

WIDE = (0xBBDF88, 0xBC25D8)     # both 5952 wide, 3140 and 3348 rows


def parse(Z: bytes, off: int) -> dict[str, Any]:
    w, h, z1, z2, w2, h2, bx, by = struct.unpack_from('<8H', Z, off)
    if (w, h, z1, z2) != (w2, h2, 0, 0):
        raise SystemExit('%#08x does not look like a set head' % off)
    u = []
    while True:
        u.append(struct.unpack_from('<H', Z, off + 2 * len(u))[0])
        if len(u) >= 8 and not any(u[-8:]):
            break
    # W is a half-width; S is the window height, which is the head height minus 8 on the
    # movie sets and 32 rows less than the head on the full gate.
    return dict(off=off, W=w - 8, S=h - 8, head_h=h, bx=bx, by=by, u=u[:-6])


def cmd_diff(args):
    Z = open(args.path, 'rb').read()
    a, b = parse(Z, args.a), parse(Z, args.b)
    if (a['W'], a['bx'], a['by']) != (b['W'], b['bx'], b['by']):
        print('warning: these sets differ in width or border, not only in height')
    dH = b['S'] - a['S']
    print('# %#08x window %d  ->  %#08x window %d   (delta %+d)'
          % (a['off'], a['S'], b['off'], b['S'], dH))
    skirt = []
    for i in range(min(len(a['u']), len(b['u']))):
        if a['u'][i] == b['u'][i]:
            continue
        s = Fraction(b['u'][i] - a['u'][i], dH)
        print('%3d  %5d -> %5d   slope %-7s' % (i, a['u'][i], b['u'][i], s))
        if s != 1:
            skirt.append((i, s))
    print('# %d fields move with height; %d of them one for one, %d by a fraction'
          % (sum(1 for i in range(min(len(a['u']), len(b['u']))) if a['u'][i] != b['u'][i]),
             sum(1 for i in range(min(len(a['u']), len(b['u'])))
                 if a['u'][i] != b['u'][i] and b['u'][i] - a['u'][i] == dH),
             len(skirt)))
    print('# fractional fields (a rule is still missing):', [i for i, _ in skirt])


def cmd_emit(args):
    Z = open(args.path, 'rb').read()
    src, other = parse(Z, args.src), parse(Z, args.other)
    dH = other['S'] - src['S']
    delta = args.height - src['S']    # move the window; the frame head follows it
    out = list(src['u'])
    moved, held = [], []
    for i in range(len(out)):
        if src['u'][i] == other['u'][i] or src['u'][i] < 64:
            continue
        if other['u'][i] - src['u'][i] == dH:
            v = src['u'][i] + delta
            if not 0 <= v < 0x10000:
                raise SystemExit('field %d goes out of range: %d' % (i, v))
            out[i] = v
            moved.append(i)
        else:
            held.append(i)          # derived by the camera; do not extrapolate
    print('# candidate set from %#08x, window %d -> %d rows, head frame %d -> %d'
          % (src['off'], src['S'], args.height, src['head_h'], src['head_h'] + delta))
    print('# moved %d height fields: %s' % (len(moved), moved))
    print('# left %d derived fields at the source value: %s' % (len(held), held))
    print('# offsets are relative to the set head; add the head offset to patch a file')
    for i, v in enumerate(out):
        mark = ''
        if i in moved:
            mark = '  moved'
        elif i in held:
            mark = '  held'
        print('%3d %+04x  %5d%s' % (i, 2 * i, v, mark))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=('diff', 'emit'))
    ap.add_argument('a', nargs='?', help='first set offset (diff) or source set (emit)')
    ap.add_argument('b', nargs='?', help='second set offset (diff)')
    ap.add_argument('--src', default='0xbc25d8')
    ap.add_argument('--other', default='0xbbdf88')
    ap.add_argument('--height', type=int, default=3968, help='target window height')
    a = ap.parse_args()
    a.path = os.environ.get('ZV_CPAPP')
    if not a.path:
        sys.exit('set ZV_CPAPP to your extracted cpapp-b.bin')
    if a.cmd == 'diff':
        a.a = int(a.a, 0) if a.a else WIDE[0]
        a.b = int(a.b, 0) if a.b else WIDE[1]
        cmd_diff(a)
    else:
        a.src = int(a.a or a.src, 0)
        a.other = int(a.other, 0)
        cmd_emit(a)


if __name__ == '__main__':
    main()
