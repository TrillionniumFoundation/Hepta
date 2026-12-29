# Unsigned HIA word leaves on six object targets

This experiment accepts a single verified primitive Core v8 function
and emits a relocatable object for an explicitly named target. It changes
no public profile, CLI selection, MCP tool or native helper. It never
links, loads, executes or installs generated code.

## Which producer runs

| Target | Producer used here |
| --- | --- |
| x86_64-unknown-linux-gnu | Existing direct Linux x86-64 emitter |
| aarch64-unknown-linux-gnu | Existing direct Linux AArch64 emitter |
| aarch64-linux-android | Experimental A64 word lowering and repository ELF writer |
| arm64-apple-macos13 | Experimental A64 word lowering and repository Mach-O writer |
| arm64-apple-ios16.0 | Experimental A64 word lowering and repository device Mach-O writer |
| arm64-apple-ios16.0-simulator | Experimental A64 word lowering and repository simulator Mach-O writer |

The target strings come from Hepta's development `build_profiles()`.
Four rows require an explicit call to this experiment's `emit`. Their
original hosted v1 producers retain the same admission rules and the
trial checks both their refusals and a supported case. Windows is
outside this experiment.

The comparison used Hepta main `632c7a928a762b2de842fed56f4d658ad07ff675`
and development `3c94c6dcbd6eb222b92cab04542745dfb593ecac`. Both contain
the direct A64 encoder and the narrow macOS and Android scalar profiles.
The latter snapshot also has iOS device and simulator object targets.
The source files directly pinned by the trial match the corresponding
files in `a3b05d17d91020620cb13b0b07c62a414d56752e`.

## Admission and semantics

The input is a typed, reverified `VerifiedProgram` with one straight-line
block, up to six arguments, a single ordinary scalar export and one
return. Arguments and results are u8, u32 or u64. Boolean values are
internal comparison results. The maximum is 64 operations. The four
experimental producers support at most nine live register values.

The admitted instructions are constants, wrapping unsigned add/subtract/
multiply, bitwise operations, comparisons, scalar selection, casts,
constant shifts and division by a positive constant. The host checks
possible traps before emitting anything.

* The two shift instructions require a literal count below the typed
  width. Checked left shift validates the count and then wraps the result,
  as in the Hepta interpreter.
* A wrapping cast keeps the destination's low bits. A checked cast
  requires an established unsigned upper bound within the new range.
* The conservative propagation of upper bounds handles constant unsigned
  division, bit masks and recognized minimum operations. Only an exact
  comparison and corresponding SSA operands refine a select to a minimum.
  Other selections take the wider upper bound.
* A program outside the profile or register budget is refused. No
  fallback, inserted external call or spill occurs in the new lowering.

The A64 path reuses `A64Code`, keeps inputs and live results in
caller-saved registers, normalizes dirty upper argument bits, and
returns a zero-extended result in x0. It reserves x2 for arithmetic
scratch. It emits a straight-line leaf with no stack, external call,
data memory access or x18 use.

## A single-source example

`gray8.hepta` has the same bytes and Core as the earlier portable
blend's checked finishing function. Its direct signature is
`gray8(u32) -> u8`. It clamps to 16,646,400 before adding 32,640,
then divides by 65,280 and narrows the quotient to one byte.
The upper bound after division is 255 for every input, so the checked
cast is total. The new lowering does not need a packet or extra host
arithmetic for this function.

The other sources isolate a bit-window extraction, shift and inversion
with wrapping narrowing, and a six-argument arithmetic leaf that keeps
the third argument live across multiplication.

## Replay

Use a trusted local checkout at either development snapshot above, with
its Python dependencies and no `HEPTA_*` variables. In this directory run

```sh
python3 -IB trial.py --hepta "$ROOT"
python3 -IB trial.py --hepta "$ROOT" --prove
python3 -IB matrix.py --hepta "$ROOT"
```

The first invocation checks four v2 sources, v1 round trips, individual
Core identities, 1,341 interpreter cases, repeated object emission,
target metadata, existing public acceptances and refusals, plus seven
negative programs. The extra checks require the project's Z3 4.15.4
environment.

`--prove` independently extracts and decodes the submitted experimental
A64 objects and checks each against the corresponding Core. The query
asks whether any dirty-upper-bit register input causes a modeled Core
trap or a mismatch of the full x0 result. Each match must be unsatisfiable.
Reducing the rounding bias by one in the object while keeping the
original Core must yield a satisfiable query. The explicit witness input is 32,640.
Timeout or an unknown answer fails the test.

The matrix generates 36 additional programs across all three widths.
For each source it checks six object emissions, compares the four
experimental A64 text sections, and checks one Android object with Z3.
It also checks that excess register pressure is refused.

## Limits of the evidence

These are in-process checks on trusted files. They rely on the Core
checker, the experimental decoder, its unsigned bit-vector model,
Python and Z3. The decoder refuses unknown encodings, requires a single
final return and forgets the unused upper product and remainder in x2.
It gives no proof for the two existing Linux backends. Neither test
establishes full ISA or ABI correctness, linked image behavior, app
signing or execution on a real target. Object and text digests identify
the bytes under review. They confer no execution authority.

## Recorded results

The input tree for [emission](emit.json), [object checks](prove.json)
and the [generated matrix](matrix.json) was Hepta
`7f2349d5231c8ee3e1aea0dea461ccb1aba461c9`, tree
`f09d415ee69186681dc68998a26f8f9b3dc722c8`, with these new files staged
separately. The two trials both reproduced 24 objects. The proof run
checked 16 submitted A64 objects and distinguished the changed bias.
The matrix recorded another 216 objects, 576 interpreter cases and
36 Android checks. These results concern development code only.
