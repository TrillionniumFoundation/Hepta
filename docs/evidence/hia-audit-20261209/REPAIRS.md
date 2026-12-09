# HIA audit repairs — 2026-12-09

The input for this repair set is exactly
`7dffa867f8fa6cea68ecc1eafb373196850c0468`. The independently examined public
main baseline is `56a6b17d4a01da4b11ebba547575e9b7981a9600`. Results from one
source identity do not qualify another source or a deployed service.

## Reproduced defects and corrections

1. **Wheel publication could overwrite a concurrent file or follow a newly
   inserted symlink.** The old `exists/is_symlink` check was followed by a
   separate `copyfile`. Publication now stages and checks the complete bytes
   on the destination filesystem, creates the final name with a non-replacing
   hard link, and checks the final inode and bytes through a non-following,
   non-blocking descriptor. A failed copy does not expose a partial final
   wheel. This is a publication-time guarantee, not protection against later
   same-user edits or an atomic conditional-unlink guarantee.
2. **Generic word-memory authors incorrectly required discovery-specific
   helpers.** The optional transformation now selects the complete exact
   helper group or none of it. The bounded discovery route and direct helper
   checker retain strict refusal; a same-named user function keeps its own
   body. The new controls execute the resulting Core in the reference VM and
   as directly emitted x86-64 native code.
3. **Python AST printer differences changed a pinned lowering selection.** The
   fixed spelling retains the existing digest, literal `None`, and variable
   contexts across the empty-list printing difference. The published discovery
   HIA remains exactly 340,439 bytes with SHA-256
   `75a61016a151b6a80fd558c06da182e1d25652220b9d38cb6fe8fcf5c3935dcc`.
4. **Four existing reference-history relations no longer described their
   current files.** Their old targets were checked against actual Git blobs at
   `494aa02d9b12ba2a813fef9604e809a934520a4c`. Only the exact current identities
   and reversible splices were refreshed. The 16-file domain, all original
   targets and the other 12 relations remain unchanged. The nested
   native-default relation for the changed migration reader still restores
   its same original 4db6007 source; the wheel relation does likewise.

The formal README also distinguishes the HIA-native checker/solver from the
Python/Z3 reference route, and states the current bounded proof scope. It no
longer describes every route as Python/Z3. That correction is documentation,
not a new implementation soundness proof.

## Actual validation

The unmodified wheel publisher failed three of the first five new controls.
After integration, the original strict runner passed **42 tests, no skips**, in
10.647 seconds:

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_wheel_publication \
  tests.test_hia_native_default_distribution \
  tests.test_hia_reference_distribution \
  tests.test_hia_reference_profile_history \
  tests.test_hia_discovery_word_author
python -B tools/generate_hia_selfhost_contract.py --check
```

The unchanged release contract passed as the v96 native source domain with
1,910 product sources. No contract restamp or transfer of historical native
qualification was needed. New CI steps retain the original gates and add the
publication and generic-author controls.

The author correction was additionally checked against the original 65
discovery/history tests and the original 21 AArch64 direct-backend tests.
The latter used the independent emulator/decoder and observed 1,964 returning
calls plus 317 expected traps. These are real emulation controls, not a new
phone execution. The 34-scenario target preparation passed as
`prepared-only`; its native-execution and overall-pass flags remain false.

Independent review added four wheel readback mutation controls and 12
reference-history controls that mutate both supplied and physical inputs.
All were refused as required. These controls test their stated boundaries;
they do not certify a complete native wheel installation or the whole language.

The full architecture audit and remaining product-level qualification results
are separate. This repair set does **not** claim complete self-hosting, absolute
safety, universal C++/Rust performance superiority, or support for all devices.
