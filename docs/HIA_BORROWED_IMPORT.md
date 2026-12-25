# Explicit HIA borrowed-buffer import

This separate Linux x86-64 entry reads one Core JSON module on stdin and
emits a relocatable ELF containing the existing borrowed `f0` calling
convention on stdout. It never adds public scalar exports. The original
Agent stdio and scalar importer keep their existing admission rules.

## Use

Use a clean checkout and a fresh absolute directory outside the source tree
for `work`. The standard HIA seed toolchain is required during the build.

```bash
set -euo pipefail
umask 077
python3 -IB tools/replay_hia_selfhost_cold.py --output "$work/cold.json"
python3 -IB tools/build_hia_borrowed_import.py \
  --compiler "$work/cold.cold/qualification.evidence/B3.image.bin" \
  --cold-report "$work/cold.json" --output "$work/import"
"$work/import/hia-import-borrowed-elf" \
  < examples/hia_safe_core/guarded_update.core.hepta > "$work/update.o"
readelf -Ws "$work/update.o"
python3 -B -m unittest tests.test_hia_borrowed_import
```

The build driver checks the current cold report, compiles the HIA importer
and packer, and invokes the HIA packer. The resulting command contains the
importer and the compiler. It needs neither Python nor a linker at run time.
The consumer test uses GNU ld to link the emitted object and C to call it.

## Admitted source

The module must contain a single v8 or v9 function. A `readbuf` or `mutbuf`
first argument is followed by at most six `usize`, `u8`, `u32`, `u64` or
`bool` arguments. The only result is `u32`. No export list or loan-return
metadata is accepted. Reserved module names and the adapter name
`hia_entry` are excluded. The normal compiler limits and operation checks
still apply. The wrapper uses v9 word loads. An input marked v8 retains its
word-operation restriction. Any feature introduced beyond v9 needs a
separate design review before the input revision list changes.

## Host contract

The ELF symbol `f0` takes three pointer/length pairs in the System V ABI.
The pairs describe readable input, mutable output and a mutable argument
frame, in that order. The caller owns all three live, bounded, disjoint
regions for the entire call. The host is responsible for address validity,
lengths, synchronization and link/load identity. The frame must contain
exactly one little-endian 64-bit word per trailing parameter in signature
order. A nullary tail needs a frame length of zero. A boolean is 0 or 1.
Narrow unsigned values must fit their declared width.

The adapter checks the frame and passes only one selected region to the
original function. The reader sees only the first region. The writer sees
only the second. The adapter reads its frame without modifying it. The
return value is zero-extended. A bad frame or invalid narrowed argument
traps before the call. The native trap is UD2. A caller handling traps
must provide process isolation. Writes made by an arbitrary callee before
its own trap are not transactional.

The tests compare two independently written wrappers byte for byte and
run a native caller over the two original examples and a mixed signature.
They check 131,333 returns and fourteen expected traps with shared-memory
readback. This does not establish correctness of arbitrary functions,
host pointers, the platform loader or every compiler transformation.
