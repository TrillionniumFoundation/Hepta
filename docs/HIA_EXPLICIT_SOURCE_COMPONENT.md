# Explicit assembly source component

This source port adds the HIA-owned `native_explicit_assembly_source_input`
component to the nominal constructor and object-build inputs. It selects only
the explicit `hia-asm.` prefix, reuses the existing assembly syntax owner, and
passes translated bytes to each consumer's complete Core admission. Invalid
selected syntax and unsupported versions refuse without a format fallback.

The component retains the original 8 MiB input/Core extent, 16 MiB parser output,
131,072-byte parser workspace and existing function, block and operation limits.
The object-build source image is the fifth checked packed image. Its physical
ordinal is 33; the four previous packed ordinals remain 17, 18, 19 and 20. The
complete packet is verified before any output is published.

The release recipe preserves the full presentation source for edit consumers
and uses the existing narrower presentation source only for object construction.
Compilation remains grouped in batches of at most 12 sources. Existing
constructor framing operations 4 and 5 remain accepted; the explicit source
component adds operations 6 and 7 for the 24-object constructor and role 59.

The hosted reference and explicitly selected CLI controller route selfhost
inputs through their dedicated verifier. An ordinary nominal JSON input reaches
its selected native owner as the original bytes. The normal Core verifier API
is unchanged.

## Current evidence and remaining production work

The December 10 continuation ported all 28 component files onto
`0a598951989a468b44848a0ac87f049488045e26` only after confirming that every
existing file had an identical Git preimage. The two complete component modules
then passed all 16 methods in 14.372 seconds with no skips, including the actual
ELF object and independent C caller. The source handoff itself was unchanged.
These results remain component evidence; the new source authority and actual
current-source production described below are still required.

The ten original explicit-source and packed-image method bodies are retained
from `73ded6cd9c6a1d826750914084d0242901aea536` and pass in the current HIA reference
VM. The six original component CLI methods also pass, including a real emitted
object linked to an independent C caller and invalid-source refusal before
publication. These are component and reference-entry controls. The object
caller uses the direct object emitter; it does not qualify native HIA compiler
construction.

The current generic word author already has a more specific complete-program
selection than the older branch. This port keeps that current author unchanged.
The two unrelated older generic-author assertions and the old package-history
assertion remain preserved in the audit evidence. They are not counted as
passing current generation controls.

The current native authority and cold catalog remain unchanged at 1,924 and
1,923 paths. Before this component becomes the default native generation, an
explicit complete authority successor must add exactly
`examples/hia_bootstrap/core_cli/source_input.hepta`. Normal preparation must
then produce and bind the matching contract, all source products, nominal
manifest, CLI source-history relation and package inventory. The original
seven-root, sixty-phase and installed gates must run against that exact source.
This source port grants no current cold, installed, release or retirement
qualification.

The original component controls can be run with:

```sh
python -m unittest -v tests.test_hia_explicit_source_input
python -m unittest -v tests.test_hia_explicit_source_component_routing
```
