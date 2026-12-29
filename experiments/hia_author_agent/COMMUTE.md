# Check exact commutative operand swaps

[commute.py](commute.py) checks a proposed edit or builds one for review.
Choose 1 to 16 named results. The candidate must exchange the two
argument tokens at **every** requested site. Every other Core field
and every other source byte must stay the same.

## Run

Use the [local editing setup](LOCAL_EDIT.md) with the frozen
[586d7e1 package](https://github.com/TrillionniumFoundation/Hepta/tree/586d7e1678220e7e73c0de4fb0be21a01cb29757).
Set `COMMUTE` to a fresh private directory. The build uses ordinary
FRAMES on Linux x86-64. It checks both input and output identities.

```bash
set -euo pipefail
bash commute.sh "$F" "$COMMUTE"
python3 -IB commute.py "$ROOT" "$COMMUTE/commute" commute-example.sites.json \
    < local-example.hia.inc | cmp - commute-example.json
```

Each [site](commute-example.sites.json) names a function, block and
output. The [result](commute-example.json) includes the proposed
assembly, original and revised operand ranges, Core identities and the
law covering each exchange. Ranges are zero-based half-open UTF-8 byte
offsets. To verify an external proposal supply `--candidate FILE`.
Use `--source-sha256 HASH` to bind the original source to a previous
inspection.

## What the check establishes

| Primitive operation | Operands |
| --- | --- |
| `int.add.wrap`, `int.mul.wrap` | Same fixed-width integer type |
| `bit.and`, `bit.or`, `bit.xor` | Same fixed-width integer type |
| `bool.and`, `bool.or` | Booleans |
| `compare.eq`, `compare.ne` | Same integer type or both Boolean |

Integers use the Core width table, including the 64-bit size types.
The checker requires distinct SSA names, a single result, no attributes,
guards, effects, traps or resource transitions, and matching Core
opcode contracts.

1. [The law driver](commute_rules.py) asks whether exchanging arguments
   can change a result. The [fixed script](commute.smt2) uses
   quantifier-free bitvectors and Booleans. Z3 reports `unsat` for all
   32 laws and `sat` for five asymmetric subtraction or implication
   controls. These are universal identities within that model.
2. The hosted checker assembles the original with its source map,
   instantiates one checked law per requested site, and sends offsets
   to [a native HIA operator](commute.hepta). The input is a
   little-endian u64 site count, five u64 offsets per site, and the
   original text. Each row carries the opcode start and both argument
   ranges. The entire packet must fit in 1 MiB. The operator checks
   the spelling and transposes the identifier bytes in source order.
3. A separate byte projection must match the result exactly. The host
   assembles the candidate independently. For each direction, changing
   only the selected argument lists in a fresh Core document and
   verifying it must yield the other complete canonical document.
   The inverse native operation must restore the original bytes.

SSA operands have already been evaluated. Under the above contracts,
each exchanged operation gives the same typed scalar for identical
inputs. Thus a step reaching the same state preserves it across an
exchange, including on repeated visits in a loop. Other instructions,
terminators and module fields stay identical. This argument relies on
the primitive semantics, the correspondence of the table to those
semantics, the solver and the host checks. It proves no property of
backend lowering, runtime behavior outside Core, machine timing or
absolute safety.

Normal use checks the identity and contents of the [saved solver
receipt](commute-laws.json). For an independent solver run, inspect the
script and replay it. The exact JSON reproduction below requires Z3
4.13.3.0 with the shared-library digest in the driver. The driver takes
no user formulas.

```bash
python3 -IB commute_rules.py --smt2 | cmp - commute.smt2
python3 -IB commute_rules.py | cmp - commute-laws.json
```

## Reproduce qualification and corpus checks

```bash
python3 -IB qualify_commute.py "$ROOT" "$F" "$COMMUTE/commute" "$LOCAL/local_edit" \
    | cmp - commute-controls.json
python3 -IB commute_corpus.py "$ROOT" "$COMMUTE/commute" --compiler "$F" --jobs 3 \
    | cmp - commute-586d7e1.json
```

The [controls](commute-controls.json) exercise 74 operation/type pairs
on Core v6 through v9 in both assembly spellings, 592 sites in 40
modules. They include 17 refusals. All 20 original and changed pairs
produce identical output across v1, v2 and canonical Core within each
order. Across the two orders, all 20 pairs differ in content while
retaining their lengths.

The [corpus driver](commute_corpus.py) scans 555 frozen assembly sources.
It first takes one distinct-operand site per supported operation present
in a source, then fills the budget in source order up to 16 sites.
A separate input tree can be supplied with `--inputs DIR`. The default
reference matrix lives in the sibling `hia_agent_audit` directory.

The [receipt](commute-586d7e1.json) counts 229,549 eligible occurrences.
It checks 8,067 exchanges in 543 modules, comprising 476 v1 and 67 v2
sources. Twelve files lack a distinct-operand candidate. All 552
compared whole products change in content. Their lengths fall in 132
cases, rise in 380 and tie in 40. Applying every proposal adds a net
9,676 bytes. The original unwrapped refusals for 18 changed sources
with special routes remain intact. Neither the controls nor the
corpus driver load or execute the generated products.
