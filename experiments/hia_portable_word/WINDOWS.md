# Windows objects for the same unsigned HIA word sources

This separate experiment adds two opt-in Windows targets to the six
choices in `word.py`. It leaves the existing public profiles, scalar
COFF writer and fixed u8 kit unchanged. One call to `windows.emit`
takes a verified program and a required target label. For Windows the
returned product contains a COFF object, its text and a two-index
static archive. The other six cases delegate to the earlier experiment.

| Target | Object construction | Independent supplied-text check |
| --- | --- | --- |
| x86_64-pc-windows-msvc | Hepta's x64 Code encoder, existing scalar COFF writer | Restricted register and stack decoder |
| aarch64-pc-windows-msvc | Same experimental A64 lowering, Windows kit's one-section COFF layout | The A64 word decoder and comparison to four other targets |

The Windows kit supplies the machine numbers and target labels. Its
original reader recognizes the fixed `combine` workload. The separate
reader here handles ordinary external names, including long names,
and validates the single section, external function offset, string
table, both archive indexes, member offsets and archive extent. No
external linker runs in this trial.

## x64 assumptions

The Microsoft x64 integer caller supplies four register arguments and,
when required, fifth and sixth stack arguments. The caller provides the
usual writable 32-byte home area starting at entry RSP+8, and readable
argument slots at RSP+40 and RSP+48. The entry stack and return address
are assumed valid. The implementation leaves RSP fixed. It saves used
register inputs before reusing caller-saved registers, normalizes the
declared widths and reuses only dead home slots. It reads each stack
argument at the declared width. Up to seven mutable locations are
available, plus the two read-only argument locations. Excess pressure
is refused.

The independent decoder follows each emitted instruction, permits
only the modeled volatile registers, tracks initialization of the home
slots and rejects unmodeled addressing. A divide requires a zero high
dividend and a nonzero divisor. The checker compares full RAX to the
zero-extended Core result and includes modeled traps in its query.
The two extra six-argument fixtures use the original second argument
after a division that overwrites RDX. They also exercise the 32- and
64-bit stack paths. The fixed weighted fixture covers byte arguments.

## Replay

Use the existing development checkout and environment from README.md.
Keep `trial.py`, `matrix.py`, `word.py`, `check.py` and their four named
sources beside these files.

```sh
python3 -IB trial_windows.py --hepta "$ROOT"
python3 -IB trial_windows.py --hepta "$ROOT" --prove
```

The matrix has four fixed sources, 36 generated cases and two additional
stack and division cases. Each must emit eight objects from a single
Core. The ARM64 Windows text must match the Android and three Apple
text sections. Both Windows variants must reproduce their bytes and
their archive indexes must resolve to the same object. There are 336
objects, 84 archives and 1,931 interpreter inputs in total.

The optional proof run needs the existing Z3 4.15.4 environment. It
requires 84 unsatisfiable mismatch queries for the supplied Windows
objects. Both targets must distinguish an alternate grayscale rounding
bias when asked to match the original Core. The checker relies on
the Core verifier, the restricted integer and instruction models and
Z3. It does not prove every possible program emitted by the producer.
No PE image, Windows loader, real Windows device, native throughput or
complete ABI behavior is qualified by this object trial.

## Recorded object and link trials

[Object evidence](windows.json) contains the 42 sources, eight targets
and 84 Windows object checks. The two changed bias cases distinguished
the original specification on both Windows architectures.

An initial archive comparison found a difference for the six-letter
symbol `invert`. The first draft encoded 15- and 21-byte linker members,
followed by a newline each. LLD 21 uses 16 and 22 bytes, counting an
extra NUL inside the member. The writer and independent reader now
agree on the latter convention. The offsets and object bytes are
unchanged. A fresh staging directory initially missed the four source
examples. Restoring those exact inputs allowed both trials to run.

Run the separate link trial on a Linux development host with
`lld-link-21` available. No Windows SDK or target access is required.

```sh
python3 -IB link_windows.py --hepta "$ROOT"
```

[Cross-link evidence](linked.json) used Ubuntu LLD 21.1.8. Every one
of 84 generated libraries matched LLD's independently constructed
archive byte for byte. Linking the object and the matching archive
separately gave 84 identical PE pairs, with 168 links in total.
The trial checked the export, text and expected image layout. It did
not load a PE, call a Windows API or exercise the system loader.
