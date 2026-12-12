# Four-source publication-root physical replay

The `177477c5` root metadata successor changed the last two metadata identity
literals in the root graph. The retained three-source physical observer still
requires its original graph and therefore correctly refuses that later source.
Its source and evidence remain unchanged.

`tools/verify_hia_current_publication_root_release.py` is a separate entry for
the four-source successor. Its input reader verifies the complete current
catalog, HIA catalog source, graph and metadata, together with all four original
source inverses. The expected root observation retains all 578 ordered original
comparisons. Only the graph identity and the two metadata comparisons change;
the complete inverse reproduces the recorded earlier observation.

## Current-source construction

The entry executes the complete current prepare graph twice (768 nodes and
246 comparisons), the complete current sidecar graph twice (1,250 nodes and
392 comparisons), and the current root graph twice (1,867 nodes and
578 comparisons). Each execution uses actual current source files, no source
overrides, and every original comparison and publication assertion. Complete
product buffers must match within each pair and match the original admitted
product identities.

Prepare and sidecar products are rebuilt during this invocation. Historical
external product files are not accepted as substitutes. The component runs use
the original checked constructor projection, including its precise repeated
ELF-extent guard. The root uses the unchanged original interpreter with its
existing nineteen subjects and seven additional publication subjects.

The original 1,830-second construction budget and 120-second native-call cap
remain. Current source capture, native process calls, final readback and
evidence consumption belong to that one budget. The compiler, source builder
and seed report retain their exact existing identities and provenance checks.

Run from a clean committed source checkout using the actual admitted inputs:

```sh
python -B tools/verify_hia_current_publication_root_release.py \
  --base ACTUAL_CURRENT_COMMIT \
  --compiler /absolute/admitted/selfhost.image.bin \
  --source-builder /absolute/admitted/hia-source-build \
  --seed-report /absolute/admitted/seed-report.json \
  --output /absolute/new-evidence-directory
```

All input paths are explicit. The output directory must be new and outside the
source checkout. A source pin or a previous result does not create the required
native inputs or qualify a later source.

## Evidence consumption and remaining scope

`hia_current_publication_root_replay_binding.consume_replay` checks the actual current
clean Git source, complete captured input identities, all six full graph
observations, original budgets, native-call records and supplied complete product
bytes. It accepts only the new schema. Source relation records, metadata and the
older three-source report cannot be consumed as a current physical replay.
The successful result is persisted only after that consumption and terminal
source readback complete.

All 368 ordered native calls must match the complete retained image, argument,
input and output controls. Only the explicit replay labels and ordinal positions
are composed across the two retained records; elapsed time is observed anew.
Missing, reordered, additional or substituted calls are rejected.

This entry provides component construction evidence. Dependency products loaded
by the original registry retain its documented lazy graph scope. It does not
claim complete cold qualification, complete dependency-recipe execution,
installation, Worker/MCP acceptance, source rebuild, production activation or
whole HIA self-hosting. A serialized report grants no permission to execute.

The original 33-path component consumer retains its historical source checks;
its construction snapshot predates the current `hepta/hia_program.py` change.
The separate ordinary composition in `HIA_CURRENT_PUBLICATION_ROOT_ORDINARY.md`
selects a new physical source generation, all four root inverses and the three
complete publication policy generations. This replay does not alter any old
snapshot or silently normalize changed Python source. Full ordinary preparation
and release acceptance still need their own current-source executions.

The unit controls in `tests/test_hia_current_publication_root_replay_binding.py` cover
four-source inverses, exact metadata observation changes, complete comparison
order, dependency graph controls, stale-source refusal and the separation
between source records and physical execution. Those tests are source/control
checks and do not themselves execute or qualify the complete native replay.
