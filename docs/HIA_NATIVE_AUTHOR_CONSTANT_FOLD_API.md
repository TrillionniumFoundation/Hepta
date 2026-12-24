# Explicit developer native author constant-fold API

The ordinary `tools/generate_hia_selfhost.py::document()` and existing
`document_native_liveness()` remain unchanged. The separate developer API
`document_native_liveness_fold(liveness_manifest=..., liveness_manifest_sha256=..., fold_manifest=..., fold_manifest_sha256=...)`
selects the previously scoped native parameter mask then explicitly calls the
new HIA constant-fold decision owner. The original full Core verifier runs
before and after each author transformation. No selected hosted fold fallback.
The installed package provides `hepta.hia_author_constant_fold_native.fold_authoring_constants_native`
for explicit developer authoring over verified primitive v8/v9 Core only; not
ordinary user input optimization, runtime/default authority or general scope.
Host frames typed SSA fields and relays native decisions; original verification,
author syntax lowering/forwarding, and executable/source custody remain hosted.

HIAFOLD1 uses block-local typed literal normalization, wrap-only integral casts,
add/sub/mul, canonical same-type/value aliases and dead literal decisions. Checked,
trapping, effects and control remain; native validates bounds before any writes.
Original cap16 block params, 1024 rows/slots,8192 refs,64 terminal refs, input131136,
output32768 and workspace65536 remain. Explicit structural result guards use
ValueError (not removable assertions); actual loaded image and buffer guards
are checked before/after entry. Failure never triggers a hosted fallback.

Exact source d68990fc4031e8615d6dd7d520a65823583f4b7a437f2c804be84bb69b2ec43c,
Core d360a4088995af311bc66e089870e52dec0729e4045577d8c3225201e9add319,
image 48fef5fd66feb77550b4c79e9185fefe992c42659ed3fd4fefc644c552b4597d.
This new helper was built twice by historical admitted #1953 B3
b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96,
original cold receipt 2dc1f9c63613afbaec21dbb18c008bc94c93a324e754cbf1a4086b9d4533631b;
new helper was absent from that cold source. Historical developer-only selection
manifest is `hepta.hia.author-constant-fold-native.v1` with exact schema,
source/Core/image/historical compiler/cold identity, fixed image filename
`native-author-constant-fold.image.bin`, and strict boolean `matching_current_cold: false`.
The manifest and image are externally owned, not an implicit installed
executable/default. The exact HIA source is an explicit non-Agent package resource.
No Agent roster changes or current cold qualification inheritance.

Prior separate #1992 actual source proof and #1997 source-package proof:
126 original functions/1520 blocks and 104 synthetic functions/106 blocks,
26 raw malformed transactional refusals, 18 API refusals and four `-O` controls;
final original source 468872B SHA30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35.
Prior exact raw report is #1992 `experiments/hia_native_author_constant_fold_20261224/REPORT.json.gz`
with decompressed SHA256 `1d35f8340e36bf5041f2f50ab703e87ac0e91cd56ffcd09a9b6a17436ed1c33b`.
Fixed selected manifest example: #1997 experiment `fold-manifest.json`, SHA256
`860682152f8314e50b2d6df72f81984a920fbacb982b980c7bfdbac325ff36bc`.

Source-only replay uses normal supported CPython3.12.16:

```
python -B tools/generate_hia_author_constant_fold.py <repository> <new-helper.hepta>
python -B -m unittest tests.test_hia_author_constant_fold_native
python -B tools/qualify_hia_author_constant_fold_api.py <repository> <package-root> <liveness-manifest> <fold-manifest> <prior-1992-report.gz> <new-result.json.gz>
```

For installed-package qualification, `package-root` is a separate actual wheel
installation, not the source tree. Exact package source regeneration, native
owner identity, original source/reference, actual native raw witness readback,
negative controls and unchanged default are measured each time. Source support
declarations alone are not installation, matching-current cold or runtime evidence.
