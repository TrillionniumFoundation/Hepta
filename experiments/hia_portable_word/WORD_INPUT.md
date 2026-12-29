# Canonical v2 source to ARM64 objects

This experiment connects two HIA programs through the HIAWRD01 format
documented in [NATIVE_A64.md](NATIVE_A64.md). The portable source contains
no platform-specific opcodes. The caller chooses a container independently.
Both programs are compiled for a Linux x86-64 host from HIA v9
`selfhost_exec` sources using the same pinned compiler. Their target is
AArch64. Neither HIA program invokes a host parser, assembler or object writer.

## Offline replay

Use an isolated Linux x86-64 test checkout, with the environment and
compiler paths from [NATIVE_A64.md](NATIVE_A64.md). From this directory run

```sh
bash word_input.sh "$X"
python3 -IB word_input.py --hepta "$ROOT" --compiler "$X"
```

The Bash test compiles both HIA programs, reads `gray8.hepta` and checks
seven packet identities and seven output identities without Python.
The Python differential test runs the same native path on 42 fixed v2
programs and all seven modes. It passes the HIA parser output unchanged to
the native emitter. It then compares each packet against the equivalent
verified Core serialization. Both final output traces must equal the
independent reference traces from `native_a64.py`. The differential suite
also requires 67 frontend refusals and six backend refusals. A refusal has a
positive exit status with no output. Signals and partial output fail the test.
No target code runs.

## Input and responsibilities

A bare ASCII v2 source on stdin selects raw instructions. An optional
single ASCII digit from 0 through 6 followed by LF selects the mode before
the source. Zero also selects raw output. The mode line belongs to the
request envelope, outside HIA syntax. Modes 1 through 6 select Android ELF,
macOS Mach-O, iOS Mach-O, iOS Simulator Mach-O, Windows ARM64 COFF and
the corresponding Windows library.

`word_input.hepta` accepts the exact source layout exemplified by
`gray8.hepta`, including its line endings. The input limit is 32,768 bytes.
It requires a v2 header with a v8 program name, optional printable ASCII
comment lines beginning with a hash, one named export, a matching function,
one `block start(*)`, two-space statement indentation and one final LF.
Identifiers start with a letter and contain at most 96 ASCII letters,
digits or underscores. Integer literals use canonical unsigned decimal.
The parser checks names, duplicate definitions, use before definition,
argument counts, cast spelling, required trap effects and the declared
return width. It serializes the operators listed in NATIVE_A64.md.

A packet alone is intermediate data. The backend independently checks its
shape, operand types, supported unsigned widths, constant constraints,
possible traps and available registers before returning a product. For
example, a syntactically valid division by zero reaches the backend and
is refused. Only success of both programs permits use of the resulting
bytes. A source accepted by the wider public grammar can fall outside this
narrow profile. This experiment does not replace the public frontend or
assert universal source equivalence, runtime safety or native OS execution.

## Observations

Both [X](input-X.json) and [FRAMES](input-FRAMES.json) produced the same
front end, back end and results for 294 packets each, with 73 expected
refusals each. The reports differ only in the input compiler identity.
The shell path produced [these seven digests](native-gray8.log) from
the actual gray8 v2 file on each bootstrap. The same digests had been
checked via the fixed binary intermediate form. Both emitter reports
were also regenerated against the verified `06c6ec7` source tree.
