# Explicit package domain for the native projector

`tools/hia_native_budgeted_core_pipeline_package_domain.py` selects
`native-budgeted-core-native-pipeline-v1` in the existing complete package
reader. Its default domain and all earlier explicit domains retain their
behavior. The new domain accepts only the complete current 1,920-path
authority and 1,919-path cold catalog.

The domain checks all eight complete native source buffers in order: the
retained guarded-VM inputs, the three Core components, the pipeline packer,
the private-header compiler and the new projector. A missing, changed,
mutable or additional input fails. Both complete catalogs must inverse to
their exact preceding bytes and then forward to the actual selected bytes.
All native-source rows and the support-contract exclusion remain checked.

The package selection owns actual physical reads and retains its existing
namespace and terminal checks. Historical catalog bytes are named
comparisons, never replacements for current physical files. Every previous
source-profile module and its fixed inputs remain checked. The new support
module, controls and this document occur exactly once in both the source
manifest and construction inventory.

The new tests have two separate scopes. Eight data methods check complete
catalog relationships, all eight buffers, the full preparation/worker
inverses, the exact NDU source-count inverse and normal HIA author equality.
Eight whole-source methods use the freshly bound normal package selector,
including seven inherited methods with unchanged bodies. The latter must
run only after the normal writer has bound the actual new Git input and
generated its actual selector, profile and complete retained history.

```sh
python3 -B -m tools.hia_native_budgeted_core_pipeline_package_domain --check
```

This entry checks source data. It grants no native, installed, cold or
historical qualification. Native support-contract generation remains part
of the normal preparation path described in
`HIA_NATIVE_BUDGETED_CORE_PIPELINE_SOURCE.md`.
