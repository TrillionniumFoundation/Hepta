# Combined native HIA VerifiedProgram record qualification

This integrates the payload properties from commit `3a7e7ef44f39acc568035f9c7f39b0dc26ee57dd` and state protocols from commit `3bde817f166738e72f1734599a85ab4197d24bf8` into one compiled record image and one CPython extension.

The original record, payload-property, and state wires remain separate. Their request, effect, workspace, and literal headers are preserved. Original record mode 8 remains refused. The C carrier combines the primitive implementations, argument binding, captured globals, and GC traversal without choosing HIA policy successors.

## Executed joint qualification

All commands below ran against the same final build on actual ROG CPython 3.14.4:

| Gate | Passed result |
| --- | --- |
| Existing object comparison | 1,268 original/native pairs; zero original method-body calls |
| Existing native ABI | 512 actual calls; 39 refusals; 14 literal queries |
| Existing private construction | 10 isolated processes |
| Payload properties | 86 original/native pairs; 204 ABI calls; 33 refusals |
| Native HIA SHA256 provider | 14 byte inputs, including padding boundaries and a 1 MiB input |
| State, copying, and pickle | 199 original/native pairs; zero original method-body calls |
| State native ABI | 1,763 actual calls; 24 paths; 436 fault positions; 43 refusals |

The compiler SHA256 is `acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9` (641,344 bytes).
The combined HIA image is 144,745 bytes with SHA256 `67c958d161f7e26a89d2b7f7ddd4f66ea9ccdb61f19f5025b4b97a1efbca105f`.
The extension is 197,720 bytes with SHA256 `6e738206e7dc6b4a157a352bc7c02c6d64be691d79a9c096f3c24a8201d67861`.

All eight command exits were zero. Nineteen pinned input files, including the compiler and original comparison tools, were unchanged across qualification. Existing assertion budgets and comparison tools were not edited.

[Complete compressed evidence](https://github.com/TrillionniumFoundation/Hepta/blob/e7f3559e0ae85f8a68a815d1a11151eab2b49fed/docs/evidence/native_record/combined-20261201.json.gz) contains the build receipt, all six complete qualification reports, all eight command records, stdout/stderr, source hashes, and native image identities. It is 42,949 bytes, SHA256 `32c05948de91793b05570efc1630a2c12535829b8ed605606f85fd34c491084f`.

## Scope

The two component commits separately qualified CPython 3.12.14 and 3.14.4. This combined build was executed on CPython 3.14.4. A combined 3.12 execution is not claimed.

These are native object protocols. Complete program verification, the remaining report APIs, default import/provider activation, arbitrary host callable implementations, complete reflection, and all GC/allocation schedules are separate qualification obligations. The retained original object report describes its narrower test domain; its historical state/pickle flag is not rewritten to claim that its old tests now cover the new state protocol. The separate state reports provide that evidence.

Use the existing build helper followed by the unchanged object/ABI/private gates and the new payload/state gates, passing one common extension and image. All exact invocations are retained in the evidence.
