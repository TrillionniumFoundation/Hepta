# Native publication frame and result policy

This component moves the command predicate, bind-frame serialization, and
returned-result predicate for both complete publication frame functions into
the HIA owner. It is based on the original loader commit
`fd4dd005c153fc7d74b5b85a54e661f61429961d`; the complete three predecessor
sources are retained in a compressed immutable fixture.

## Implemented behavior

The carrier replaces the complete function intervals
`[0x1d5a, 0x1f23)` and `[0x3757, 0x395c)`, totaling 974 bytes.
Every byte outside those intervals is retained. The 14,684-byte carrier size,
public entries, existing owner call hole at `0x1134`, and existing signed
address holes at `0x38ca` and `0x38d6` are unchanged.

HIA now checks the two ordinary command forms, produces the complete local
256-byte bind/response frame, and checks the successful result record. The
carrier keeps the original ordered memory bounds and owner identity checks,
including the single real `getpid` operation. The source controls compare that
instruction sequence independently against both complete predecessor functions.

The two forms preserve their original wire formats. The first emits
`HIAGPBI2`. The second emits `HIAGPBI3`, includes the original owner token,
two addresses resolved from the existing signed relative fields, and the
original command flag. A nonzero child status is passed through. Successful
child results retain the original `HIAGPBR1`, status, and completion-word
checks. Existing input refusal and result refusal values are unchanged.

The policy uses private fixed-size metadata beginning with `HIAPFR01` to
distinguish the three predicates and two serializers. The carrier supplies this
metadata after the existing mechanical checks; it does not add another public
ABI or enlarge any public buffer.

## Native source and compiler bounds

| Endpoint | Bytes | SHA256 |
| --- | ---: | --- |
| HIA policy | 70,608 | `d1eb4de3eb34d07072f4d16f466278c1598b7ff7ec6478f8795ae790794fb2e1` |
| HIA packer | 339,321 | `31b59a0b53a3ad0b17772638f7e522205c285009bc2b3c8c22dcda6bf971da38` |
| Carrier source | 51,153 | `94400d159050d655cad2773d561044323bbec026a793c9a423eca10f1cbb5970` |

The packer emits the final constant carrier directly through its twelve private
literal serializers. Original business functions `f0` through `f4` and
`f17` through `f28` remain byte-for-byte unchanged from the pinned original
business packer. This removes accumulated patch wrappers while retaining their
complete prior sources in the predecessor chain.

The current packer has 29 functions, 139 blocks, and 7,475 operations, with a
maximum of 74 blocks per function. The policy has 32 functions, 291 blocks, and
1,162 operations, with a maximum of 56 blocks per function. The original
128-function, 1,536-block, 8,192-operation, and 256-block-per-function limits are
unchanged. No compiler limit was raised to admit this component.

## Actual native qualification

The committed native report records five actual compilations with the retained
646,696-byte native compiler
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.

Both production modules were compiled twice; each pair is byte-identical:

| Product | Bytes | SHA256 |
| --- | ---: | --- |
| Policy image | 98,546 | `c37a9886de71ec5cb1bc6920986bd44f8f6f6f040d3c7c8d793ac624d804aeaf` |
| Packer image | 310,874 | `757b3b50fe5c9ae7e5f5059e0f8c01e55db0d937bddc1a16b2481a8cb37f9a9c` |

The fifth compilation is an independent ordinary caller that retains the
complete production helper environment and directly invokes the exact twelve
production literal serializers. Both zero and nonzero output bases produced
the exact 14,748-byte header/carrier prefix, with leading bytes and non-output
views unchanged.

The 36 positive observations comprise:

- 10 direct HIA command, frame, and result observations.
- 24 before/after full-frame ABI observations across three command forms,
  two owner profiles, and child statuses 0 and 17.
- 2 exact native serialization observations.

The ABI observations execute the complete original and current frame
functions, including real process identity checks. Only the bind child is
replaced by a bounded observer that records the exact request and all six child
ABI values, then returns an ordinary controlled status and success record.
The original source and owner remain unchanged, and the complete allocated
512 MiB workspace has the same before/after digest. These controls qualify the
frame boundary; they do not execute the complete publication transaction.

The initial isolated serializer caller omitted the rest of the production
helper environment and was rejected by the native compiler. The final caller
retains that complete environment and compiled successfully. The production
sources and compiler bounds were not changed to resolve this support-control
problem.

## Current and historical source controls

The current eight source controls independently read the physical endpoints.
They verify full generation and inverses, preserved business and policy bodies,
all machine bytes outside the two full functions, original call/address holes,
the ordered mechanical identity sequence, original compiler limits, complete
file identities during generation, and the complete three-layer reader chain.

The original first-env seven tests and original loader seven tests are also
executed byte-for-byte, with their original assertions and source digests.
They run in two explicit isolated predecessor roots derived from the complete
current physical endpoints through `frame.retained_reader` and
`loader.retained_reader`. Their reports label them as retained source scopes.
No historical source pass is counted as current-product qualification.

The loader author now reconstructs its successor from immutable fixtures before
checking the caller-selected reader. This removes an unrelated physical-root
reread while preserving strict complete endpoint checks. The first-env author
is the exact reader-aware author already committed in
`7ccfeeb7ab99c5e7904c6ded0bbd9898f6640fab`.

Run all three explicitly scoped suites from the repository root:

```sh
PYTHONPATH=. python -m tools.qualify_hia_publication_source_scopes --output /absolute/fresh/source-scope-evidence
```

The recorded result is 8 current controls plus 14 retained controls, all
passing. Directly running a legacy env or loader test against later physical
frame sources is not the declared scope for those historical assertions.
The final integrated test selector should invoke the explicit source-scope
runner.

Run the native component with the pinned compiler and a fresh output directory:

```sh
PYTHONPATH=. python -m tools.qualify_hia_publication_frame_policy --compiler /absolute/current-B3.image.bin --output /absolute/fresh/native-frame-evidence
```

## Evidence and remaining integration

The committed evidence directory contains the complete native report, complete
source-scope report, and the three source-control logs. Both reports record
their actual inputs, source digests, file identities, and scope.

This component does not set complete publication, whole native release, or
installed-worker qualification to true. Final source/product binding, complete
publication behavior, whole cold-build qualification, and installed acceptance
remain separate integration gates. Existing package and global support
contracts are not changed by this component.
