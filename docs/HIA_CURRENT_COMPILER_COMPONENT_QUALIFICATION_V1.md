# Current compiler component qualification

This record retains newly executed component qualifications for the explicit
`word32-selfhost-record-bootstrap-v1` source profile. The original record
bootstrap body is unchanged. Its private execution scope replaces only the
source manifest callback and the current source/image binding callback.

Both runs rebuilt the hosted B0 seed and executed fresh B1, B2 and B3 native
generations. B3 used the original nonzero workspace control. Each generation
produced the same 646,696-byte image:

`6a36d0579215aa5be10caa52c1de632589e5a25003d7ac58dea6936b60d8c2d3`

## Executed gates

| Original gate | Result | Test elapsed time | Original wall limit |
| --- | --- | --- | --- |
| Worker compiler selection, file capture and actual product | 30 tests passed | 67.909 seconds | 180 seconds |
| MCP selfhost native components | 15 tests passed | 0.560 seconds | 180 seconds |
| MCP selfhost reference business behavior | 3 tests passed | 29.983 seconds | 180 seconds |

The worker product qualifier completed in 103.375 seconds. It compared the
complete packed executable bytes, executed the selected HIA compiler under the
native process owner, checked the emitted object inventory, and used an
independent C caller to execute the generated object for all 256 `uint8_t`
inputs. The original capture and execution lifetime refusal cases also passed.
The generated object SHA-256 is
`ab44452b1fe59018b38d150db461a9e2eb3635f072114775eb3bfcebfa4b34dc`.

The MCP qualifier completed in 95.466 seconds. Its reference business gate
observed real discovery, object emission and replay using the pinned native
compiler, and rejection of an incorrect manifest hash before state mutation.
Both component reports recorded unchanged source inputs. No test target,
capacity or timeout was changed.

The current bootstrap source suite separately passed all 10 tests. Those tests
check the complete four-byte source inverse, original loaded function and
namespace identity, explicit profile selection, source mutation refusals,
terminal input coverage, and the complete inverse/forward replay of six
consumer entrypoint edits. Its original console log is not in this archive;
the test command and observed result are recorded as metadata.

## Retained evidence

`HIA_CURRENT_COMPILER_COMPONENT_QUALIFICATION_V1.json.gz` contains the exact
report and log bytes, both fresh bootstrap records and source manifests, the
source overlay inventory, and the actual product observation, object and C
caller source. Every embedded file has a byte count and SHA-256 digest. Decode
the outer gzip JSON and each file's base64 `raw` field to recover original
bytes. Absolute paths in these reports identify the original isolated run.

The source snapshot starts at commit
`09b54a915d22d268cb8912600b91783923da9c87` and includes the recorded 37-file
current compiler/release binding overlay. These qualifications depend on those
current binding files; the base commit alone is not the tested source.

The executor restarted after both qualifiers completed. The original reports,
logs and observations survived unchanged in the workspace. The temporary
worktree and first compressed bundle were lost. This bundle was reconstructed
from those original bytes, and its overlay inventory was recovered from the
already uploaded archive on `ai395`. Every embedded file was decoded and
rechecked. The native gates were not rerun during recovery.

## Scope

The original B0 hosted trust boundary remains. These results do not qualify
complete cold execution, installed Worker selection binding, shared delivery,
the whole Worker or service, whole native delivery, or retirement of the
original implementation. The reports retain those false flags.

The worker product gate executed the original selection test module. The
standalone selection qualifier, ARM64 component and pipeline qualifiers, and
current MCP job bridge qualifier were not separately executed in this record.
Their reviewed entrypoint edits are covered only by the source inverse suite.

## Reproduction

Select new output directories outside a checkout containing the complete
recorded source snapshot, then run:

```sh
python3 -B -m unittest tests.test_hia_current_verified_record_bootstrap_source -v
python3 -B tools/qualify_hia_worker_compiler_product.py --output /absolute/new-worker-evidence
python3 -B tools/qualify_hia_mcp_selfhost_profile.py --output /absolute/new-mcp-evidence
```

The original qualifiers enforce the bootstrap host profile and their original
test deadlines. The worker object observation also requires a working `cc`.
