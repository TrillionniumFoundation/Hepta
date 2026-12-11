# Retired Worker inputs for Page author controls

The current Worker publishes protocol `03` only. The two earlier Page author
assertions still exercise the historical `01`/`02` selectors and the old hosted
Core companion wrapper. Calling those assertions through the current protocol
selector was an actual domain mismatch: the original 17-control gate reached
15 passes and two errors after the missing profile data was restored.

The current protocol selector and current installation author remain unchanged.
`tools/hia_page_retired_profile.py` supplies a separately named historical data
domain for those original source assertions. It never restores the retired v2
profile to the current tree and never enters historical bytes into the current
physical capture.

## Complete source relations

The existing final-consumer history binds the complete public predecessor
`0c1c524edf58e22bef42b12c17ec858a277ffa6e`, tree
`dfe959c3e7a695559dee6db4828c12a59078bf79`, to its declared surviving-source
endpoint. The Page helper uses those existing inverse/forward relations and
checks complete Git blob identities.

| Historical module | Bytes | SHA256 |
| --- | ---: | --- |
| `tools/hia_worker_protocols.py` | 3,399 | `4c54be46a0ec54d030b7497cc30f80a68b7475549fe4c57e9b65f3c00916045b` |
| `tools/hia_worker_protocol_model.py` | 3,609 | `e59845b1a3c019fc7cfab8b3f90a90c837a5bd992668ec829e24fb4c3b0da44f` |
| `tools/generate_hia_worker_install_recipes.py` | 17,092 | `6b97b67fe020eb8f57ee5bced3420e9214355ea3a401f3b4797ecc5e5a71d1c7` |

The complete three modules execute in private namespaces backed by their actual
materialized bytes. Their historical protocol imports do not replace ordinary
`tools.*` modules. The old `profile` function still contains its complete
`wrap_core` edge; the old model still applies its original helper counts and
protocol rules.

The complete old authority contains 1,934 paths and is separate physical data.
ABI reads and the hosted model's Python filename enumeration use the bound
historical Git index. Current source reads remain captured and are checked
again at completion. Eleven shared author dependencies are required to match
their complete old bytes. The binder contributes only its two unchanged literal
declarations, `PROFILE_IMAGES` and `REFERENCES`; the complete old/current
declarations and the actual imported values are checked. Its retired code
generation functions are not selected by this source-control domain.

This is a bounded historical authoring view, not a historical full installation
or a claim that the entire current repository is an old checkout. The helper
records the physical current shared dependencies separately.

## Retired and surviving profile bytes

The v2 profile is taken from the authenticated complete retired-source archive:
11,272 bytes, SHA256
`8823a82053a5c5c4d4e918e17baecc4d9803f923c74a3de0aea4b258a42ff176`.
Its current path remains absent.

The surviving current v3 profile is 9,053 bytes, SHA256
`35bcbf82664cbb9bf63131d4974dcf992a9613a2546b41b9aeeb2e7b9ca6af73`.
Its complete historical comparison is 11,272 bytes, SHA256
`f2f2cb04906fa77f06e4a82a3484705230722147f6cdb57566b0d6c6bceae79d`.
The original 658-byte two-profile assertion remains unchanged and consumes
only these two explicit historical inputs.

The two complete checked-in predecessor fixture files, all 17 original method
IDs, their ordering, assertions and original 120-second gate bound remain
unchanged. Three additional current controls verify that the ordinary `03`
author reproduces the complete 9,053-byte physical profile, that private old
functions cannot replace the current protocol module, and that the retired
path remains absent.

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_artifact_page_native_source_profile \
  tests.test_hia_native_page_composition \
  tests.test_hia_page_profile_composition
python -B tools/run_hia_unittest_gate.py tests.test_hia_page_retired_profile
```

These are source and authoring observations. No native Page execution, complete
Worker installation, cold release or whole native delivery is qualified by
them. Current protocol `03` continues to require its own original execution
and installation gates.
