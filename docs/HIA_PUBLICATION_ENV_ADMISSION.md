# Native publication env-root admission

This component moves two existing wire-admission decisions into the retained HIA runtime owner. The complete carrier remains 14684 bytes. Only the intervals `[0x184e, 0x19d9)` and `[0x2e73, 0x3097)` change: 943 bytes in total. The other 13741 bytes remain identical, including argument bounds, declared alias windows, identity and lock operations, system calls, and the original refusal continuations.

## Complete source relationship

The three complete predecessor sources are pinned by size and SHA-256. The fixture retains the entire original packer and assembly carrier. The policy inverse reconstructs and verifies the entire original policy source. All 21 original policy functions and all 29 original packer functions remain unchanged after renaming the entry functions.

The predecessor relation accepts only the exact predecessor or exact generated successor. It never accepts an unrelated source with a matching fragment. The retained reader applies the inverse to the bytes returned by its selected reader; it does not reread unrelated physical successor endpoints. This allows a later component to compose its own inverse before this one without accepting mixed source identities.

The candidate was recovered without changing its three native output sources:

| Source | Bytes | SHA-256 |
| --- | ---: | --- |
| Runtime policy | 53968 | `ac4512bbeb001edf4d13e90e359b626937a4cb51456a4a7287d4eaf0b3662733` |
| Fusion packer | 352155 | `11ef804e405612b1f058c705f795c558ffa6e337844447f5a5e56c85ac155aa1` |
| Assembly carrier source | 48135 | `aa0af09a6a6d0839a259a3ac4110b4aff40bc2ed30f285d712001021f4ce63ae` |

The original candidate tree is based on `acfec45b3534d36917c57ca87727602261eb7cdb`. The fresh local verification copy was extracted from recovery commit `65ba299fa60853c2ccdfe1a05c9a86bdd3b953fd`; all five copied files, including the complete predecessor fixture, matched the candidate exactly. The generator enhancement changes only the source reader relationship.

## HIA decision and mechanical transport

The private frame is 48 bytes: magic `HIAPEA01`, version, mode, output capacity, validated input-alias flag, and a zero reserved word. The HIA entry only reads the wire and frame; its output view has length zero.

The decision retains both versions' bind, query, filesystem, effect, and extension admission, plus the second version's two unpublish requests. Length checks precede wire loads. Bind fields and reserved bytes retain their original conditions. Extension version 4 is admitted only by the second version with a separate input view.

The carrier calls the existing bare HIA owner through the original rel32 hole at `0x1134`. Exported entry offsets remain unchanged. The packer calls its complete retained predecessor, preserves the two original refusal statuses, and replaces only the two recorded carrier spans. Its existing typed-policy binding remains intact.

## Fresh native and source controls

Seven source controls passed: exact inverse and replay, every retained function body, all carrier bytes outside the two spans, read-only admission and original limits, file content and identity preservation, composition using a fixture-only predecessor root, and rejection of unrecorded source edits.

The native controls use the original v9-capable source-build ELF, 819827 bytes, SHA-256 `a269d454dbad5ec5ed9b7ab2e2fa6c43b34ff58f0324ae2e234d84a6bc4071fb`. The runtime policy is HIA v8 and the retained packer is HIA v9. The compiler selection is explicit; no compiler limit is enlarged.

Eight actual native compile calls completed: predecessor and successor policy and packer, each twice. Each pair was identical, and all four image hashes match the original candidate's native-build record:

| Native image | Bytes | SHA-256 |
| --- | ---: | --- |
| Original policy | 48748 | `df7e520c1cdecf5385511c828765787796bf18a6bfe6cc911c48a7790c85527f` |
| Current policy | 74439 | `7ef81ee29b5bbc47a178a4ce3825d813c40dd52472574abaaec4a247777abc54` |
| Original packer | 260706 | `b8c6fdad4975223dd2d7cc9cf78dd31824c2363296e06ba434f437fe8fa69b4a` |
| Current packer | 265585 | `779f3e4fc69a37d599703d4dc808f179f3e1037abbe0703af56718a42d2cef91` |

The current policy uses 25 functions, 213 blocks, and 898 operations. The current packer uses 33 functions, 145 blocks, and 8062 operations. Maximum blocks per function are 56 and 74. Both retain the original 128-function, 1536-block, 8192-operation, 256-block-per-function limits.

Thirty-nine ordinary valid requests were accepted by the HIA policy. Seventy-eight paired predecessor/successor ABI probes accepted the same requests. These include both bind formats, ordinary operation choices, every admitted extension magic, both unpublish requests, and declared input/output aliases.

Each ABI probe observes acceptance immediately before the retained identity and state body. A separate 56-byte observation buffer records all six live argument registers and the saved mode; every recorded value matched the original call. The probe then uses the original epilogue. It does not execute identity, lock, mapping, or syscall operations. The source and output views remained unchanged. The entire allocated 512 MiB workspace and 514 MiB output retained their initial final digests; intentional test input placements in the declared workspace alias were restored after each case. The policy's explicit private frame also remained unchanged.

Source files, generator, fixture, qualifier, and builder retained their complete content and nine recorded stat identity fields throughout the native run. The component report contains the source and product pins and all 117 positive observations. Full native stdout, carrier, and probe artifacts were produced at `/home/agent/hia-env-admission-positive-evidence-final-873998`.

## Reproduction and remaining composition

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_hia_publication_env_admission.py -v
PYTHONDONTWRITEBYTECODE=1 python3 -m tools.qualify_hia_publication_env_admission \
  --builder /absolute/path/to/pinned/hia-source-build \
  --output /absolute/path/to/new-component-evidence
```

This component qualifies the two admission spans. The report leaves full publication semantics, the whole native release, and the installed Worker false. Loader admission, frame/result policy migration, final source/product bindings, and full composed product qualification remain separate work. Global support and release contracts are unchanged by this component.
