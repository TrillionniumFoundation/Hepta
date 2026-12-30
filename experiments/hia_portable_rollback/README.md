# Optional delayed writes for portable mutable HIA

`hia-mutable` preserves the original immediate-write semantics. `hia-rollback` accepts the same single-function readbuf/mutbuf source and C ABI but stages all writes privately. Select the command explicitly. A trapping original may intentionally publish earlier writes. Choosing this mode changes that observation and is inappropriate when a program depends on partial writes.

The public HIA profile has one mutable root, no second scratch loan and no helper calls. The native backend can allocate private stack storage without adding a public operation or exposing a third root. `transaction.patch` is a patch to the actual HIA assembly emitter. The pinned `hia-all` seed builds this variant on Linux x86-64. The same emitter supports x86-64 Linux, ARM64 Linux, Android ARM64, macOS ARM64 and iPhoneOS ARM64. No external C wrapper, Python, compiler optimizer or assembler participates in user program translation. Python and independent assemblers support optional authoring and tests.

## ABI and write visibility

The existing prefix rejects excessive sizes, nonempty null roots, address wrap and overlapping nonempty inputs and outputs before any data access. The new code rejects a stack subtraction underflow or a root intersecting its frame with status 4. On x86-64 this also excludes the return-address word. Status occupies the upper 32 bits of the returned u64. The result occupies the low 32 bits.

- Frame bytes are `1168 + round_up(output_size,16)`, at most 66,704. The first 1,152 bytes hold the existing 144 scalar slots. Bytes 1,152 through 1,167 save the destination and incoming stack pointer. The remainder holds a private initial copy of the output. Stack movement touches each 4 KiB step and the final low address.
- The mutable base changes from the caller's output to that private copy. Every byte/word load or store, range operation, branch and loop sees staged writes. The existing checked operations and hardware trap instructions stay in the function.
- Each normal return tests the high status word, copies the full result buffer only on success, restores the stack pointer and returns. A hardware trap never reaches this commit. Nonzero ABI errors leave the caller's bytes unchanged.
- Supply mapped, initialized, readable and writable output, a stable readable input, exclusive access, distinct backing storage and sufficient stack space. Addresses must be ordinary untagged process pointers. Different virtual addresses aliasing the same backing violate the contract. Stack probing cannot guarantee stack availability.
- Commit itself is a byte loop. There is no atomic publication to concurrent readers, crash recovery during commit, I/O rollback, trap recovery, stack unwinding or secure erasure of scratch. The guarantee is limited to HIA traps before commit and explicit ABI errors under the contract. A debugger or signal handler inspecting private stack storage is outside this model.

Output length `m` adds one m-byte stage and one m-byte commit on success even for tiny edits. Trap paths skip commit. Across these programs text grew by 200 or 241 bytes on x86-64 and 196 or 240 bytes on ARM64. The pre-existing machine-code size limits still apply. A near-limit source may be refused in this mode.

## Replay

From a Hepta checkout set `HEPTA` to the source root, `ALL` to the pinned Linux HIA seed, `M` to the existing `hia_portable_mutable` directory, and `WORK` to an existing private empty working directory. Run the commands below from this experiment directory. The build requires GNU tools and patch.

```sh
bash build.sh "$HEPTA" "$ALL" "$M" "$WORK/bin"
"$WORK/bin/hia-rollback" --describe
"$WORK/bin/hia-rollback" arm64-apple-ios16.0 < "$M/reverse.hepta" > "$WORK/staged.o"
"$WORK/bin/hia-mutable" arm64-apple-ios16.0 < "$M/reverse.hepta" > "$WORK/original.o"
```

For the regression use Python with Z3 4.15.4, Clang and LLD including ld64.lld in /usr/bin, GNU as and qemu-aarch64. The executable hashes are intentionally tied to the recorded toolchain. `--build-only` reports identities without executing generated test code. The independent source regeneration also checks the reviewed `author.py` of the mutable experiment.

```sh
python3 -IB author.py "$HEPTA" "$M" > "$WORK/generated.inc"
cmp "$WORK/generated.inc" "$WORK/bin/transaction.hepta.inc"
python3 -IB fragments.py
python3 -IB bounds.py > "$WORK/math.json"
python3 -IB replay.py --hepta "$HEPTA" --mutable "$M" --install "$WORK/bin" > "$WORK/replay.json"
cmp "$WORK/replay.json" results.json
python3 -IB cost.py --mutable "$M" --install "$WORK/bin" > "$WORK/cost.json"
```

All 11 programs were generated in v1 and v2 for all five targets in both modes. Every function body matched an independent mnemonic assembly. The tests checked actual linked bytes, including all guards and returns, then ran the pinned Linux images. The original and alternative each ran 624 isolated calls on Linux x86-64 and 624 through Linux QEMU ARM64. Per image, 368 normal calls matched the VM, 154 ABI errors preserved memory, and all 102 traps still raised SIGILL. The eight formerly changing VM trap cases appear in sixteen memory layouts per image. Partial writes went from sixteen to zero. Every run compared the entire shared 393,216-byte mapping. The mobile links in this experiment use LLD without a platform SDK. There was no device run.

`bounds.py` checks local frame, address and byte-store properties with satisfiable premises and three counterexample controls. It assumes the described instructions' semantics and does not prove the complete ISA implementation, emitter or program. `cost.py` uses separately compiled HIA objects, a fixed Clang caller with LTO off, final byte checks and ten alternating measured rounds. On the shared x86-64 host, median full 65,535-byte prefix copy time rose from 14.53 to 41.57 microseconds and the byte-mix loop rose from 207.99 to 234.21 microseconds. These local observations have no portability or performance guarantee.
