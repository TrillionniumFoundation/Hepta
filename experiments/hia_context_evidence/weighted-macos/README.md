# Native arm64 macOS check for weighted

Run from this directory with Python 3.9 or later. The controls use the adjacent
`six-targets` inputs. The runner is one Python source including the C caller.
Without `--run`, the runner checks identity and regenerates the expected digest only.

```sh
python3 -I -B test_native_macos.py -v
python3 -I -B -c "$(cat native_macos.py)" < ../six-targets/weighted-five.zip
```

On an arm64 Mac with Apple clang and macOS SDK already available, run

```sh
python3 -I -B -c "$(cat native_macos.py)" --run < ../six-targets/weighted-five.zip
```

Standard input accepts the pinned ZIP, its exact 515-byte
`arm64-apple-macos13.o` or a single line of standard Base64 for that object.
Only ZIP input checks the source and Core directly. In object mode those hashes
identify the reference build and `verified_zip_sha256` is null.
No files beside the script are required on the Mac when supplying stdin.

The runner asks `/usr/bin/clang` to link the original object and a small C caller
in a private temporary directory. It checks arm64, macOS deployment target 13,
the external `_weighted` symbol in an RX section and its 164 exact bytes before
invoking the temporary executable. The caller reports the live bytes before
and after the calls. The host's compiler, SDK, linker, loader, Python and local
temporary storage are trusted. Clang compiles the caller only. The system
linker may automatically ad hoc sign the local executable. This check does
not request certificates, change signing settings or install an app.

Success requires exit 0 and a single JSON result with `ok` and
`native_execution` both true. The Python oracle compares every uint64 result
with `(x*gain + bias - charge) mod 2^64` on 43 regenerated original rows and
the ordered 8×8×8×8 boundary grid, giving 4,139 rows and 4,128 distinct tuples.
Two separate calls with arguments (7,6,9,2) and (7,6,2,9) must yield 49 and 35.
The packed little-endian input/output rows excluding those controls must hash to
`e36f3402a6b7b2c3f5d2f34176f5fcbc427285edfd4180883fb50e8e76ab5ac5`.
Executable hashes can vary by Apple SDK, compiler or linker. The fixed object
and the linked and live function bytes must match across builds.
These finite checks cover one arm64 macOS executable. They do not test iOS,
LAN interoperability, performance or universal correctness.

## Observed run

[The native receipt](observed.json) records a successful run with the
full five-target archive on macOS 26.6.2, Apple clang 21.0.0 and arm64
Python 3.9.6. The linked bytes, the 164 bytes observed before and after
calling, and all 4,139 input/output rows matched their fixed digests.
The independent controls returned 49 and 35. Generate the input using
[the five-target instructions](../six-targets/README.md).
