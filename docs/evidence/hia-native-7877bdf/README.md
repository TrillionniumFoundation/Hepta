# Fresh M3, Core/JSON and private Agent acceptance

The original Linux x86-64 run completed all fourteen steps of
[`qualify_hia_m3_chain.py`](../../../tools/qualify_hia_m3_chain.py) and then
the unchanged [`hia_m3_agent/qualify.py`](../../../experiments/hia_m3_agent/qualify.py).
The three controlled installation interruptions returned their required HOLD
outcomes without publishing a selectable manifest. All eleven other steps
completed successfully. Both outer processes exited zero and published complete,
durable logs.

## Source identity

| Identity | Exact value |
| --- | --- |
| Actual tested commit | `7877bdf2e758e5f7568c845be7b977965db043d5` |
| Published repair commit | `f1c8a3b5039e19fa4daadcca2c67a5fb19e4ad56` |
| Tree shared by both commits | `1b14cee0b0f2adad12a5f58c7d935f5ea7b3a085` |
| Parent of both commits | `11ce24d78c5e75c00005b2ce5b2dc01227f2f5fc` |
| Original 1,107-byte Git bundle SHA-256 | `3b10bffceca4d53e09d565e149311479ac35ee89f0e59852788b31c5da7d03f5` |

The [published repair](https://github.com/TrillionniumFoundation/Hepta/pull/2354)
refreshes three generated source inventories. The connected publication path
created different commit metadata; its tree was independently compared with
the actual tested commit. No receipt was relabeled, and no native gate was
repeated merely to change commit metadata. The original bundle is retained
with the private original reports so the exact tested commit can be restored
on top of its stated parent.

The source checkout was clean, canonical and non-promisor. The original chain
also checked its identity on exit. The host used CPython 3.14.4 with
jsonschema 4.19.2, Linux x86-64, `/usr/bin:/bin`, an isolated environment and
private temporary storage on the home filesystem. The cold source-only export
and native construction children kept their original isolation and limits.

## Original observations

| Step | Original observation |
| --- | --- |
| Cold replay | `COLD_SELFHOST_REPLAY_PASS`; all 11 checks; 69.828523183 seconds including source checks, below the unchanged 180-second limit. |
| M0 installation | 38 native calls and original storage reconciliation after ECHILD. |
| M0 to M3 | 19 retained generation stages, three completed transitions, 175 native calls. |
| M3 interruption and fresh recovery | Two distinct 16-call observations; interruption left no selectable manifest; recovery published the actual M3 installation. |
| Core interruption and fresh recovery | Two distinct actual M3 Core compilations, one per observation; guarded output, original file custody and cleanup were reconciled. |
| JSON interruption and fresh recovery | Two actual M3 JSON compilations per observation; private decoder/canonicalizer installation bound the original Core and M3 lineage. |
| Core controls | Three native cases, two positive package cases and twelve package refusals. |
| JSON controls | Five native cases, two positive package cases and twelve package refusals. |
| M3 Worker | 49 ordinary Worker calls; the original complete compiler object and fresh-request replay checks passed. |
| M3 Core Worker | 51 ordinary Worker calls; the native Core composition and complete compiler case passed. |
| M3 JSON/Core Worker | 73 ordinary Worker calls; original five-stage intake observations, replay and refusals passed. |

The native construction wall/CPU/memory/stack limits and the Worker process and
context limits were unchanged. The three Worker stages took 102.600, 178.119
and 392.073 seconds respectively; these are observed stage times, not new
timeouts. The chain did not exercise SSH or Rust MCP and did not change an
active service.

B1, B2 and B3 have SHA-256
`b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96`.
The edited-source sequence retained distinct M1 and equal M2/M3. The original
Worker objects have 629,272 bytes and SHA-256
`f84ed62f275337a0aad8d69a4216116efb6791147b468d9f04f69d2f11f344f6`.
Their 628,030-byte function body matches the selected compiler. They keep eight
scalar exports, refuse the borrowed `f0` export and are never executed by
these Worker gates.

The separate Agent observer re-admitted the actual M3 manifest and all
fourteen original receipt hashes. It used M3 to compile a private `f0` ELF
and a distinct executable compiler, reproduced the edited-source successors,
then ran three compiler generations and three Agent generations. The private
installer, selector, two releases and rollback retained the original four
positive and nineteen negative controls. The traced native subtree made 389
program launch attempts, no connections and six exact Bash name-service socket
misses returning ENOENT. It ran no Python interpreter, C/Rust compiler or
external linker. Bash and file utilities coordinated the native programs; the
outer source/custody and release checks still used Python.

## Receipt index

| Retained record | SHA-256 |
| --- | --- |
| Original private `chain.json` | `b42957476dbb38bb4cebff726ad8b6d7fb4d555ea7eb46e4d284f7ff7f1c65e5` |
| [Public fourteen-step projection](m3.json) | `388a48a756aefc0f0bbcab2506fb5653f03717bc096325182c9d72ca88b216f4` |
| [Original Agent report](../../../experiments/hia_m3_agent/7877bdf.json) | `c38a48e5b2cf6da2b16a00054472133341a454588b2c16a5357777612d258fe3` |
| Original cold receipt | `7953862ff0bc779320fad022113bbdaccc30dbee3d314a08112e34984be8afc9` |
| Original M3 installation manifest | `522f2b433f7d617a6b07bd3c585fd3189ba815bcb2c8723f59727581bc7af49f` |
| Original Core installation manifest | `016d876ebed77cc74343e4cd04e854e458dac83ae6109c568a8a2c0c7cc82000` |
| Original JSON/Core installation manifest | `b93c012633b3fa961e3fef2bbe0fcff035e02c746394236f765abde12b7bceaa` |
| Original JSON/Core Worker report | `67ccf51926209dee10f63d6b54182eee958f8c90e1c2116ba15493e63614e3a7` |
| Private original-report archive, 1,080,449 bytes and 40 files | `c64c6436ad97098573b49665a083117b8a90740c3a9e7352834a7dc602003c73` |

The private archive retains the raw chain, each original stage report and log,
generation inputs/report, the three selected manifests, Agent report and trace,
the original bundle and the public projection. It contains no generated
compiler or application binaries. The independent local transfer check
verified every archive member and every original chain receipt hash. Public
projection removes private paths and issued handles; its retained original
receipt hashes are not substitutes for replaying native execution.

The original JSON/Core Worker reported:

| Installation field | Value |
| --- | --- |
| `worker_sha256` | `5888ffef6f39b1747bdc62d9cdd0d5ed24ad89286cdd2bcd403701b484d2d81e` |
| `backend_sha256` | `a9a394e0147c5a625d383c86ad0b2fa31f49f5bdb7b48a1cf9e9a7ad8c62729c` |
| `catalog_sha256` | `e2f7a2377812edd8fe500e27da70aa702ca5be16fe9510f7feb405b6e5ec84a9` |
| `native_helpers_sha256` | `2ff08919415dbdaf6fd118b679bd117579f05d6b6029af11254f163df7405307` |

## Independent public audit and remaining scope

The unmodified `check_chain` in
[`hia-native-f94386a/check.py`](../hia-native-f94386a/check.py) accepts this
fourteen-step projection. The only change to the
[`M3 Agent audit`](../../../experiments/hia_m3_agent/audit.py) is the new pair
of original report/projection hashes. Its existing comparisons cover all
twenty-three observations; this run differs from the preceding Agent reports
only in source commit, original chain hash and M3 manifest hash.

```sh
python3 -IB experiments/hia_m3_agent/audit.py
```

This closes the exact-source local M3/Core/JSON composition and private Agent
reconstruction gates. [The component ownership inventory](../../HIA_TOOLCHAIN_OWNERSHIP_7877BDF.md)
identifies the still-hosted Python, Rust, C-runtime, Store and deployment
boundaries. Rust MCP/SSH, a selected native Worker, complete application state
migration and device lifecycle acceptance require their own actual subjects
and evidence. No whole-toolchain native-delivery or production-activation
claim follows from this local chain.
