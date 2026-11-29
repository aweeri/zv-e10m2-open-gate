# 1. Getting the firmware out

## Where the update lives

Sony's global support pages answer 403 to non-browser clients. The Japanese imaging site does
not, and serves the same file:

```
https://support.d-imaging.sony.co.jp/www/cscs/firm/?mdl=ZV-E10M2
```

Scrape the `data-url` off the download button. It needs the query suffix `?fm=jp&upid=&s_tc=`
or you get a 404. The download is roughly 1 GB, named `BODYDATA.DAT`.

For the body I worked on:

| | |
|---|---|
| model | ILCE-ZVE10M2 (ZV-E10 II) |
| firmware | 1.02 |
| size | 1,091,548,640 bytes |
| sha256 | `32002491f873f6e4e2c607b1254195b079b3eefa59b5f61b0639e205bba64faf` |

Check the hash before you analyse anything. Every offset in this repository assumes 1.02.

## Decrypting

`fwtool.py` (ma1co, and the DavidBuchanan314 fork) stops at CXD90045 and raises
"No decrypter found" on Gen5 bodies, which includes the A6700, the FX30 and the ZV-E10 II.
What worked for me was OlliV's `fx30_fw`:

```
git clone https://github.com/OlliV/fx30_fw
python3 fx30_fw/tools/decrypt_fdat.py BODYDATA.DAT fdat.bin    # needs pycryptodomex
python3 fx30_fw/tools/fdat_to_tar.py fdat.bin fw.tar           # UDTRFIRM -> tar
```

If the header magic reads `UDTRFIRM`, the decryption worked.

## Extracting without root

`0700_part_image/dev/` holds the partition images. They are a mix of vfat and ext2, both of
which you can read from a container with no root by unpacking the tools out of `.deb` files:

```
apt-get download e2fsprogs libext2fs2t64 libss2 mtools
dpkg-deb -x PACKAGE.deb x/
mcopy -n -i nflasha3 ::* out3/                                  # vfat partitions
LD_LIBRARY_PATH=x/usr/lib/x86_64-linux-gnu x/usr/sbin/debugfs -R "rdump / ./out" nflasha15
```

**Read the block size before any offset maths.** `debugfs -R "stats" nflasha15` says 1024, not
4096. A 4 KB assumption maps every file to the wrong block and produces confident nonsense.

## The four files that matter

| file | size | what it is |
|---|---|---|
| `dev/n8/cpapp-b.bin` | 17,387,368 | coprocessor image: sensor driver, drive-mode records, the record calculator |
| `dev/n3/av-cam.bin` | 13,449,960 | image processor: ISP, scaler, encoder requests |
| `dev/n15/lib/libmpr.so` | - | MP4 container library, track dimensions |
| `dev/n8/DmmCfg.bin` | 43,652 | memory manager config, including the movie raw buffer |

Two architecture notes that cost me time:

* `cpapp-b.bin` is **ARM32 / Thumb**.
* `av-cam.bin` is **AArch64**, and it is stripped. No `ExlHelper`, no `CalcCrop`, no function
  names at all, so cross-generation recipes that name functions do not transfer by symbol.

## Identifying what you have

`tools/extract_modes.py` prints the mode table and exits non-zero if the table does not look
like a 31-mode sensor table, which is a cheap way to confirm you extracted the right file from
the right firmware.
