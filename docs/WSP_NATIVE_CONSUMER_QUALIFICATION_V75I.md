# Native slot consumers and cold qualification

The versioned slot consumers now use the original selected journal and lease records. The generated tool catalog and the original contract validator describe the same interface. The observer transport retains complete request and response bytes through sealed memory-backed descriptors, allowing the original cold qualification to finish within its existing deadline on the measured host.

## Included changes

- Connect the versioned slot consumers to the existing request, lease and journal ownership paths, including replay after an interrupted SQLite commit.
- Regenerate the authoritative catalog, journal source and selfhost source identity. The native-tool catalog contains 15 tools; its existing schema checker completes all 491 checks.
- Preserve the original native observer executable and framing while replacing its host pipe relay with sealed request and post-exit response descriptors. The response extent is the actual written extent, including refusal, trap and timeout evidence.
- Add an explicit opt-in x86-64 SHL/SHR-by-CL decoder and symbolic semantics. The low-six-bit count, zero-count flags, aliased RCX operand and full-width checked-shift guard have independent controls. Existing public proof profiles retain their original admission rules.

## Actual qualification

| Check | Observed result |
|---|---|
| Original request recovery and source controls | 8 request-recovery controls and 2 source controls passed in their retained execution |
| Versioned slot consumers | 16 controls passed, including two actual cold-worker machine-code cases; the other controls explicitly use their declared SQLite/ABI fixtures |
| Authoritative catalog | 15 tools, 30 schemas and 491 schema checks; complete catalog bytes reproduced |
| CL instruction semantics and original Safe Core regressions | 50 tests passed, zero skipped, after restoring an omitted original test fixture in a fresh source copy |
| Native observer controls | All 27 tests passed, including complete byte comparisons against the prior pipe transport and real native failure/timeout controls |
| Original cold qualification | All 38 phases completed with PASS and zero phase exceptions; all 11 outer checks passed |
| Original cold owner | Exit 0 observed after 173.380600049 seconds, before the unchanged 180-second deadline; process cleanup confirmed |
| Cold command | Wall 175.244104186 seconds; children CPU 355.068437 seconds; the original two-worker bound remained in effect |
| Selected native journal integration | Three selected tests passed: acknowledgement/replay ordering, versioned consumers with original leases, and a real SQL commit-fault case |

The initial CL regression execution ran all 50 tests and produced two errors because its source export omitted `examples/hia_safe_core/guarded_update.core.hepta`. The original file was restored from the exact Git base in a new export; the unchanged 50-test selection then passed. Both observations are retained.

The earlier complete cold attempt reached the 180-second deadline with 32 of 38 phases sealed. Its timeout and partial results remain separate from this successful run. The successful timing is one observation on the measured Linux host, with approximately 6.62 seconds between the observed qualification exit and the original deadline.

## Exact identities

- Original source base: `0e494f6ef72109fd58cd4db07af5b072f92d1dfe`.
- Generated native-tool catalog: 484,537 bytes, SHA256 `c91937bd696b76a604185bf67895ce429048e8cb8b9196c1724dbc179b74ffcf`.
- Generated journal source: 411,078 bytes, SHA256 `c82a8bdca3c442e96b3031d55746eaa8cc8828ac27f39e7de80071994997a9bb`.
- Generated selfhost support: 295,873 bytes, SHA256 `6fdc9fe7b82290fbf133a15f1a05bd146df267a7a29a18abc13081b6a0d0b8aa`; 1,573 files in its declared source identity.
- Complete outer cold report: 186,580 bytes, SHA256 `705b9bc4be89a043bc9d83a4719cc68db72b68c21fbf31b896ed83666173ddc5`.
- Complete nested qualification report: 34,861,076 bytes, SHA256 `2399af715901e8cfb54080e4dc8a64a055fc128a80c9449de634cf815cc632c8`.
- Exact owner implementation: SHA256 `1c507ab9a1b67f80aecba5690c4057d6b19100cfd0e83e1681cf4add63b673eb`.

The source change includes the ordinary reproducible generators and tests. Full reports and original execution receipts are retained with the research evidence. Hosted CI has a separate result and must be checked on the resulting commit.

## Scope of the result

These observations qualify the selected journal/consumer and observer paths on their stated source identities. The complete three-buffer checkpoint helper still requires its separate bounded-loop and machine-refinement work. The opt-in CL semantics supply one needed component of that work. Model-quality comparisons and activation of edited weights remain governed by their separate experiment and model-slot owners.
