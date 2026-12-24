# Explicit developer native author empty forwarding

The ordinary `tools/generate_hia_selfhost.py::document()` and previous
`document_native_liveness()` / `document_native_liveness_fold()` are unchanged.
Separate `document_native_liveness_forwarding_fold` accepts three independent
fixed developer manifests/digests: original native liveness, new native
forwarding and previous native fold. The explicitly selected route never calls
hosted compaction/fold. The ordinary complete Core verifier runs before/after
liveness, forwarding and fold; hosted typed graph field framing, syntax authoring,
result relay and executable custody remain. It is authoring of the compiler's
own Core only, not ordinary user input optimization or runtime authority.

HIAFWD01 native owner selects op-free nonentry jump blocks in original order,
rejects cycles, substitutes parallel edge arguments simultaneously, and removes
selected blocks. It validates exact block/edge extents, target parameter counts,
local terminal SSA slots and zero padding before writes. Native emits active mask
and complete edge table including removed edges. Host relays actual active edges
with structural guards (explicit ValueError, not removable asserts); no hosted
forwarding fixed point or fallback. Caps256 blocks,512 edges,16 block parameters,
2048 local slots,8192 op count, input90176/output80000/workspace256. Original full
verification checks all typed parameters, operations, effects and control.

Exact source SHA af2fbf8928666ce57971ed87f07cba3861ff90e1de7f0621b83e492a1db903b1,
Core 7f4ee0a763c74897734bb2a34f626538a2b4fd1c4d08c802a067d5f1adc3d905,
image cf6ec6d0ee80e5f0cb576538961494a9ceada7578a96da96efdc75ba1fddef5d.
Historical #1999 original admitted B3 b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96,
cold receipt 48ab65ab654ec657431b6b583a2bb47bf7c38f059930461d1f2a62d441431eb7;
new source absent from historical cold. Exact external developer manifest schema
`hepta.hia.author-forwarding-native.v1`: schema, source/Core/image/compiler and
historical cold SHA256, fixed image filename `native-author-forwarding.image.bin`,
strict false matching_current_cold. Installed original HIA source is direct
non-Agent package data; executable and selector externally owned. No prior or
current native authority transferred and no Agent roster/default change.

Prior independent #2007 actual proof: 126 original functions,1777→1520 blocks
(257 removed),10 synthetic functions (260 removed),136 native liveness and136
native forwarding calls, actual prior native fold after forwarding1520 blocks,
final original468872B SHA30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
29 malformed raw transactional no-write; first original invalid entry rejection
retained and synthetic fixture corrected before valid test. Independent complete
raw output, workspace, and liveness receipts exact. Prior original raw report
#2007 `experiments/hia_native_author_forwarding_20261224/REPORT.json.gz` decompressed
SHA `20239bd0488e718fd62c91661bcf89747849fd1e46eb35c3db15f6a4e4f708ea`.

For source/isolated installed developer qualification, normal supported CPython3.12.16:

```
python -B tools/generate_hia_author_forwarding.py <repository> <new-source.hepta>
python -B -m unittest tests.test_hia_author_forwarding_native
python -B tools/qualify_hia_author_forwarding_api.py <repository> <package-root> <liveness-manifest> <forward-manifest> <fold-manifest> <prior-2007-report.gz> <new-result.json.gz>
```

This qualifier actually selects the requested package (source checkout or separate
real wheel installation), regenerates exact source, compares every raw prior
native frame/result/workspace hash, repeats all29 raw no-write controls, validates
invalid pins/Core/result controls and original default/prior routes. A source
support profile alone does not establish actual install/current cold/whole delivery.
