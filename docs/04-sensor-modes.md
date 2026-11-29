# 4. The sensor mode table

Everything the camera knows about reading the sensor is in six parallel tables in
`cpapp-b.bin`. All of them are indexed by the same 31 mode ids.

| table | file offset | row size |
|---|---|---|
| mode ids | `0xC53B48` | 4 bytes x 31 |
| crop | `0xC53BC4` | 20 bytes |
| stream 0 (window) | `0xD4CB8E` | 38 bytes |
| stream 1 (phase detect) | `0xD4D028` | 38 bytes |
| LC | `0xD4D4C2` | 14 bytes |
| read-out | `0xD4D674` | 14 bytes |
| geometry | `0xC0035C` | 12 bytes, keyed by mode id |

## The off-by-one that wastes a day

In a stream-0 row, the window **width is at byte +8** and the **height at byte +26**. Reading
width at +4 gives plausible-looking small numbers (34, 204, 686) that pass a sanity check and
mean nothing. I built a whole scan on the wrong offset before noticing.

The stream-0 row for a stock 4K mode reads:

```
0  16  34  12  5952  12  38  0  0  34  24  2  4  3348  4  2  0  0  0
                 ^width                      ^height
```

## All 31 modes

`ratio` is width/height from the stream-0 row; `crop_row` is where the window starts; `class` is
the small number the body's own class table gives each mode.

| mode | idx | window | ratio | kind | crop row | f2 | class |
|---|---|---|---|---|---|---|---|
| `0x7e0` | 0 | 3840 x 2160 | 1.778 | 16:9 | 0 | 0 | 6 |
| `0x7e2` | 1 | 3840 x 2160 | 1.778 | 16:9 | 0 | 0 | 6 |
| `0x830` | 2 | 5952 x 3348 | 1.778 | 16:9 | 406 | 41 | 8 |
| `0x820` | 3 | 5612 x 3156 | 1.778 | 16:9 | 502 | 40 | 7 |
| `0x890` | 4 | 5952 x 3348 | 1.778 | 16:9 | 406 | 41 | 7 |
| `0x880` | 5 | 5952 x 3348 | 1.778 | 16:9 | 406 | 41 | 7 |
| `0x8d0` | 6 | 5952 x 3348 | 1.778 | 16:9 | 406 | 41 | 7 |
| `0x8c0` | 7 | 5952 x 3348 | 1.778 | 16:9 | 406 | 41 | 7 |
| `0xaa0` | 8 | 1388 x 780 | 1.780 | 16:9 | 300 | 36 | 12 |
| `0xae0` | 9 | 1984 x 1116 | 1.778 | 16:9 | 132 | 39 | 11 |
| `0xb20` | 10 | 1984 x 1116 | 1.778 | 16:9 | 132 | 39 | 11 |
| `0xbc0` | 11 | 1984 x 1116 | 1.778 | 16:9 | 132 | 39 | 11 |
| `0x2820` | 12 | 4648 x 2616 | 1.777 | 16:9 | 770 | 34 | 9 |
| `0x2830` | 13 | 4648 x 2616 | 1.777 | 16:9 | 770 | 34 | 9 |
| `0x28c0` | 14 | 4648 x 2616 | 1.777 | 16:9 | 770 | 34 | 9 |
| `0x28d0` | 15 | 4648 x 2616 | 1.777 | 16:9 | 770 | 34 | 9 |
| `0x5c0` | 16 | 5952 x 3140 | 1.895 |  | 510 | 39 | 10 |
| `0x5d0` | 17 | 5952 x 3140 | 1.895 |  | 510 | 39 | 10 |
| `0x5000` | 18 | 2064 x 686 | 3.009 |  | 0 | 50 | 3 |
| `0x5002` | 19 | 3096 x 2064 | 1.500 | **3:2** | 0 | 351 | 5 |
| `0x5020` | 20 | 2064 x 1374 | 1.502 | **3:2** | 4 | 50 | 4 |
| `0x5200` | 21 | 2064 x 686 | 3.009 |  | 0 | 50 | 3 |
| `0x5220` | 22 | 2064 x 1374 | 1.502 | **3:2** | 4 | 50 | 4 |
| `0x5400` | 23 | 2064 x 686 | 3.009 |  | 0 | 50 | 3 |
| `0x8000` | 24 | 1024 x 682 | 1.502 | **3:2** | 0 | 0 | 13 |
| `0xa000` | 25 | 6192 x 4128 | 1.500 | **3:2** | 0 | 47 | 1 |
| `0xa100` | 26 | 6192 x 4128 | 1.500 | **3:2** | 0 | 48 | 2 |
| `0xc000` | 27 | 2064 x 686 | 3.009 |  | 0 | 50 | 3 |
| `0xc100` | 28 | 2064 x 686 | 3.009 |  | 0 | 50 | 3 |
| `0xe000` | 29 | 3122 x 688 | 4.538 |  | 0 | 0 | 14 |
| `0xe010` | 30 | 3840 x 2160 | 1.778 | 16:9 | 0 | 0 | 6 |

## The five modes that share a picture record

`0x820`, `0x880`, `0x890`, `0x8c0` and `0x8d0` all read 5952 x 3348 from row 406 and share one
pair of picture records. `0x830` is the 50p one on this body. `0x820` is the odd one: 5612 wide,
3156 rows, row 502, first block 11. Read each mode's role off its own stock row before you patch
anything, because the mode numbering is not the same across bodies in this family.

## This body already has 3:2 modes

Six of the 31 are 3:2, and they are not leftovers:

| mode | window | what it is |
|---|---|---|
| `0xa000` / `0xa100` | 6192 x 4128 | full gate, 25.6 MP. Row 0, no video timing, read-out 800 and 1600 |
| `0x5002` | 3096 x 2064 | 2 x 2 binned, full field of view, has phase-detect and read-out timing |
| `0x5020` / `0x5220` | 2064 x 1374 | 3 x 3 binned, full field of view, video-shaped timing |
| `0x8000` | 1024 x 682 | thumbnail-sized |

6192 / 2 = 3096 and 4128 / 2 = 2064. 6192 / 3 = 2064 and 4128 / 3 = 1376, close enough to the
1374 the table carries. So these are the same field of view at half and one third resolution,
which is exactly the shape a "binned open gate" would need.

That was the most encouraging discovery of the whole project. Copying these modes' table rows
into a movie mode did not help (see `07-negative-results.md`, experiment 16), but the body also
carries a finished record set for the binned 3:2 window at `0xBC8F50` and for the full gate at
`0xBCA6C0`. See `10-record-families.md`.

## The aspect table is not the aspect control

There is a clean table of 16-byte entries at `0xBFFCD0`:

```
(id, 0, numerator, denominator, flags, 255, 0)
```

It enumerates 2:1, 4:3, 16:9, 8:5 and 18:9. There is no 3:2 entry, and it is the anamorphic
display list, not a sensor selector. On the first generation ZV-E10 a single aspect word could
flip the whole pipeline to 3:2. This body has no such word.
