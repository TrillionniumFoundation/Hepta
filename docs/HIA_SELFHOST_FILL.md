# Compiler progress with the B3 workspace fill

The [first seed invocation](HIA_SELFHOST_SEED_ENTRY.md) uses zero
bytes. The B3 request fills the workspace with 0x5a. This check covers
two distinct questions.

* The original compiler Core has loop progress with a 1 MiB workspace
  filled with 0x5a under the existing loan, stack and model assumptions.
* In the retained bootstrap, the flat B2 image ran on that fill and
  returned normally. The B1, B2 and B3 images were byte-identical.

The second result is an observation of the retained files. A proof of
machine equivalence for the flat successor remains open. The checker
reads the original observations without loading or executing a compiler
entry. It cannot grant release authority.

## Nonzero table induction

Each protected word starts at 0x5a5a5a5a5a5a5a5a. The current function
byte starts below 128. The original [table checks](HIA_SELFHOST_TABLES.md)
allow writes that miss a word or overwrite it completely with a bounded
value. Consequently each protected word is either still at the initial
value or bounded. Once bounded it remains bounded. Two cases need
additional checks before reusing the earlier ranks.

### Parameter identifier

At f59.b23 a still-initial identifier forces a bounds failure before
the dependent byte store. The proof checks both continuation branches,
the store guard and the later calls. The preceding calls are reads.
The normal paths that perform the write therefore use the bounded case.
A terminal abort here supplies no normal return.

### Result count

In f93, normal first-pass completion either establishes a bounded
arity in the active row or sets the error word. Other passes can reuse
an existing row. The proof checks mode preservation and persistence
of a nonzero error through the 35 supporting functions.

In f103, consider a still-initial count. The existing loop index bound
is much smaller than that count. There is no successful count-based
exit. A first-pass call with this count already carries an error. On
later passes the mode check excludes the signature write in b21. Any
normal return with this count carries an error. A checked read can also
terminate the invocation earlier.

The f1 proof checks both entrances to nested block processing. It
requires the active count to be bounded before calling f3 or f11.
These calls leave byte 72 unchanged and preserve an established table
bound. This includes re-entry into f3 from f11. The f94 induction checks
that the row reaching the lookup in b4 is the same active row. This
recovers the remaining condition of the three parser ranks and the
two caller progress facts on every continuing path.

## Original evidence

The private qualification directory must contain B0.so and, for each
of B1, B2 and B3, the request, input, child stdout and stderr, full output,
produced image and receipt. The verifier reads only fixed file names.
It checks all 22 files, including the captured paths as metadata, the
three fill requests, the source and runner identities, the child result
against its receipt, the final workspace headers and the entire output
including unused capacity. The report records digests and numeric
observations without publishing the raw private files.

## Reproduction

Use a clean checkout and private output directories. Set BOOTSTRAP to the
retained `qualification.evidence` directory and prepare the two supplied
original pairs as in the seed entry checks.

```sh
tool=tools/qualify_hia_selfhost_fill.py
head=$(git rev-parse HEAD)
python -B "$tool" --expected-head "$head" --output "$OUT/first" \
    --bootstrap-directory "$BOOTSTRAP" \
    --encoding-manifest "$MANIFEST" --encoding-manifest-sha256 "$PIN"
for k in first cross local
do
    python -B "$tool" --expected-head "$head" \
        --output "$OUT/checked-$k" --bootstrap-directory "$BOOTSTRAP" \
        --supplied-directory "$OUT/$k"
done
python -B tools/run_hia_unittest_gate.py tests.test_hia_selfhost_fill \
    tests.test_hia_selfhost_seed_entry tests.test_hia_selfhost_tables \
    tests.test_hia_selfhost_progress tests.test_hia_selfhost_parser \
    tests.test_hia_selfhost_passes tests.test_hia_selfhost_scanner \
    tests.test_hia_selfhost_f0_calls tests.test_hia_safe_core_compiler
```

Each trial adds 231 solver replays to the 6,295 prerequisite replays.
The `fill.json` report binds `seed-entry.json`, the proof profile,
the original digests and all new queries.
