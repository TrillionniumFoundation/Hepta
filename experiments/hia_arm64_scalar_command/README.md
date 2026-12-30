# One native HIA command for four ARM64 scalar targets

The command runs on Linux x86-64. It reads a target and one primitive
Core v8 document on stdin and writes a complete relocatable object on
stdout. A single HIA process checks the target and Core, constructs the
scalar records, emits A64 instructions and writes the selected object.
The host never constructs or forwards an intermediate packet.

## Request format

Prefix the same unmodified JSON with exactly seven case-sensitive ASCII
characters and one LF byte. There is no default target. The private
command accepts one request per process. Use the output only on exit 0.

| Prefix before LF | Target | Object |
| --- | --- | --- |
| `linux64` | `aarch64-unknown-linux-gnu` | ELF64 AAPCS64 scalar leaf |
| `android` | `aarch64-linux-android` | ELF64 AAPCS64 scalar leaf |
| `macos13` | `arm64-apple-macos13` | Mach-O platform 1, minimum 13.0 |
| `ios16.0` | `arm64-apple-ios16.0` | Mach-O platform 2, minimum 16.0 |

Linux and Android deliberately share the same generic ELF object for
these freestanding integer functions. Its bytes cannot identify the OS.
The caller and linker must select the target. The Linux scalar layout
differs from the general Linux Core backend. Both Mach-O routes write
device platform metadata. The tested subset has one function, one
block, an ordinary export of 1–128 bytes, up to six parameters, one
result, no effects and up to 64 operations. The operations are constants
and wrapping addition, subtraction and multiplication on u8, u32 and u64.

## Reproduce

Use Bash on Linux x86-64 with awk, GNU patch and file utilities. Set
`SEED` to the absolute path of the trusted G3 compiler from the
[private seed build](../hia_seed_release/README.md). Start from
the repository root. The sample is the first portable Core fixture.

~~~sh
set -euo pipefail
D=experiments/hia_arm64_scalar_command
base=$(mktemp -d)
bash "$D/build.sh" "$SEED" "$base/native"
for target in linux64 android macos13 ios16.0
do
    { printf '%s\n' "$target"; cat "$D/portable.json"; } |
        "$base/native/command" > "$base/$target.o"
    cmp "$base/native/$target.o" "$base/$target.o"
done
~~~

[build.sh](build.sh) pins the [inputs](inputs.sha256) and applies
[the HIA changes](scalar.patch) to private copies of four original
[bootstrap modules](../../examples/hia_bootstrap). The two JSON parser
passes in admission and extraction start after the checked eight-byte
prefix. [The entry](entry.hepta.inc) passes the identical read-only input
to both stages and clears both mutable buffers before reusing them.
Lowering and object writing check explicit counts against actual buffer
capacities. The A64 instruction cursor occupies offset 24 until the body
is complete. The text length then replaces it. Each read-only borrow
ends before the underlying buffer can be written again.

[The source join](join.awk) renumbers direct calls and functions in
the fixed module order. The [merged source](sources.sha256) contains
144 functions and 2,197 blocks. The original G3 compiler refused this
unit with status 2 and empty stdout and stderr. The script uses G3
to build the existing [wide compiler shim](../hia_wide_direct/README.md).
The wide and budgeted HIA compilers both compile the entire merged unit
and must return the same [command](products.sha256). Every new executable
is checked against its expected digest before use. The seed and both
compilers share implementation history. No Python, LLVM, external
assembler or linker participates in the sample build.

## Independent checks

The [source and object audit](audit.py) uses the project Python environment
and z3-solver 4.15.4. The [ABI check](abi.py) also needs LIEF 0.17.6,
Unicorn 2.1.4 and an LLVM 20.1.8 bin directory containing clang, ld.lld
and ld64.lld. The exact tool version strings appear in the ABI report.

~~~sh
python -B "$D/audit.py" "$base/native" > "$base/result.json"
cmp "$D/result.json" "$base/result.json"
python -B "$D/abi.py" "$base/native" "$LLVM_BIN" > "$base/abi.json"
cmp "$D/abi.json" "$base/abi.json"
~~~

Two clean builds on one host reproduced both reports.

* The [audit result](result.json) covers 77 distinct documents and
  308 successful requests. The 11 portable documents and three boundary
  cases were supplemented with 63 combinations of width, parameter
  count and operation count. All 231 Android, macOS and iOS objects
  matched the hosted scalar emitters byte for byte. The 77 Linux
  objects matched the independently checked ELF layout and the Android
  object for each source. All four routes had identical function text.
* The independent supplied-byte checker discharged 210 modeled obligations
  on 14 inputs for each of the three distinct object layouts. The shared
  ELF was checked once per input under the Android scalar profile. No
  Linux target was added to the checker. All 87 invalid requests returned
  their expected status with empty stdout and stderr. Ten incompatible
  object and target pairings were refused by the independent reader.
* The [ABI result](abi.json) covers 11 native command objects per target.
  Clang compiled a freestanding C caller separately for each target.
  LLD linked each set without SDKs. LIEF checked symbols, text and
  container metadata. Unicorn emulated 868 calls per target, 3,472
  total. Each call entered the expected function with an aligned stack,
  returned the expected x0 value and preserved x18 through x29 and SP.

The tests assume trusted seeds, private files and local process control.
They cover a finite workload and modeled machine state. The experiment
does not install a CLI or MCP route. General backend correctness, ABI
coverage beyond this subset, SDK linking, app signing, installation and
physical device execution require separate evidence.
