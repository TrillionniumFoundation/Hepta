# Exact current MCP author source and lexical partition reproduction

Source observation: exact Hepta #1505 commit
`91d9a2e77ffdd4ada2bbb9b33d1689db2b651877`, tree
`e262aab4af4dd981671d76ac7d819b7299bb62fb`. Source support SHA-256
`4867edbdb4c1f0465b26ca63d1aa187897fc0a749a441d1426a04c9cc5177017`.
The original current-author contract SHA-256 is
`fcc0ea12b162c5108dc55b69d0c12cc4d6e743f455b92d8b2d79169a56ca8fa8`.

A fresh guarded source author replay on Dot returned
CURRENT_AUTHORS_REPRODUCED in 122.514 seconds. All 220 captured inputs
were rechecked, 139 source modules loaded, all 64 role bindings
(62 distinct canonical sources and one supplemental HTTP source)
reproduced 63 exact checked-in HIA source documents, 8,572,494 bytes,
2,215 functions, 29,451 blocks, 154,416 operations. All complete Core
round-trips and both original/private source rechecks were true; all
12 original public tools were retained.

The separate actual source partition checker returns PASS for four
complete schema/diagnostic subjects, each with four exact modules. The
largest per-module counts across each subject remain within the original
128 function records / 1536 blocks / 8192 operations limits. The 25
strict author/lexical partition tests passed with no skips, including
changed-function and over-capacity refusals.

The attached reports are the actual author replay and source partition
outputs and strict test log. This evidence is strictly source-only.
No native target entries ran, no matching native compiler, Worker,
MCP installation or production route is qualified by these reports.
The original #1505 cold failure is retained separately. Later source
identities require their own corresponding acceptance, not reused
historical cold or executable receipts.
