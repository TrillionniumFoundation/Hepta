# Read-only real compiler helper eligibility boundary

This compact negative source inventory follows the exact synthetic
pure functional graph count qualification #1923. It does not invoke
a graph, change a signature/effect declaration, extract a function
into a new source document, or select a different compiler profile.
There is no newly observed original-stock refusal here: this is a
read-only **scope eligibility blocker**, not a failed native execution.

Pinned original #1549
`50fa70272c8f5528172b644b21d3d5630890e451`,
tree `7525e5bbc2edd81efe5c127950244954aa06df04`, and pinned
later #1911 `f8684599835bba0fbd4840ca707dbea90cfc4e6c`,
tree `4ef2054d168f946ff775bd3121bd67805a097246`.
The inventory reads exact Git objects, not a mutable worktree.

## Concrete result

The explicit allowlist covers actual compiler code-generation
source families: Core lowering/emitter pools and numbered modules,
byte-wrapper modules, machine-object modules, machine/ARM64
encoding, ARM64 scalar lowering/packet/container, and scalar leaf,
helper frontend/object and scalar module object sources.
All 74 complete tracked source objects and their 1255 function
declarations are byte-identical across the two refs. Every one of
these function declarations has original
`effects(read,write,trap)`. Zero functions have declared empty
effects, zero complete source documents qualify for the prior
effect-zero pure synthetic graph experiment. This is a scoped
source-header audit, not a whole-language or arbitrary codegen
admission test.

The existing `components.hepta` source has seven declared
empty-effect ASCII predicates (space, name first/continue, identifier
continue, digit, punctuation, escape) embedded in a 30-function
mixed-effect bootstrap module. The complete document is not an
effect-zero pure module. No predicate was extracted or repackaged.

The existing documented real compiler helper fixture
`tools/hia_compiler_scalar_helper_workspace.py` is a different
effect-declared scalar-helper profile. Its original historical
corpus SHA256
`afe63724c1df9cd8aeccdac8909c345ce2fd589815a8aea563cec45e96773b76`
and current complete selfhost source SHA256
`30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35`
differ, but the two documented exact source spans correspond
byte-for-byte at both refs and in the historical corpus:
`f96` (integer type), span SHA
`9b77a9bd0e30e0943b53a500420d474dbb05d8dec4d60594a1c68fbca5030953`,
and `f98` (scalar type), span SHA
`5e2ebb36d0c333fed8c9bb89b68c642b55dd1dd74dcedf9dbba0c119588d10c0`.
Both are declared u64→u64, `effects(read,write,trap)`.
The original documentation explicitly says their bodies use scalar
predicates but conservative declarations are preserved, and
the effect-declared helper-slots v2 profile is separate from
the effect-zero typed profile. The existing #1549/#1911
declaration inventory agrees. No classification/admission
helper was executed or moved to a different graph/profile.

Thus no unchanged complete effect-zero real compiler-helper
graph in this scoped inventory can be substituted into the
prior pure experiment. Retain the original distinct profile
and source identities; do not erase effects to make an
apparently passing pure graph, and do not describe the synthetic
1024-count evidence as full real compiler selfhost closure.
No security, owner, admission, loan or install path was
executed, altered or selected.

## Reproduce read-only inventory

```sh
PYTHONDONTWRITEBYTECODE=1 python -B audit.py --repo /path/to/repo-with-both-exact-commits
```

Uncompressed deterministic inventory SHA256
`16bd737ad33f98a8fd102f64fb530f220262209a14d3903ef11ea8596aae968a`.
The exact digest includes tracked repo-relative names, source
sizes/hashes, effect declaration counts and representative
declarations, but never source bodies, private paths or account
data. No graph or compiler execution was performed.
