#!/usr/bin/env python3
"""Count black rows at the top and bottom of a decoded frame.

  python3 clip_flatband.py clip.MP4 [frame_index]

A stock 4K clip reports 0 / 0 with 2160 picture rows. A 3:2 container holding a
16:9 picture reports 200 / 200 with 2160 picture rows, which is the fingerprint of
"the container changed and the sensor did not".
"""
import subprocess
import sys

import numpy as np


def main():
    path = sys.argv[1]
    t = sys.argv[2] if len(sys.argv) > 2 else '1.0'
    import imageio_ffmpeg
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    info = subprocess.run([exe, '-hide_banner', '-i', path], capture_output=True, text=True).stderr
    for line in info.splitlines():
        if 'Video:' in line:
            print(line.strip())
    raw = subprocess.run([exe, '-hide_banner', '-loglevel', 'error', '-ss', t, '-i', path,
                          '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'],
                         capture_output=True).stdout
    if not raw:
        sys.exit('could not decode a frame')
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 3840
    a = np.frombuffer(raw, dtype=np.uint8)
    h = a.size // w
    a = a[:h * w].reshape(h, w).astype(int)
    row = a.mean(axis=1)
    dark = row < 12
    top = 0
    while top < h and dark[top]:
        top += 1
    bot = h - 1
    while bot >= 0 and dark[bot]:
        bot -= 1
    print('frame %dx%d  black top %d  black bottom %d  picture rows %d'
          % (w, h, top, h - 1 - bot, bot - top + 1))


if __name__ == '__main__':
    main()
