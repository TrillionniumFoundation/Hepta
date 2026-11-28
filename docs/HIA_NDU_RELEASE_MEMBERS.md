# NDU Store names and package resources

The Store member grammar requires an alphanumeric first byte. The native NDU
runtime keeps its existing private resource names. Ordinary construction and the
stage-18 HIA DAG now publish the following explicit names:

| Store member | Installed resource in hepta/ |
| --- | --- |
| hia-ndu-evaluator.elf | _hia_ndu_evaluator.elf |
| hia-ndu-evaluator-native-build.json | _hia_ndu_evaluator_build.json |
| hia-ndu-rank-engine.bin | _hia_ndu_rank_engine.bin |
| hia-ndu-rank-context.bin | _hia_ndu_rank_context.bin |
| hia-ndu-normalizer.elf | _hia_ndu_normalizer.elf |
| hia-ndu-public-proof.elf | _hia_ndu_public_proof.elf |
| hia-ndu-threshold.hiadat | _hia_ndu_threshold.hiadat |
| hia-ndu-rank-build.json | _hia_ndu_rank_build.json |

The native depot installer retains the Store names. The component installer is:

```sh
python -I -B tools/install_hia_ndu_release.py \
  --release /absolute/verified/depot/digest \
  --package /absolute/installed/hepta \
  --report /absolute/new/component-installation.json
```

The existing package must already own the native sources and both exact build
contracts under hepta/_data/. The installer captures all eight products, checks
their complete bytes and modes against the fixed contracts, rejects occupied
targets, and verifies all sources and installed resources before returning.
It neither builds replacement products nor changes the NDU contracts or default
runtime selectors. A component installation receipt is not whole-wheel,
whole-release, cold-build, or behavioral qualification.

The original installed behavior program is preserved byte for byte. Its
preparation uses the same product installation function. The new source control
also inverses only the eight HIA DAG publication-name records and requires the
complete predecessor DAG SHA-256, so compilation, construction, byte pins,
terminal input captures, and publication ordering remain unchanged.
