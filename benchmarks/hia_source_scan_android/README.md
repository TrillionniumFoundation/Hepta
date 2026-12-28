# Android ARM64 source scans across process restarts and library reloads

One physical Android 16 device (API 36) ran the same eight HIA functions
as the [first device study](../hia_source_scan_arm64/README.md). The test
launched two fresh ART processes, with a separate native process between
them. That native process opened and closed the same library twice. All
three processes exited with status zero and empty captured stderr. The
operator confirmed the bound device, file hashes and removal of the
temporary files and directory. No application was installed.

The check covers JNI entrypoints in the shell ART runtime, direct Bionic
loader calls and native in-memory scan timings. Android Activity, service,
package, permission and app-sandbox lifecycle behavior remains untested.
There is no Java class loader unload assertion. This benchmark does not
change the production ABI or extend HIA admission beyond the three pinned
Core identities in the AArch64 experiment.

## What was observed

1. A Linux host rebuilt the direct AArch64 ELF objects from the
   [same source checkout](https://github.com/TrillionniumFoundation/Hepta/commit/f94386a753e5812a18f73afab68d749010ac271d).
   The four object hashes and all eight function hashes match the first
   Android experiment. The NDK linked them into a single shared library
   with a native observer and two C++ controls. The device operator
   independently reproduced the objects before deployment.
2. Each `dalvikvm64 -Xcheck:jni` process loaded the library through
   `System.load`. Java obtained all eight complete function bodies as byte
   arrays and computed their SHA-256 values before and after the workloads.
   Each process also ran 197 JNI controls covering null, heap and direct
   buffers, invalid indexes, offsets and extents, tails, unaligned loads
   and the NEON accumulator flush boundaries. The bridge accepts explicit
   offsets relative to the direct buffer's base and capacity. Java passed
   slices whose capacities exactly matched the two streams.
3. Java hashed both complete direct buffers before and after the calls.
   The native reader compared each byte with a second file read after
   each workload. All four phases checked the eight loaded function bodies
   against expected bytes inside the shared library, before and after
   each input. The host matched every chunk with its independent oracle.
4. The native process checked `RTLD_NOLOAD` before loading, looked up
   `scan_execute` through both the active handle and an additional
   `RTLD_NOLOAD` handle, verified equal function addresses, released
   both references, and required a failed `RTLD_NOLOAD` lookup after
   each close. The second load also required a fresh zeroed run counter.
   These checks concern loader state. They do not prove physical page
   eviction or memory reclamation.
5. The second ART invocation had a distinct process ID. The three
   retained stdout files replace process IDs with ordinal numbers
   1, 2, and 3. All other output bytes remain intact. The private raw
   captures are necessary to recheck the original IDs and stdout hashes.

## Android timings

The two streams contain 3,832 files, 105,973,589 bytes and 102 bounded
chunks in total. The four HIA variants use 8-, 64- and 128-byte scalar
batches and the specialized 128-byte NEON path. The C++ controls use
the original loop and the matched explicit NEON algorithm, both compiled
with NDK Clang++ at `-O3`. No Rust Android performance result is claimed.

Each phase performed one warmup and 24 measured rounds on each of four
tasks. The six-arm order placed each arm in each position four times and
each ordered pair adjacent four times. The experiment retained 2,304
complete scan times. A native monotonic clock measured the chunk calls and
result collection. Compilation, loading, JNI entry, file I/O, validation
and printing are outside the timed interval. The runtime selected the
cores and their frequencies. This is a single device observation with
a fixed phase sequence, so differences between phases cannot establish
an overhead for JNI or loading.

Median milliseconds per complete stream are shown for the 128-byte HIA
paths and matched explicit C++ NEON control. The offline audit displays all
six arms.

| Phase | Stream | Count | HIA scalar | HIA NEON | C++ NEON |
| --- | --- | --- | ---: | ---: | ---: |
| First ART | HIA | LF | 7.2848 | 1.5442 | 1.4955 |
| First ART | HIA | Starts | 6.3383 | 1.5426 | 1.5030 |
| First ART | Other | LF | 8.1986 | 1.7348 | 1.6864 |
| First ART | Other | Starts | 7.0975 | 1.7380 | 1.6810 |
| Native first load | HIA | LF | 7.2565 | 1.5333 | 1.4976 |
| Native first load | HIA | Starts | 6.3089 | 1.5327 | 1.4991 |
| Native first load | Other | LF | 8.1372 | 1.7306 | 1.6822 |
| Native first load | Other | Starts | 7.0764 | 1.7275 | 1.6805 |
| Native reload | HIA | LF | 7.2538 | 1.5355 | 1.4955 |
| Native reload | HIA | Starts | 6.3051 | 1.5383 | 1.4997 |
| Native reload | Other | LF | 8.1412 | 1.7227 | 1.6800 |
| Native reload | Other | Starts | 7.0838 | 1.7180 | 1.6770 |
| Second ART | HIA | LF | 7.2935 | 1.5409 | 1.5064 |
| Second ART | HIA | Starts | 6.3387 | 1.5488 | 1.5070 |
| Second ART | Other | LF | 8.1776 | 1.7329 | 1.6759 |
| Second ART | Other | Starts | 7.1091 | 1.7336 | 1.6874 |

For the same 128-byte Core, HIA NEON reduced median elapsed time by
**75.5–78.9%** against HIA scalar. HIA NEON took **2.2–3.4% longer**
than matched explicit C++ NEON. It finished ahead of C++ NEON in 24
of 384 paired rounds. An earlier pilot was used to add the positive
`RTLD_NOLOAD` check. These data cover only the final run with that check.

## Verification and replay

Use `python3 -IB audit.py` in this directory for the offline audit.
Keep the sibling `hia_source_scan_arm64` and `hia_source_scan_plan`
directories in place. The audit checks the retained logs, prior objects,
tool inputs, sample coverage, process relationships, counts, timing
projection and both compiler controls.

The build host used Linux x86-64, NDK 26.2.11394342, javac 21.0.13.1
targeting Java 8, and D8 8.2.2-dev. The NDK target is API 26. Keep the
historical input checkout separate and clean.

```sh
set -eu
root=/absolute/path/to/Hepta-at-f94386a
work=$(mktemp -d)
export TMPDIR="$work"
python3 -IB build.py --source "$root" --ndk /absolute/path/to/ndk/26.2.11394342 \
    --out "$work/built"
```

Use a previously authorized ARM64 device and the private tool/device
manifest from the Android scalar qualifier. Use the verified build hash
printed on the build host. On a separate operator host transfer just
`build.json`, `classes.dex`, `libheptascan.so` and `reopen` into the
operator's build directory. The driver checks their hashes before
temporary deployment. It sends those three binaries and the public
corpus to a fresh private directory and does no installation.

```sh
python3 -IB run.py --source "$root" --built "$work/built" \
    --build-sha256 "$verified_build_sha256" \
    --tool-device-manifest /absolute/path/to/private-tools.json --out "$work/observed"
python3 -IB redact.py --observed "$work/observed" --out "$work/projected"
```
