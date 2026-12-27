# Author a general v5 plan for HIA

Use `hia-asm.v2` to write a program and canonical `hia-asm.v1` for replay. A separate `hia-machine.v1` file records choices for the existing Linux x86-64 direct machine-plan v5 backend. The syntax keeps the source and its types, effects, declarations, operation order and Core unchanged. No LLVM, assembler subprocess, external linker or target execution is used by this CLI. It still uses the Python host and the configured Hepta verification and emission components.

## Try a plan

From the checkout root, use a trusted Python interpreter and a fresh output directory. Choose one plan file for each source. Review the requested native ABI before using the object.

```sh
tool=tools/hia_plan_text.py
src=examples/hia_bootstrap/selfhost.hepta
python3 -I -B "$tool" profile
python3 -I -B "$tool" template "$src" --borrowed f0 1048576 > "$OUT/seed.plan"
python3 -I -B "$tool" choices "$src" "$OUT/seed.plan" f0 v3
python3 -I -B "$tool" check "$src" "$OUT/seed.plan" > "$OUT/receipt.json"
python3 -I -B "$tool" object "$src" "$OUT/seed.plan" > "$OUT/seed.o"
```

`template` chooses the original order, stack slots, identity scratch mapping, branch selects and wide immediate forms. This exposes an explicit starting point. No search, timing, automatic edits or switch to an alternative ABI takes place. Ordinary scalar programs omit `--borrowed`. A requested borrowed-byte export must pass the existing opt-in ABI check. A live allocation of the declared valid size and a conforming synchronous caller remain assumptions. Numeric guards cannot prove pointer provenance.

`choices` tries each of eight placements for just one value, leaving all other selections fixed. Each candidate is checked by the whole v5 plan validator. The result reports the text line, exact admitted placements and individual rejections. If a different conflict remains, the admitted set may be empty. This query does not check machine sizes or grant emission. Edit the text explicitly, then run `check`. An invalid HIA source, plan or budget causes a nonzero exit. The CLI reports errors on stderr. `object` emits no object bytes unless all checks pass. Keep build inputs unchanged and compare the emitted file with the receipt's object digest.

## Text format

One printable ASCII row per declaration. Use single spaces, LF including the final line, no comments or blank lines. The ordered header consists of the following rows.

1. `hia-machine.v1`
2. `target x86_64-unknown-linux-gnu sysv-amd64 elf64-et-rel`
3. `source`, `canonical`, `core` on separate lines with the exact original, canonical v1 and canonical Core SHA-256 digests.
4. `entry scalar` or `entry borrowed FUNCTION EXTENT`, with one positive decimal byte extent up to 1,048,576. This manifest feeds the direct emitter separately from the v5 JSON plan.
5. `limit text N` and `limit frame N`, positive decimal byte limits without leading zeros. Text covers the entire section. Frame bounds the verified local frame of each Core function, excluding wrapper stack use, call depth, recursion and external storage.
6. `scratch r10 r11` or the opposite permutation. Then `align N` with 1, 16, 32 or 64.
7. `move_immediate`, `alu_immediate`, `scalar_select` each followed by a value listed in `profile`. Short forms remain conditional on exact representability in the original encoder.

For each function, write `function NAME`, then `effects LIST` with the Core effect sequence joined by commas or a single hyphen for no effects. Include all its blocks, each starting with `block ID`. For each block parameter followed by each operation result in declaration order, give exactly one `place VALUE LOCATION` row. Use `stack`, a callee-saved register, or an admitted leaf-only register. End each function with `end`. Rearranging whole functions or whole blocks changes physical order only. Every member must appear exactly once. Blocks remain closed over their parameters. Inclusive liveness prevents assigning overlapping values to the same register.

The receipt includes the frozen JSON plan, frame witness, exact borrowed exports and Core operation spans in the final relocatable object. Machine bytes are emitted twice and compared, with and without the source capture. Both paths share the backend. This detects differences in replay, without proving the correctness of shared lowering or providing complete attribution for wrappers, prologues, terminators, padding or linked addresses. The CLI has no deployment, scheduling or live Runtime authority.

## Regression

```sh
python3 -B -m unittest -v tests.test_hia_plan_text
```

The two-function test changes the call graph's layout, block order, instruction forms and placements in one plan. Separate tests cover UTF-8 with CRLF, v1 replay, effects, loans, single-edit repair choices, borrowed boundaries, resource limits, object mismatch and the CLI.
