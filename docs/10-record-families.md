# 10. The record sets, corrected

`05-picture-records.md` describes "a 13-entry table at `0xBC25A0`". That description is wrong in
one important way: those 13 entries are not the table, they are the sub-records of one set, and
the same structure repeats once per sensor window. This file replaces that section. The old file
is left as it was written, because the experiments in it are still real.

Everything below is measured from firmware 1.02. What is *not* measured yet is the last section.

## The shape of one set

Each set begins with a head of eight u16:

```
W+8, H+8, 0, 0        W+8, H+8, border_x, border_y
```

and then about thirteen sub-records of 0x18 to 0x24 bytes in the shape

```
W, H, 0, 0            W, H, border_x, border_y      W-border_x, H-8, 0, 0
```

Which means the kit relation `crop = (bx, by, W-bx, H-8)` was not invented by the kit authors.
It is the layout this body already uses, and the full-gate set carries it too with a different
border.

`W` is the half-width of the window: the picture processor works each window in two halves, so
`3008` corresponds to the 5952-wide 4K window and `3136` to the 6192-wide full gate.

## The sets that are in the image

`tools/families.py` regenerates this list into `data/record_families.csv`.

| offset | half-W | H | border |
|---|---|---|---|
| `0xBBDF88` | 3008 | 3140 | 12, 4 |
| `0xBBF6F8` | 1984 | 2168 | 12, 8 |
| `0xBC0E68` | 2880 | 3156 | 12, 4 |
| `0xBC25D8` | 3008 | 3348 | 12, 4 |
| `0xBC3E98` | 1920 | 1080 | 4, 4 |
| `0xBC4924` | 1984 | 1116 | 4, 4 |
| `0xBC54DC` | 1984 | 1116 | 4, 4 |
| `0xBC6070` | 2368 | 2620 | 12, 6 |
| `0xBC77E0` | 2064 | 682 | 4, 2 |
| `0xBC8F50` | 2064 | 1374 | 4, 4 |
| `0xBCA6C0` | 3136 | 4160 | 26, 20 |
| `0xBCC9E8` | 3136 | 4160 | 26, 20 |
| `0xBCED10` | 2064 | 682 | 4, 2 |
| `0xBD1038` | 1952 | 2168 | 12, 8 |

Fourteen sets, ten distinct geometries. `H` is the height the set is built for: it equals the
sensor window height for the movie sets (`3348` for 4K, `3156` for the 5612-wide mode) and is 32
rows more for the full gate (`4160` against a 4128-row window).

Two consequences, both of which contradict what `08-next-steps.md` says:

* **This body has record sets for its own 3:2 windows.** `0xBC8F50` is the binned 3:2 window
  (`0x5020` / `0x5220`, 2064 x 1374, border 4). `0xBCA6C0` is the full gate. Nothing has to be
  invented for either; the values are already in the file.
* **The sets have different heights, so a fit across them has data.** Path A in
  `08-next-steps.md` assumed the body had one height, `3348`, and that the fit had to come from
  another body. There are ten geometries here, spanning 682 to 4160.

## `0xBC25A0` and `0xBC3158` are not two copies

`05-picture-records.md` calls them copy A and copy B. They are not byte-identical: 936 of the
first 4096 bytes differ, and the differences start at offset 0.

```
0xBC25A0   1568  1582  3320  3382   16  3304  3356   28 ...
0xBC3158   1632  1678  3384  3382 2664  3328  3356 2664 ...
```

The 13 sub-record offsets are the same in both runs, the widths are not, and the horizontal
origin is `2664` instead of `16`. Read as a pair, that is one full-window set and one cropped set
for the same window height, not a duplicate. Editing both at once, which experiment 9 did, edits
two different frames with one set of values.

## What fits on the sensor

Every height experiment so far asked for a window that does not exist at the origin it used.

The full gate is 6192 x 4128 at row 0. Stock 4K reads rows 406 to 3754.

| target | rows needed | rows below row 406 | fits |
|---|---|---|---|
| 5952 x 3348, stock | 406 .. 3754 | 3722 | yes |
| 5952 x 3722 | 406 .. 4128 | 3722 | exactly |
| 5952 x 3968, true 3:2 | 80 .. 4048 | 246 short | no |

So `5952 x 3968` from origin 406 asks for 246 rows below the bottom of the sensor, and "no change
at all" is a reasonable thing for the pipeline to do with that request. A true 3:2 window at 5952
wide needs the origin moved up to about row 80. Experiment 7 moved it to 214, which is still 246
rows too low for a 3968-row window, so the two fields were never moved in a combination that
could have worked.

The output side is already consistent with itself: `3840/5952 = 2160/3348 = 2560/3968 = 0.64516`.
A taller window at the same width needs no change in the scaler ratio at all, only in the height
of what it is asked to produce. The container half that already works is the correct container.

## What is still unproven

Measured, from the image alone: the offsets, the head shape, the borders, the sub-record shape,
the thirteen `3348` values inside `0xBC25D8`, and the `2064 x 1374` values inside `0xBC8F50`.

Not measured: that these are the records the camera programs the sensor from. The crash in
experiment 9 proves the region at `0xBC25A0` is read, which is not the same thing. The way to
settle it offline is to fit the field rules across ten sets, hold one out, and see whether the
model reproduces it exactly. That costs no camera time, and it is the first step of Path A in
`08-next-steps.md`.
