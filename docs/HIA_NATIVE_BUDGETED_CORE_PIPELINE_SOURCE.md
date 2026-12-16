# Normal source registration for the native Core projector

The explicit source profile is `native-budgeted-core-native-pipeline-v1`.
Its native authority contains 1,920 paths and its cold input catalog contains
1,919 paths. The difference is the existing self-hash-excluded support
contract. The one new native input is
`examples/hia_bootstrap/native_budgeted_core_projector.hepta`.

This profile retains every byte of the preceding private-header, pipeline,
component and guarded-VM profile sources. Removing the one projector path
must recover the complete fixed 1,919/1,918 predecessor catalogs, including
their serialization. Neither a count nor a subset test can substitute for
that inverse. The new profile reads its actual current catalogs; predecessor
buffers are used only for the named historical comparison.

## Reconstructible source inputs

`tools/generate_hia_native_budgeted_core_projector.py` is the normal author.
It uses the existing JSON frontend, assembly renderer and self-hosting
authoring helpers, plus `tools/hia_native_budgeted_module_json.py`. The full
261,662-byte emitted HIA is retained. The new profile fixes the complete
direct author, renderer and runtime adapter input bytes, and recursively
checks the unchanged predecessor profile inputs.

The explicit development manifest and `SOURCE_FILES` inventory register the
projector, its authors, decoder, adapter, generic Core contract, unified
source entry, source profiles, tests and documentation. These Python and
documentation inputs remain development sources, outside native authority.
The normal source-snapshot writer already copies the union of the explicit
manifest, construction inventory and admitted native sources. No new wheel
default or implicit installed command is selected by this registration.

The normal author and catalog writer can be invoked from the selected source:

```sh
python3 -B -m tools.generate_hia_native_budgeted_core_projector --check
python3 -B -m tools.hia_native_budgeted_core_pipeline_native_profile
python3 -B -m tools.hia_native_budgeted_core_pipeline_native_profile --check
```

The HIA author without `--check` regenerates its normal source. The catalog
writer uses the existing `synchronize_authorities` implementation and then
compares both entire outputs with the declared complete inverse relation.
It does not write a successful native contract or manufacture cold evidence.

## Normal preparation and contract generation

`tools/hia_native_budgeted_core_pipeline_native_prepare.py` is an explicit
successor of the complete private-header preparation entry. Its source must
inverse exactly to the preceding entry. The existing eleven actions, actual
process owner, cleanup, time limits and all prerequisite flags remain.
The added required flag is:

```text
--native-budgeted-profile native-budgeted-core-native-pipeline-v1
```

All preceding explicit selections remain required: current-base NDU,
current source-length frame, current word factory, guarded-word reference
VM, complete Core components, Core pipeline and private-header source.
The wrapper selects the new worker author and source graph profile. It
retains the seven-stage graph and every existing component publication.
The projector is compiled by the unified entry from the newly admitted HIA
using the matching cold B3; source registration does not add an audit image
or another bootstrap root to the graph.

The selected NDU author retains its complete existing 89-source, 99-input,
eight-member observation relation. Only the explicit authority count changes
from 1,919 to 1,920, with a complete source inverse. This is an author-source
relation and does not describe a new 205-call construction.

The ordinary preparation path must regenerate metadata, Worker assets and
the support contract from the actual new catalogs and input bytes. Any
generated changes require a new frozen source identity. The subsequent
same-HEAD preseed/preparation, construction/export and cold qualifications
must belong to that identity. The earlier private-header cold report cannot
qualify this added projector source.

## Execution and verification boundary

The unified `compile-source` entry keeps its full same-source cold admission.
After native syntax and native partition/request serialization, complete
Core/body/SSA/resource and borrowed-ABI admission still runs on the host.
Native frontend, object and linker components consume the actual packet
slices. The resulting ELF remains an output artifact, not an executed target.

The old 8,192-operation monolithic compiler input limit and all existing
per-module limits remain unchanged. Registration, source controls and a
successful author check alone do not establish a native build, an entire
compiler fixed point, an installed release or absolute machine-code safety.
