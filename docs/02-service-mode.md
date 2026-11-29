# 2. Talking to the camera

## Mass storage first

`pmca-console.py info` reads model, product code and firmware version over mass storage with no
service mode involved. Do that before anything else: confirm the body is running the firmware
you analysed.

USB identities on this body:

| state | id |
|---|---|
| service / mass storage | `054c:0ee6` |
| idle, bus powered | `054c:096f` |

## The command that does not exist here

`SonySenserCamera.readMemory()` (SONY_PFUNC_MemoryDump, `0xff03`) is rejected with error 128 on
the ZV-E10 II at every base I tried (`0xffff0000`, `0`, `0x100000`, `0x1800000`, sizes
`0x200` to `0x1000`), while `readHasp()` and the backup read work in the same session. Error 128
means the command is not available on this body, not that the address was wrong. Do not spend a
session hunting addresses.

The backup read is worth having anyway. It returns about 2.5 MB and 28,000 properties, and it
is my own settings and serial number: keep it off any repository.

## The helper trick

Every kit, including the read-only ones, works the same way. Write a shared object to
`/tmp/jiritsu/libJit.so`. The camera's own file-write command loads it, its constructor runs
inside the service process, and it is deleted in the same session.

That is worth understanding precisely: **a helper run is a flash write** to the service
partition (`nflasha6`), so it is not "nothing was touched". The service partition is not
boot-critical, but the statement still matters if you are telling someone what you did.

Build helpers with zig, no cross toolchain needed:

```
pip install ziglang
python -m ziglang cc -target aarch64-linux-gnu -std=gnu11 -O2 -fPIC -shared \
  -nostdlib -ffreestanding -fno-builtin -fno-stack-protector \
  -Wl,-soname,libJit.so -Wl,--no-undefined -Wl,-z,now \
  -Wl,-z,max-page-size=4096 helper.c -o libJit.so
```

Two traps:

* **The 5 second USB timeout.** `SET_FILE2` does not answer until the constructor returns, and
  the default timeout kills the run at 5 s. Raise it, or ymy long scan dies halfway and looks
  like a crash.
* **The result file lives on the camera's RAM disk.** If the helper takes the service process
  down, the body reboots and the result file is gone. A missing result means "the camera
  restarted", not "the helper never loaded".

A third one, which cost me two runs on the same day: the helper writes to the path compiled into
it, while the runner fetches its own path. A mismatch reports `result status 0x10000006, 0 bytes`
and looks exactly like a crashed helper.

## Where things are at runtime

`/proc/cmdline` names the reserved spans, and that is the map you should trust:

| span | contents |
|---|---|
| `0x401000000` (16 MB, executable) | `av-cam.bin`, byte identical to the extracted file over `0x110000-0x3F0000` |
| `0x410200000` (199 MB, uncached) | main reserved window; `cpapp-b.bin` sits at `0x41A000000` |
| `0x424000000` (194 MB) | second reserved window |
| `0x400040000` | kernel log, 256 KB |
| `0x400020000` | boot time |

So a coprocessor site is `0x41A000000 + file_offset`, read and written with a plain `pread` and
`pwrite` on `/dev/mem`. No DMA call, no crash risk, no address guessing. The DMM server's
working copy of `DmmCfg.bin` sits at `0x413208E00` in the same window.

The low range `0x0-0x1000000` returns `-EIO`, so do not try to read from zero.
