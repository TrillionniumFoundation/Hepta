# Rebuilding the original AArch64 compiler on x86-64

[The previous path](COLD_ROWS.md) used a Linux AArch64 compiler to
build the x86-64 HIA compiler under emulation. [This script](reverse_cold.sh)
takes that 628,650-byte x86-64 image, rebuilds it and builds a compiler
that runs on x86-64 and emits Linux AArch64 products. It passes the
unaltered [cold.hepta](../hia_a64_cold/cold.hepta) through the new
compiler. The result agrees byte for byte with the original c3,
including the static Linux entry and observer.

## Reproduction

Use the paths from [COLD_ROWS.md](COLD_ROWS.md) and choose a new private
output directory REV on a filesystem permitting execution. The second
argument can instead be any ordinary file with the exact x86-64 seed
SHA-256 `763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.
The script uses Bash, mawk, sed and system file utilities on Linux
x86-64. This leg uses no QEMU, hosted language compiler or external linker.

```sh
bash "$WORD/reverse_cold.sh" "$ROOT" "$FRESH/x64/x2" "$REV" >reverse_cold.log
cmp reverse_cold.log "$WORD/reverse_cold.log"
cmp "$REV/products.sha256" "$WORD/reverse_cold.products.sha256"
cmp "$REV/receipts.txt" "$WORD/reverse_cold.receipts.txt"
(cd "$REV" && sha256sum --check --strict --quiet products.sha256)
```

For a direct comparison with the preceding AArch64 build, retain both
NEW and FRESH. The eleven AArch64 images in FRESH and the emitter in
NEW can be checked without launching any of them.

```sh
for image in "$FRESH"/arm/*; do
    cmp "$image" "$REV/arm/${image##*/}" || exit 1
done
cmp "$NEW/images/emitter" "$REV/arm/emitter"
```

The [receipt list](reverse_cold.receipts.txt) records 61 native processes,
including three refusals with exit status 2 and empty output.
The original wide source with only its entry selected is refused by the
x86-64 compiler. The new cross compiler rejects mode 4 and an unnormalized
v2 source. The [manifest](reverse_cold.products.sha256) binds 98 entries
including all 11 original text files, the seed, modified copy, packets,
compiler requests and output files. The [log](reverse_cold.log) lists the
principal digests.

| Output from the x86-64 run | Bytes | SHA-256 |
| --- | ---: | --- |
| Native reverse compiler | 285,341 | `51baaaafde3d81b2821cc5ed652e8384fc615abdf6248690de6523f9b98bdfd4` |
| Original c3 executable | 327,680 | `4cc3ed67ead7396869c26fe863e37a59b45d28d955d5ad6df04bf646bc507d0f` |
| Original c3 SSA packet | 303,952 | `e7909750bad8669be9a18034a2ca556b4018fd956930cf56fd722d915cae1cec` |
| Original c3 HIA text | 272,408 | `168a4239f086073ab1831590b0f070f92fe20653d65a1c4afc1025a473c783d5` |
| Original c3 object | 273,088 | `195cc8e8fe6cf0eebb822aab03429ea0ff97cbdc63bdfb0f601744ba150e0ce0` |
| AArch64 compiler targeting x86-64 | 655,360 | `255bf46c353abf094175a6072e3abd12cc63a208cb1280294fa8eb871b9fb59b` |

The HIA text is also compared directly with the range starting at byte
8192 of c3. The AArch64 indenter, normalizer, parser, emitter, adapter
and five row executables are rebuilt from source. Native HIA programs
parse each of the five scalar sources, emit bare scalar AArch64 code
and specialize a row program that is assembled for both architectures.
Only the locked tool images execute in this replay. Execution of the
arithmetic products is covered in [COLD_ROWS.md](COLD_ROWS.md).

## Local proof of the change

The script preserves the original sources and makes a separate
`generated/reverse.hepta`. It selects the existing x86-64 standalone
ABI in the header. The only body edits are in f22. Five block
signatures exceed the 16-parameter limit. The rewrite removes zero-based
slot 15 at b7 and slots 10 and 15 at b10, b11, b12 and b14. It updates
the corresponding seven incoming edges. All 552 blocks remain.
The maximum parameter count falls from 18 to 16.

Run the [independent source check](prove_reverse.py) in the Python
environment with Z3 4.15.4. This check is separate from the bootstrap.

```sh
python3 -IB "$WORD/prove_reverse.py" "$REV" >prove_reverse.json
cmp prove_reverse.json "$WORD/prove_reverse.json"
```

The [proof record](prove_reverse.json) is scoped to 64-bit usize and a
fixed 1 MiB workspace in the single-threaded caller. The checker locks
both sources, checks the surrounding functions and parses the actual
instructions in b5, b6, b7, b9, b10, b11, b12 and b14. It rules out
writes and calls in this region and checks that all incoming paths from
outside enter at b5. For each transition inside the region, the old
state carries the following invariant once b5 has successfully executed.

* Slot 3 addresses a readable eight-byte range. Slot 10 equals its
  little-endian workspace value.
* Slot 15 equals slot 3 plus 40 in wrapping u64 arithmetic.
* The new state agrees on every retained argument. Edges leaving the
  region must agree on all arguments.

The new blocks recompute the offset where needed. The single extra
workspace read takes place in b12 on loop exit. Its address and contents
are unchanged since b5. The solver checks equivalent load success and
branch selection in each block, then proves the projected state and
invariant on each of 13 outgoing edges, including the back edge. That
gives 29 unsatisfiable disagreement queries. Each edge also has a local
satisfying assignment under the invariant. These local assignments
do not assert reachability from process entry. Changing 40 to 41 or
reloading from a different slot must each produce a counterexample.

The proof covers the source-level projection under those assumptions.
It does not verify the ABI selection, the sed implementation for any
other input, the generated machine code or the compilers in general.
The retained executable identities are separate empirical checks.
