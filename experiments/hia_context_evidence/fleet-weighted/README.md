# One weighted ZIP across two native targets

`observed.json` summarizes seven configured slots. Each receipt reports a native
run of the same ZIP. Every row matches the independent uint64 oracle
`(x * gain + bias - charge) mod 2^64`. Per run, the ordered 43 original rows and
8⁴ boundary grid give 4,139 rows, 4,128 distinct inputs and two additional
argument-order checks returning 49 and 35. The total is 28,973 matched rows
plus 14 controls, with no increase in distinct input coverage.

| Receipt slots | Native target | Python | Receipts |
| --- | --- | --- | ---: |
| linux-1, linux-2 | Linux x86-64 | 3.12.3 | 2 |
| linux-3 through linux-5 | Linux x86-64 | 3.14.4 | 3 |
| macos-1, macos-2 | macOS arm64 | 3.9.6 | 2 |

There are three distinct receipt contents. The slot count comes from the
operator's configuration. Files inside each table row are byte-identical.
`macos-1` includes the earlier `weighted-macos/observed.json` observation
once. No hardware identifiers were collected. The receipts cannot establish
unique physical device counts, distinct distributions, or authenticity of
remote execution. The runners perform no network communication. No LAN
discovery, phone installation, performance or general language claim follows.

## Check the recorded results offline

In this directory, use standard CPython 3.9+ on Linux or macOS.

```sh
python3 -I -S -B compare.py
python3 -I -S -B test_replay.py -v
```

The default check pins the seven exact files, both runners and the prior Mac
observation. It validates the complete JSON structures and recomputes the
reference row digest. The tests also check the previous 43 rows against
`../six-targets/six.json`, both call fixups, permissions and negative cases.
The canonical receipt hashes use compact sorted JSON. Neither command calls
native HIA code.

## Replay on each target

Each runner is a single source file. Send its contents as the argument to
`-c` and the original 17,847 ZIP bytes on stdin. Omitting `--run` skips native
execution. Linux requires a 64-bit x86-64 userland, 4 KiB pages, a clean
loader environment, procfs, memfd sealing, a compatible dynamic loader and
a policy permitting the sealed library. The Mac needs Apple clang and SDK.

```sh
# On Linux
python3 -I -S -B -c "$(cat replay_linux.py)" --run < ../six-targets/weighted-five.zip

# On an arm64 Mac
python3 -I -B -c "$(cat ../weighted-macos/native_macos.py)" --run < ../six-targets/weighted-five.zip
```

Successful runners return exit 0 and one JSON object with `native_execution`
true. To check fresh outputs together, save stdout separately and pass just
those paths to `python3 -I -S -B compare.py linux.json mac.json`. This mode
requires both platforms and zero Mac linker diagnostics. It counts submitted
receipts, without adding the saved observations. The packed SHA-256 over the
little-endian four inputs and output per row, excluding extra controls, must be
`e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5`.

## Linux link and trust boundary

The Linux runner accepts only the exact ZIP. It checks source, Core, object,
277 original text bytes, symbols and both PLT32 relocations, then fills a
fixed-layout stripped shared ELF. Its entire 13,072 bytes must match the
independent GNU ld 2.44 reference. Its 309 RX bytes, including PLT, also
match the earlier `portable-loader` run. There is no dependency on an installed
linker during replay. The sole import is an unversioned `abort` resolved by
the host process. No library version or DT_NEEDED name is hardcoded.

Only the reviewed shared image reaches the system loader. Its anonymous
file blocks writes, growth, shrinkage and further seal changes. The runner
checks the sealed file, inode, R/RX/R mappings, live code and resolved abort
slot before and after calling `weighted`. It closes the loader handle and
file descriptor, reporting whether the mapping disappeared on dlclose.
All five recorded Linux slots reported unmapping. Loaders retaining the
same mappings until process exit can report false. The runner leaves no
application files. A failed policy or integrity check has no fallback.
The local OS, loader, Python runtime and scripts remain trusted.

An optional independent reference rebuild on Linux with GNU ld 2.44 and
unzip is shown below. Other linker versions may lay out ELF metadata
differently. The expected shared SHA-256 is
`07cf922dc23435df2d81b769cd0c486801f538a3d8b53f71520788e1fd016246`.

```sh
(
  set -eu
  d=$(mktemp -d)
  trap 'rm -rf "$d"' EXIT
  unzip -p ../six-targets/weighted-five.zip x86_64-unknown-linux-gnu.o > "$d/weighted.o"
  (cd "$d" && ld -shared --build-id=none -soname libhia_weighted.so \
    -z noexecstack -z relro -z now -s -o libhia_weighted.so weighted.o)
  sha256sum "$d/libhia_weighted.so"
)
```
