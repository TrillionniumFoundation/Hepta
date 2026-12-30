# Assemble HIA text for four ARM64 targets

Use the same [v1 program](portable-v1.hepta) or [v2 program](portable-v2.hepta)
to produce a Linux, Android, macOS 13 or iOS 16 relocatable object. The
input is HIA assembly text. Two native HIA executables perform the work
on Linux x86-64. Bash selects a target, connects the processes and
releases stdout only when both succeed. No Python, LLVM, external
assembler or linker translates the input or the intermediate bytes.

## Build and use

Use Bash, awk, GNU patch and file utilities. Set `SEED` to the absolute
path of the trusted Linux x86-64 G3 compiler from the
[private seed build](../hia_seed_release/README.md). Start at the
repository root. Use a new working directory outside the checkout.

~~~sh
set -euo pipefail
D=experiments/hia_arm64_scalar_assembly
base=$(mktemp -d)
bash "$D/build.sh" "$SEED" "$base/native"
for target in linux64 android macos13 ios16.0
do
    bash "$D/assemble.sh" "$base/native" "$target" < "$D/portable-v2.hepta" > "$base/$target.o"
    cmp "$base/$target.o" "$base/native/$target.o"
done
~~~

A smaller input for a wrapping 32-bit addition also works.

~~~text
hia-asm.v2 hepta.hia.program.v8 sample
fn add7(x:u32) -> (u32) effects() entry(start)
block start(*)
  seven:u32 = const 7
  y:u32 = int.add.wrap(x,seven)
  ret(y)
end
~~~

[build.sh](build.sh) first reproduces the original
[four-target command](../hia_arm64_scalar_command/README.md).
A [small HIA patch](frontend.patch) adapts the existing
[assembly reader](../../examples/hia_bootstrap/assembly_core_frontend.hepta)
to the private standard I/O entry. It checks the fixed eight-byte
target prefix and starts both the text cursor and the output cursor
after that prefix. The parser writes the selected tag and primitive
Core JSON. Its native output flows directly into the unchanged
backend's stdin. Syntax alone never authorizes a machine object.
The second executable checks the Core and finite scalar profile,
selects instructions and writes the target container.

[The G3 seed and both wide compilers](frontend.sha256) build the frontend.
The two wide compiler results must agree byte for byte. The G3 build
uses a smaller scratch mapping and has its own pinned digest. G3 and
wide fronts must return [identical frames](frames.sha256) for both
sample spellings on all four targets. The [shell entry](assemble.sh)
checks both [executable hashes](commands.sha256) before each use.
The seed, host and private files remain trusted.

## Independent replay

The optional Python [audit](audit.py) supplies additional textual test
cases, reads the intermediate native frames, parses the given text
independently and compares the received objects with the previous Core
command and its retained object records. The shell entry used for every
object takes the HIA text itself. Two clean builds on one Linux host
reproduced [the report](result.json).

~~~sh
python -B "$D/audit.py" "$base/native" > "$base/result.json"
cmp "$base/result.json" "$D/result.json"
~~~

The 11 portable programs, three boundary cases and 63 width, parameter
and operation combinations give 77 Core documents. The two spellings
per document and four targets yield 616 object comparisons. Negative
controls include malformed syntax, invalid UTF-8, a missing SSA name,
a wrong type, an overflowing constant, an unsupported Core version,
reserved names, excess operations and unknown targets. They distinguish
frontend refusal from backend refusal and require empty object output.

The command retains the one-function, one-block unsigned scalar subset
of primitive Core v8. The 1 MiB standard I/O limit includes the target
prefix on input and the emitted frame. Syntax support does not extend
the accepted backend profile. Linux and Android use the same generic
AAPCS64 leaf ELF bytes. The other two targets use distinct Mach-O
platform and minimum-version fields. This is an experimental Linux
host route with no CLI or MCP installation, general backend proof,
app packaging, signing or device execution.
