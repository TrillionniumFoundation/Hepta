# One HIA source, five target selections

This private Linux x86-64 build produces a four-file tool directory. Use
[the same example](example.hepta) for every target. Its exported function
adds 51 to a byte with wraparound. One HIA command handles the x86-64
target. Two HIA commands handle each ARM64 target. The Bash entry routes
the bytes, checks pinned executables, enforces time limits and releases
the object only after successful assembly. It does no HIA parsing or
machine encoding.

## Build and use

Start at the Hepta root with Bash, GNU file utilities, awk, patch and a
reviewed G3 executable compiler. See the [cold rebuild](../hia_release_replay/README.md#reproduction)
for the compiler seed. Use a new directory outside the checkout on an
executable filesystem. Leave the resulting bin directory private.
The installer rebuilds the [native stdio Agent](../hia_m3_agent/standalone.sh)
and [ARM64 text commands](../hia_arm64_scalar_assembly/README.md).
It compares five smoke-test objects before publishing the bin directory.

~~~sh
set -eu
umask 077
D=experiments/hia_portable_assembly
out=$(mktemp -d)
bash "$D/install.sh" "$(realpath "${SEED:?}")" "$out/build"
asm="$out/build/bin/hia-assemble"
"$asm" --describe
for t in x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu \
         aarch64-linux-android arm64-apple-macos13 arm64-apple-ios16.0
do
    "$asm" "$t" < "$D/example.hepta" > "$out/$t.o"
done
(cd "$out" && sha256sum *.o)
~~~

Compare the digests to [smoke.sha256](smoke.sha256). Keep all four files
together when relocating bin. Use the exit status before consuming stdout.
Shell redirection can truncate an existing destination even on a failed
request. Pick a fresh file, then rename only on success.

A client can discover target names with `--describe`. No target is
selected implicitly. The verified examples use primitive Core v8,
one explicitly exported function, one block, zero to six scalar arguments,
one scalar result, no effects, constants and wrapping addition, subtraction
and multiplication. The widths exercised are u8, u32 and u64. Include the
exports declaration for x86-64. The two underlying assemblers have
different acceptance sets. Success on one target does not imply success on
another. Linux ARM64 and Android share a generic leaf ELF here. OS selection
still matters for downstream linking and deployment. The iOS route emits
a device object, with no simulator or signing support.

## Independent checks

[The report](result.json) contains the input and object hashes for 11
programs, two spellings and five targets. The 110 assembly requests produced
pairwise identical v1/v2 objects within each target. The native x86-64
Core JSON route independently matched the text route. All four ARM64
targets had identical function bodies for each example.

| Observation | Result |
| --- | --- |
| Linux x86-64, real C caller linked by GCC | 868 checks |
| Four ARM64 targets, freestanding C callers linked by LLD and emulated with Unicorn | 868 per target |
| [Experimental x86-64 decoder](../hia_portable_x64_check/README.md) on shared images linked separately by GNU ld | 11 return-value proofs under the recorded assumptions |
| Existing Safe Core checker on the same three linked byte-function images | 3 checks |
| ARM64 supplied-object checker on three distinct layouts, five obligations each | 165 checks |
| Malformed input, unknown target and changed executable | 20 + 4 + 3 refusals with empty stdout |

The x86 proof checks the separate shared images. The native caller links
the same relocatable objects into its own test executable. The ARM64 proof
uses the Android profile for the shared scalar ELF. The [SDK input comparison](sdk.json)
matches 22 Apple and 11 Android object byte strings to the original
[SDK input streams](../hia_mobile_sdk_scalar/README.md). It does not rerun
the SDK tools. No phone was signed, installed or run in these checks.

Reproduce with Python 3.12, z3-solver 4.15.4.0, LIEF 0.17.6, Unicorn 2.1.4,
GNU ld 2.44, GCC and Clang/LLD 20.1.8. Set LLVM_BIN to the directory that
contains clang, ld.lld and ld64.lld. Tool versions can affect the reports.

~~~sh
python3 -IB "$D/check.py" "$out/build/bin" "${LLVM_BIN:?}" > "$out/check.json"
python3 -IB "$D/sdk.py" "$out/build/arm" > "$out/sdk.json"
cmp "$out/check.json" "$D/result.json"
cmp "$out/sdk.json" "$D/sdk.json"
~~~

These scripts assume trusted checkouts, fixtures, tools and a private
filesystem without concurrent writers. Digest checks detect wrong or
changed build inputs. They provide no sandbox or authority to run outside
programs. The assembler offers no automatic adoption, deployment, full
verification, global optimization or hardware discovery. This experiment
leaves the default CLI and Runtime source selection unchanged.
