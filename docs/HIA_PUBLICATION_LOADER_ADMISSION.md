# HIA publication loader admission

This component moves the complete `HIANLCF2` request admission from the
publication environment bridge into its existing HIA runtime policy owner.
It is a successor to the two publication admission regions, whose three
complete source endpoints are retained in the compressed predecessor fixture.

## Implemented behavior

The HIA policy validates the 128-byte loader request, operations 0 through 4,
operation-specific reserved fields, the initialization presence field and
the original signed-descriptor upper bounds. The bridge supplies the already
bounded read view and a private 16-byte `HIAPLA01` metadata frame. It uses the
existing typed-policy binding; no new external entry or relocation is added.

The only changed machine-code region is `[0x2026, 0x20b9)`, exactly 147 bytes.
All other bytes of the 14,684-byte carrier, including the first two publication
admission transports, pointer/overlap checks, identity checks, synchronization,
operating-system calls and continuation actions, are retained exactly.
The complete original HIA functions are retained, with only the former public
entry renamed so the new HIA entry can dispatch and delegate to it.

The fusion packer remains within its existing compiler profile: 36 functions,
150 blocks and 8,112 operations, below the unchanged 8,192-operation ceiling.
The policy has 27 functions, 246 blocks and 991 operations. No native authority
paths are added or removed.

## Evidence

The seven source controls check every complete predecessor and successor,
the retained carrier outside the admission region, unchanged original function
bodies, original compiler bounds, complete reader-domain isolation, rejection
of unrelated bytes and replay of the complete first publication author.

The native component run compiles both current HIA sources twice. Each pair
is byte-identical. It uses the original publication chain's v9-capable compiler
image, 646,696 bytes, SHA-256
`cb47c1688d72db1fa8ea6867629125a7a2332ae7af3a3135904175c891c4fc03`.

| Native component | Bytes | SHA-256 |
| --- | ---: | --- |
| Runtime policy | 85,069 | `b595f59c71523a7dd363332cd51c7930d5b2cf7e8000783cac83c6dcf3cd2d39` |
| Fusion packer | 267,790 | `133f71b4d1e6856bc3ce1f0befa8911d9a39c9dacf8584215a1a1ccf523cd1cd` |

Ten normal requests cover all five operations and admitted initialization
descriptor boundaries. Each is observed through the actual HIA policy and
through both original and successor bridge ABIs, for 30 observations. The ABI
probes stop at the named acceptance boundary before `getpid`, identity checks,
locks or loader state transitions. Input bytes, output bytes, surrounding
canaries and the untouched 25 MiB workspace are checked. All captured component
inputs and their nine physical identity fields remain unchanged.

The complete report and source test output are in
`docs/evidence/hia-publication-loader-admission-20261211/`.

## Remaining qualification

These observations qualify the bounded admission component only. They do not
qualify full fusion-packer execution, complete loader behavior, publication
frame construction or returned-status interpretation, the complete release,
installed Worker/MCP callers, or removal of the retained development stack.
The remaining publication frame/result regions require their own HIA source
ownership and ordinary native construction. Current full graph/product bindings
must be rebuilt after all composed source changes; historical product hashes
cannot be transferred to this successor.
