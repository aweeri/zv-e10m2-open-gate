# 7. Negative results, in order

This is the most useful file here. Every row is a real experiment on a real camera, with what I
expected and what I measured. If you are about to try one of these, you can skip it.

Two notes added after writing it. Rows 4 to 7 all asked for a window height at an origin that had
no room below it, which is why some of them could not have worked whatever the field did: the
arithmetic is in `10-record-families.md`. And row 9 edited two different record runs as if they
were copies of each other; they are not.

Measurement conventions: a *stock* 4K clip on this body has 2160 rows of picture. A "3:2
container" clip is 3840 x 2560 with 2160 rows of picture and 200 black rows above and below.
"Flat band" means I scanned a decoded frame and counted dark rows.

| # | change | expected | measured | conclusion |
|---|---|---|---|---|
| 1 | migrated 1,225 A6700 design sites into `cpapp-b.bin`, applied 675 | open gate | video mode died instantly on selection | donor values are wrong for this body |
| 2 | added the donor's 39 encoder bytes to the same set | container fixes itself | crash, red screen | encoder changes cannot be flashed safely |
| 3 | full RAM patch set from the host side, 776 + 6 sites, applied over USB | open gate | clean apply, then a 3840 x 2560 file with a 2160-row picture | container half works, sensor half does not |
| 4 | stream-0 window height alone, `3348 -> 3600` | taller read-out | no change at all | the height field is not the control |
| 5 | stream-0 window height alone, `3348 -> 3968` | taller read-out | identical, 200 black rows top and bottom | same |
| 6 | height plus read-out length plus matrix half-rows, the kit's full invariant set | coherent window | 3:2 frame with a **17 % white tail at the bottom**, same place at two different heights | the camera computes those fields itself and fights the values |
| 7 | window origin shift to row 214, with the movie buffer grown | window moves down | picture moved down, white band at the bottom, recording restarted | origin can be moved, but not yet coherently |
| 8 | movie buffer grown with the window (key `0x57f`) | recording stops restarting | recording worked | the buffer rule in `03-flash-patching.md` is real |
| 9 | all thirteen `3348` heights in the record table at `0xbc25a0` | taller records | video mode reboot loop | the table is read, but a bare height swap is invalid |
| 10 | 636 "record-diff" bytes from the A6700 design | donor records | endless reboot in video mode | those are RAM addresses, not file data. Dead branch, never reuse |
| 11 | encoder patch applied over USB after boot, 102 + 6 sites | 3:2 container | **real 3840 x 2560, DAR 3:2, 23.98p, correct geometry** | the container half is solved |
| 12 | single `3382` field in both copies of the record table | the 24p read-out height | no change | it is not that field |
| 13 | nine read-only probes hunting the live record by signature, stride, pointer and value | find the record | nothing, or a pointer table | the record is not in the image or in plaintext RAM |
| 14 | page-hash diff between photo and video mode | locate the mode state | 31.7 MB video-only block, high entropy throughout | **runtime state is encrypted. Read-back is impossible** |
| 15 | routing one movie mode (`0x8c0`) at the binned 3:2 mode `0x5020`, 50 cells | 3:2 read-out | boots, records, picture unchanged | table rows are not what programs the sensor |
| 16 | routing all five 4K modes at `0x5020`, 250 cells, verified live in memory | 3:2 read-out | identical to stock, 200 black rows each side | same, and now confirmed with the patch verified live |
| 17 | raw block write to `libmpr.so` on the boot partition | persist the encoder | **not attempted**: I was not comfortable with a boot-partition block write | and it turned out to be unnecessary for the container |

Every experiment above ended with the camera returned to stock and verified: 30 pages hashed
against the extracted files, `pages ok 30 bad 0 missing 0`.

## Things that cost time and were not the bug

* Reading stream-0 width at +4 instead of +8, which produced a tidy-looking table of nonsense.
* Assuming `av-cam.bin` was ARM32 like `cpapp-b.bin`. It is AArch64, so every "3348" that looked
  like a table entry was in fact bytes inside a `b` instruction.
* Treating the aspect table at `0xBFFCD0` as a sensor aspect control. It is the anamorphic
  display list.
* Assuming the A6700's record region maps to mine. On that body the region is pointers.
* Believing a helper had crashed when the result file was simply empty because two paths
  disagreed.
