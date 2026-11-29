# 5. Picture records: the table at 0xbc25a0

Drive modes are not read straight off the sensor tables. At start-up the camera builds a
per-mode record from them, and it is that record which programs the sensor. On this body there
is a 13-entry structure in the image that looks exactly like the source of those records.

> **Correction, see `10-record-families.md`.** The 13 entries are the sub-records of one record
> set, and the same structure repeats once per sensor window: fourteen sets, spanning 682 to
> 4160 rows, including one for the binned 3:2 window. `0xBC3158` is not a copy of `0xBC25A0`,
> it is a cropped variant of the same window.

## Shape

Two runs, 3000 bytes apart. They are not identical, see the correction above:

| | |
|---|---|
| copy A | `0xBC25A0` |
| copy B | `0xBC3158` |

Each entry is a run of small integers in a repeated shape:

```
crop, 3348, 3356, crop, 3348, 3356, ...
```

`3348` is the stock 4K window height and `3356` is the same value padded, so each entry looks
like (crop height, window height, padded height). The per-entry crop values differ (3008, 2996,
3284, 3252, 3036 ...), the window height does not.

## What happens when you edit it

| change | result |
|---|---|
| every `3348` to `3968` (26 sites over both runs) | **video mode reboots forever** the moment it is selected |
| the single `3382` field in both runs | boots, records, picture unchanged (still 2160 rows) |

The crash is the useful half of that. It proves the camera reads this table: a table nobody
reads cannot reboot a body. What it does not do is tell you the correct values, and a bare
height swap is not one of them.

## What a valid change looks like, from the published kits

The Arcane Lantern builders (`build_og_fx30.py`, `build_og_a6700.py`) do not copy bytes. They
fit a linear model to three stock record variants and then predict a new record:

* `fit_rules` looks at every 16-bit field and asks which rule maps the stock variant A onto
  variants B and C consistently. The candidate rules are `H`, `H/2`, `H/4`, `p`, `2f2`,
  `H+2f2` and `row`.
* `apply_rules` then evaluates those rules for a target geometry.
* The record is assembled with **frame `(5976, H)` and crop `(12, 4, 5952, H - 8)`**.

That last line is the part I was missing for a long time. The crop height is not the window
height, the frame is wider than the crop, and all of it has to agree before the camera will use
the record.

`tools/fit_rules.py` is that model reduced to plain Python, so you can run the fit against any
body's stock records and see which fields scale and which do not.

## This body keeps records differently from the A6700

Worth knowing before you port anything:

* A6700 stores its records **in RAM**. The region in its image that looks like a record table is
  actually a table of pointers (`0xF383xxxx`).
* The ZV-E10 II keeps this 13-entry table **in the image**, and its runtime state is encrypted
  (see the next document).

That is why the A6700 kit's "record-diff" bytes corrupted me: on that body they are addresses,
not data, and on mine they landed on real content.
