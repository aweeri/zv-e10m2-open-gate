# 3. Writing to flash, and the discipline that makes it survivable

## What is writable

| path | state | notes |
|---|---|---|
| `/cp/cpapp-b.bin` | writable flash | survives battery pulls |
| `/cp/DmmCfg.bin` | writable flash | memory manager config |
| `/system/av-cam.bin` | writable flash | image processor |
| `/usr/lib/libmpr.so` | ext2, mounted read-only | a remount is accepted but does not take; a raw block write is the only route |
| `/cert` | empty | |

## The inert byte experiment

Before trusting any of this, I wrote **one byte** into `/cp/cpapp-b.bin`: offset `0x1080100`,
which held `0x00`, changed to `0xA5`. Then I pulled the battery, waited, and powered the
body on.

The camera started, recorded, and behaved normally, with that byte still changed.

Two conclusions, both load-bearing:

1. `/cp/cpapp-b.bin` is real flash, not a RAM copy. Anything written there persists.
2. There is **no signature or integrity check** on that file at boot on firmware 1.02.

Which also means the failure mode is real: a wrong write can stop the body from starting. If it
still enumerates over USB you can put the original bytes back. If it does not, it is a service
repair.

## The rules I settled on

* Generate the **restore set from the same file, in the same pass**, as the patch set. Both are
  one command each on the analysis host, before the camera session starts.
* The applier is **fail-closed**: every site carries the stock bytes and the new bytes, and a
  site is written only if the camera's file currently holds *exactly* the stock bytes. Anything
  else is refused and counted.
* Read every byte back after writing, and report three numbers: applied, refused, read-back
  mismatches. `applied N refused 0 readback_bad 0` is the only acceptable result.
* After every experiment, hash the pages you touched against the extracted files. Mine checks
  30 pages across three files and prints `pages ok 30 bad 0 missing 0` when the camera is stock.
  Run it before you tell anyone the camera is clean.

## One structural detail worth copying

If you grow the sensor window you must grow the movie raw write buffer in the same write, or
the body reboots the moment recording starts, with no error and no picture. That buffer is a
record in `DmmCfg.bin`: key `0x57f`, memory id `0x43e`, at offsets `0x7ba4`, `0x7bb8`, `0x7bcc`
and `0x7dfc`.

Stock on this body is 20,189,696 bytes, which is 6016 x 3356. The size is
`pitch x rows`, with pitch being the width rounded up to 64 bytes, and the A6700 kit's proven
figure for a 3876-row window is 6016 x 3980: about 104 rows more than the window, because the
first stage carries its own margins. Sizing the buffer to the tight floor is unproven, and a
reboot then cannot be told apart from a real sensor fault.

```
rows = max(window_height + 16, 3980)
bytes = pitch * rows
```
