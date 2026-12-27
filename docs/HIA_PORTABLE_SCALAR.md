# Building a scalar HIA source for multiple targets

The standalone builder takes one `.hepta` assembly file, admits it once through
the public frontend and passes that immutable Core to four existing hosted
backends. Each backend rechecks the Core. The fifth object uses the existing
Apple arm64 writer in its iOS device mode. This experimental selection is local
to the builder. It leaves `hia build`, the language registry, native helper
selection and MCP execution permissions unchanged.

```sh
work=$(mktemp -d)
python -B tools/build_hia_portable_scalar.py \
  examples/hia_program/portable_scalar.hepta --output "$work/objects.zip"
python -m zipfile -e "$work/objects.zip" "$work/objects"
```

The command needs Python 3.11 or later on a POSIX build host and a new output
file in an existing directory. It invokes no external compiler, assembler or
linker. Every object, the original assembly, canonical Core and manifest travel
in one ZIP. A failed build publishes no partial set. The manifest binds input,
Core, package and tool source hashes, object digests, export and imports. The
printed receipt adds the ZIP digest. These are local file observations under a
trusted host. They provide neither a release signature nor a deployment grant.

## Common input and ABI

Use `hia-asm.v1` or `hia-asm.v2` with primitive Core v8. The available
intersection is one ordinary public scalar function with at most six unsigned
arguments, one result, no effects and one block ending in `ret`. Types are
`u8`, `u32` and `u64`. The block may contain up to 64 constants and wrapping
integer additions, subtractions or multiplications. Each target can still
refuse a source outside its checked export or ABI rules.

| Object | Format | Source of instructions | External imports |
| --- | --- | --- | --- |
| `x86_64-unknown-linux-gnu.o` | ELF64 | Linux x86-64 direct backend | `abort` |
| `aarch64-unknown-linux-gnu.o` | ELF64 | Linux AArch64 direct backend | `abort` |
| `aarch64-linux-android.o` | ELF64 | Android arm64 scalar backend | None |
| `arm64-apple-macos13.o` | Mach-O | macOS arm64 scalar backend | None |
| `arm64-apple-ios16.o` | Mach-O | Shared scalar text in an experimental device object | None |

The builder compares the full macOS and Android instruction streams after
independent object parsing. It writes the iOS object from that text with the
device platform identifier 2 and minimum OS 16.0. A separate check requires
the complete sibling objects to agree outside the exact `LC_BUILD_VERSION`
command. The iOS object targets physical devices. A simulator has a different
platform identifier.

The example exports `uint32_t affine(uint32_t, uint32_t, uint32_t)` and
computes `x * gain + bias - 1` modulo 2³². Supply the object for the intended
target to the platform's ordinary application linker. Never select a file
solely by CPU architecture.

## Optional iOS Simulator object

Add `--ios-simulator` for an arm64-only Simulator member. The default archive
uses schema v1 with five objects. The optional v2 archive adds
`arm64-apple-ios16-simulator.o`, a separate experimental object with
`LC_BUILD_VERSION` platform 7. Its minimum OS is 16.0. The two iOS objects
have the same text but distinct platform requirements. Neither experimental
target is a registered backend. The flag grants no device execution.

```sh
python -B tools/build_hia_portable_scalar.py \
  examples/hia_program/portable_scalar.hepta --ios-simulator --output "$work/paired.zip"
```

For the two Apple mobile members, the builder checks the entire object against
the verified macOS sibling with the independently expected 24-byte platform
command. Check the input object's own platform before linking or creating an
archive. A linker can accept a device object for a simulator output and stamp
the requested simulator platform on that output. Successful linking alone
does not establish that the correct input member was used.

## Reproducing the checks

The first gate uses the standard library. The second adds finite instruction
emulation. The third requires a Linux x86-64 host with a C compiler and a
multi-platform LLD driver, tested with LLD 20.1.8. Set `PORTABLE_SCALAR_LLD` to
the absolute path of `lld` or `rust-lld` when the default `lld` is unavailable.

```sh
python -B tools/run_hia_unittest_gate.py tests.test_hia_portable_scalar
python -m pip install unicorn==2.1.4 pyelftools==0.32
python -B tools/build_hia_portable_scalar.py \
  examples/hia_program/portable_scalar.hepta --output "$work/observed.zip" --emulate
python -B tools/run_hia_unittest_gate.py tests.hia_portable_scalar_emulation
python -B tools/run_hia_unittest_gate.py tests.hia_portable_scalar_link
```

The optional emulator compares **three distinct instruction images** against
the Core VM. It resolves the two Linux wrappers' internal calls and points
their `abort` imports at unmapped memory. The shared arm64 text runs once per
case. Every call receives fresh register and stack state and must return
within the instruction and time limits. The checks cover the declared result
width, stack restoration and selected preserved integer registers. The example
runs 41 inputs through each image. Nine additional fixtures vary argument
counts, widths and operation counts up to the admitted limits. Inputs are
finite and deterministic.

The separate link test checks all 41 example outputs through a real Linux
x86-64 C caller. It links unsigned iOS and macOS dynamic libraries, checks
the platform, minimum version and linked executable text, and requires the
linker to reject each swapped Apple platform. It also checks the Android
shared object's exported text, nonexecuting stack declaration and 16 KiB
load alignment. These libraries are disposable test outputs.

To validate the supplied ARM scalar objects with the
existing independent [bounded SMT checker](HIA_ARM64_SUPPLIED_OBJECT_VALIDATION.md),
use the optional v2 ZIP. Extract it into a new directory.

```sh
python -m pip install z3-solver==4.15.4.0
python -m zipfile -e "$work/paired.zip" "$work/paired"
for target in arm64-apple-macos13 aarch64-linux-android arm64-apple-ios16 arm64-apple-ios16-simulator
do
  python -B tools/check_hia_arm64_scalar_object.py \
    --source "$work/paired/program.core.hepta" --target "$target" \
    --object "$work/paired/$target.o" --output "$work/check-$target"
done
```

The standalone checker can verify each supplied object under its scalar
model. The Agent proof profile retains its two-target policy. Device
acceptance still requires the actual platform toolchain,
application packaging and signing, platform-specific bindings, installation,
observed calls, restart, upgrade and rollback. LAN clients also require a
transport, authenticated peer identities and explicit device permissions.
The builder opens no network listener. Neither emulation nor linking tests
those application and network behaviors.
