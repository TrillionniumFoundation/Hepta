# HIA AArch64 scalar backend

The executable built from `native_a64.hepta` reads one binary SSA graph from
stdin. It checks the graph and writes either AArch64 text or a complete object
or archive to stdout. It accepts no external machine instructions, offsets,
register assignments, relocation records or precomputed range facts.
This is an opt-in experiment. It does not change target routing in Hepta.

## Two offline checks

Run the following commands from `experiments/hia_portable_word` in an isolated
Linux x86-64 checkout. ROOT names the reviewed Hepta checkout. X or FRAMES
names a local, executable HIA v9 compiler. The scripts check both compiler
identities against the allowlist in `native_a64.py`. Either one suffices.

```sh
bash native_gray8.sh "$X"
python3 -IB native_a64.py --hepta "$ROOT" --compiler "$X" --prove
```

The Bash replay serializes the nine rows of the fixed grayscale example. It
checks the graph digest and seven output digests without Python. It deliberately
starts with the IR fixture and does not parse source. The Python replay reads
42 v2 sources using the existing verified Core frontend, serializes their dense
SSA records and runs the freestanding HIA emitter twice for each raw text.
It also runs all six packaging modes. Only then does it ask the hosted writers
for differential results. The independent object readers extract the actual
native sections. The solver option requires the project's Z3 4.15.4 and checks
one extracted copy per distinct program after all five sections match. Without
the option the report records zero proofs. No target binary runs in this test.

The 52,289-byte x86-64 emitter has SHA-256
`1e61adbbec98de9e919d3c3665ff2089ac19709047e5d0be7b27f72001bbff35`.
The locked replay covers 210 objects, 42 Windows archives and 265 rejected
inputs. It checks a digest over the concatenation of the lowercase request
and response SHA-256 strings followed by LF, separately for raw mode and the
six packaging modes. It requires zero output on refusal and rejects signals.

## HIAWRD01 binary profile

All integers are unsigned little-endian 64-bit words. Eight literal ASCII
bytes `HIAWRD01` precede three words giving the number of parameters, number
of operations and returned row index. Zero to six parameters come first,
followed by zero to 64 instructions. At least one row must exist. Each row
contains six words in order, the opcode number, width in bits, three argument
indices and an immediate. Row indices start at zero. Operand indices must
refer to earlier rows. All unused slots must be zero.

| Tags | Meaning, in order | Arguments |
| --- | --- | --- |
| 0 | Parameter | None |
| 1 | Constant, immediate must fit | None |
| 2 through 4 | Wrapping add, subtract, multiply | Two |
| 5 through 7 | AND, OR, XOR | Two |
| 8 | Bitwise NOT | One |
| 9 through 11 | Checked left shift, logical right shift, unsigned divide | Two |
| 12 through 17 | Unsigned EQ, NE, LT, LE, GT, GE | Two |
| 18 | Select | Predicate, yes, no |
| 19 and 20 | Wrapping cast, checked cast | One |

Width 1 is reserved for comparison results. The scalar widths are 8, 32 and
64. Binary operands must match in width. The shift count and divisor must be
direct constants, respectively below the word width and above zero. The checked
cast must fit a conservative unsigned upper bound. The analysis saturates
possible arithmetic overflow and recognizes a comparison/select minimum only
when the exact SSA operands agree. Parameter widths are normalized on input.
The allocator tracks last uses in a nine-register pool. Exhaustion is a
refusal. The emitter has no stack spills, calls or indirect data references
in the generated leaf.

Raw mode ends immediately after the rows. An object request appends a mode
word, a length word and exactly that many ASCII bytes of a single exported
symbol. The first character must be a letter. The rest may be letters, digits
or underscores. Names are 1 to 96 bytes long. The reserved names `main` and
`start` are rejected.

| Mode | Target | Output |
| --- | --- | --- |
| No trailer | AArch64 shared scalar text | Little-endian instruction words |
| 1 | aarch64-linux-android | ELF64 ET_REL |
| 2 | arm64-apple-macos13 | Mach-O MH_OBJECT |
| 3 | arm64-apple-ios16.0 | Mach-O MH_OBJECT |
| 4 | arm64-apple-ios16.0-simulator | Mach-O MH_OBJECT |
| 5 | aarch64-pc-windows-msvc | COFF |
| 6 | aarch64-pc-windows-msvc | Two-index library with one COFF member |

Functions f0 through f8 validate the request and compute bounds. Functions f9
through f16 allocate registers and encode A64. Functions f17 through f24
validate the optional trailer and write ELF, Mach-O, COFF or the archive.
The format models are the in-repository AArch64 ELF and Mach-O writers and
the Windows word experiment. Every container uses an empty relocation set.

The PE comparison in `link_windows.py` is separate. It uses the existing LLD
COFF driver to verify the hosted archives and compare DLLs linked from objects
and libraries. Byte equality with those inputs is useful evidence for this
native ARM64 writer. This test does not exercise a Windows loader. The proofs
concern the modeled scalar functions and trap obligations, and do not cover
the compiler, the complete object loader, target OS behavior or device access.

## Results

The [X](native-X.json) and [FRAMES](native-FRAMES.json) runs built the
same 52,289-byte emitter. Excluding the two fields identifying the
input compiler, the reports are identical. Each includes 42 supplied
programs, 84 repeated text generations, 210 HIA-written objects and
42 HIA-written Windows ARM64 archives. The 42 instruction checks
and 265 rejection controls passed. The packaged products total 110,314 bytes.
The [fixed gray8 output](native-gray8.log) matched for the two Bash runs.
These trials used the source tree of `06c6ec7` and the added local scripts
and sources here. No business image was executed in this comparison.
