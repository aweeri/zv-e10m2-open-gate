#!/usr/bin/env python3
"""Diff two page-hash snapshots from probe `libJit_zve58`.

  python3 mapping/page_diff.py probes/hash_photo.txt probes/hash_video.txt

Prints the 64 KB pages whose contents changed between the two snapshots, merged into
contiguous ranges. Those ranges are where the camera writes when it builds the state for a
mode - which is how we find the movie record without knowing what it looks like.
"""
import sys


def load(path):
    out = {}
    for line in open(path):
        parts = line.split()
        if len(parts) == 2 and parts[0].startswith('04'):
            out[int(parts[0], 16)] = parts[1]
    return out


def main():
    a, b = load(sys.argv[1]), load(sys.argv[2])
    common = sorted(set(a) & set(b))
    if not common:
        print('no common addresses - were both files produced by probe 58?')
        return
    stride = common[1] - common[0] if len(common) > 1 else 0x10000
    changed = [addr for addr in common if a[addr] != b[addr]]
    print('pages in both snapshots: %d, changed: %d (%.1f%%)'
          % (len(common), len(changed), 100.0 * len(changed) / len(common)))
    ranges = []
    for addr in changed:
        if ranges and addr == ranges[-1][1] + stride:
            ranges[-1][1] = addr
        else:
            ranges.append([addr, addr])
    print('contiguous ranges: %d' % len(ranges))
    for lo, hi in ranges:
        size = (hi - lo) + stride
        print('  %#012x .. %#012x  %6.2f MB  (%d pages)'
              % (lo, hi + stride, size / 1048576.0, size // stride))


if __name__ == '__main__':
    main()