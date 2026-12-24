# Explicit native HIA source-diagnostic row selection

The ordinary reference `hia_source_map.locate_diagnostic` remains unchanged
unless the explicit selector
`HEPTA_HIA_SOURCE_DIAGNOSTIC_SELECTION_MANIFEST` is present. Empty, invalid,
out-of-profile or refusing selections do not retry the reference. This is an
opt-in bounded package semantic owner, not a default replacement or
admission/security proof; diagnostics never admit a rejected source.

The native HIA owner selects the original first matching primary row and
ordered related rows for structural path and relative-path contexts, indexed
or repeated duplicate definitions, instructions, duplicate functions and
blocks, and generic kinds. It constructs structural paths, compares
function/block/value/kind, checks exact prefix/suffix and first repeated
function path, applies original related-kind/name/path overrides, and
compares complete ordinary row identities for duplicate exclusion. The
Python bridge only transmits raw bounded UTF-8 fields and mechanical
canonical flat-row bytes, validates protocol extents, and deep-copies the
native-selected original rows. It does not precompute paths, selection,
matches, related names or candidate indices.

The explicit finite relay supports exact built-in list/tuple rows, ordinary
flat dictionaries with str/int/None values, valid UTF-8 scalar strings,
u32 context indices, up to 1,024 rows and related values, 1 MiB serialized
wire, 4,096-byte fields and 8,192-byte complete row identities. Type,
extent or protocol failures explicitly refuse. Foreign callback objects,
nested custom row/context data, surrogate strings and larger cases are out
of this selected profile; unchanged ordinary default is not restricted.
This is not a universal source location/refusal equivalence proof.

The source generator produces the bounded native HIA program. Build the
explicit local image using the original complete source-matching cold gate:

```sh
python -B -m tools.build_hia_source_diagnostic_selection --compiler <image> \
  --cold-report <exact current cold report> --output <new-directory>
```

The manifest uses the existing pinned native image/source loader. A scoped
development-only attempt with previous B3 bytes does not establish the
changed-source cold gate or authorize deployment. Retain the independent
ordinary checker/parser fixture comparison and adversarial row tests.
