#!/usr/bin/env python3
"""Structural function matcher for Thumb-2 images.

Builds a normalised instruction fingerprint (mnemonics with registers and
immediates collapsed to placeholders) for a reference function and scores every
plausible function start in a target image against it.

  python3 match_func.py REF.bin TARGET.bin REF_FILE_OFF [--top N]
"""
import sys
import time
from difflib import SequenceMatcher

from capstone import Cs, CS_ARCH_ARM, CS_MODE_THUMB, CS_MODE_LITTLE_ENDIAN

md = Cs(CS_ARCH_ARM, CS_MODE_THUMB | CS_MODE_LITTLE_ENDIAN)
md.detail = True

QUICK_N = 90
SLOW_N = 400


def norm(img, off, limit):
    """Normalised tokens for the function at file offset `off`."""
    out = []
    for ins in md.disasm(img[off:off + limit * 4], off):
        m = ins.mnemonic
        shape = []
        for op in ins.operands:
            if op.type == 1:        # register
                shape.append('r')
            elif op.type == 2:      # immediate
                shape.append('i')
            elif op.type == 3:      # memory
                shape.append('m')
            else:
                shape.append('?')
        out.append(m + ':' + ''.join(shape))
        if len(out) >= limit:
            break
        if m in ('bx', 'pop') and ins.op_str.endswith('lr') and len(out) > 8:
            out.append('<ret>')
            break
    return out


def score(a, b):
    return SequenceMatcher(None, a, b, autojunk=False).ratio()


def starts(img):
    """Plausible Thumb function starts: push {..., lr} (0xB5xx) and push.w (0xE92D)."""
    out = []
    n = len(img)
    for i in range(0, n - 4, 2):
        hw = img[i] | (img[i + 1] << 8)
        if (hw & 0xFF00) == 0xB500 or (hw == 0xE92D):
            out.append(i)
    return out


def main():
    ref_path, tgt_path = sys.argv[1], sys.argv[2]
    ref_off = int(sys.argv[3], 0)
    top = 12
    if '--top' in sys.argv:
        top = int(sys.argv[sys.argv.index('--top') + 1])

    ref = open(ref_path, 'rb').read()
    tgt = open(tgt_path, 'rb').read()

    ref_quick = norm(ref, ref_off, QUICK_N)
    ref_slow = norm(ref, ref_off, SLOW_N)
    print('reference: %d tokens (quick), %d (slow)' % (len(ref_quick), len(ref_slow)))

    t0 = time.time()
    cands = starts(tgt)
    print('candidates: %d  (%.1fs)' % (len(cands), time.time() - t0))

    scored = []
    t0 = time.time()
    for off in cands:
        toks = norm(tgt, off, QUICK_N)
        if len(toks) < 30:
            continue
        s = score(ref_quick, toks)
        if s > 0.45:
            scored.append((s, off))
    scored.sort(reverse=True)
    print('quick hits > 0.45: %d  (%.1fs)' % (len(scored), time.time() - t0))

    best = []
    t0 = time.time()
    for _, off in scored[:400]:
        s = score(ref_slow, norm(tgt, off, SLOW_N))
        best.append((s, off))
    best.sort(reverse=True)
    print('slow pass done (%.1fs)' % (time.time() - t0))
    for s, off in best[:top]:
        print('  %.3f  file %08x  va %08x' % (s, off, off + 0x108000))


if __name__ == '__main__':
    main()