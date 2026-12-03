# Endian seed composition

The common candidate contains two independently authored transformations of
the same complete word-read parent
`e864e868564e137a730290563c8d1ba090f426ada721602390a7a97962e933e1`.
The direct-edge author changes only `edge` and adds one helper.
The private-literal author changes only `generate` and
`instruction` and adds four helpers. Neither original author
accepts the other's output as its parent.

`tools/hia_seed_endian_composition.py` calls both original
authors from that same pinned parent, checks the complete unchanged function
inventory and every non-target body, and combines their disjoint changes.
Before any inverse restoration, it checks every combined target, helper and
retained function against the independently generated originals. The combined
source then reconstructs the complete direct-edge output, the complete
private-literal output, and the complete original parent. Both original author
files and their parent pins are unchanged.

The two historical inverse test methods require incompatible helper ordering:
each expects its own helpers at the end of its individual program. Their
complete historical test files and method source remain pinned. The only added
binding authenticates the physical combined HIA before and after invoking
each retained method with a caller-local source projection. Only the exact
endian source path is projected; the bulk profile, other methods, module
globals, production author and native qualifiers remain actual. The six new
composition tests reject changes to targets, helpers, retained functions,
inventory, ordering, canonical bytes and the physical source file.

## Actual validation

All 16 source tests passed: the original 5 direct-edge tests, the original
5 private-literal tests and 6 composition tests. No tests were skipped.

The original direct-edge native CLI ran the actual combined backend. All three
profiles passed 475 behavioral fixtures, 13 refusals and 5 trap controls each.

The complete original private-literal native qualifier ran actual direct-edge
and combined images in a caller-local context. Its 3,461 graph oracle cases,
93 native controls, 6 unsafe mutants and 14 refusals passed. Its complete
fallback machine-byte equality, full-buffer checks, canaries, trap checks and
changed-parent/reapplication controls remain in the original method body.
The direct-edge output is the correct baseline for testing the incremental
private-literal transformation in the common candidate.

Both original native qualifier files remain byte-identical. All four original
native seed roots were checked against their original full hashes. Native
seed call limits remain 30 seconds. The new combined component run completed
in 117.943929405 seconds under an explicit 240-second work limit and 3-second
cleanup allowance. That duration is an observation, not a performance
comparison or an estimate of complete cold-construction time.

The combined source is 178,161 bytes, SHA256
`3779169e35d69f5a4bb081fd95b0fa9a7b539ed4e2fd850f644940cbdd46b166`.
Its native B2 and B3 images are identical: 114,556 bytes, SHA256
`13866083d720cc5a9a128ce775ed160e393094581fc01aa7a0cfbf1e8a954edb`.

## Reproduction

Run the three source test modules and the common native caller from the
repository root. Supply the unchanged four original native seeds and a new,
nonexistent output directory:

```sh
python -m unittest tests.test_hia_seed_direct_edges \
  tests.test_hia_seed_private_literals tests.test_hia_seed_endian_composition
timeout --signal=TERM --kill-after=3s 240s \
  python -I -S -B tools/qualify_hia_seed_endian_composition.py \
  --bootstrap native/bootstrap/linux-x86_64/bin \
  --output /path/to/new-endian-composition-output
```

The native caller executes the original direct-edge CLI and retains the
original private-literal qualifier's complete body with an explicit, checked
A-to-A+B context. Calling the old private-literal CLI directly on the combined
artifact would use its historical P-to-B byte relation and is not the
composition contract. The old qualifier source must remain unchanged.

`RESULT.json` records complete source identities, native fixed
points, control inventories, original qualifier hashes and report hashes.
Raw observations and executable products remain in the original run directory.
This evidence does not qualify the complete 180+3 cold gate, a newly installed
release, final ELF loading, or MCP recovery; those remain common-release gates.
