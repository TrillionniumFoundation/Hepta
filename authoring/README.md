# Development authoring inputs

The three Darwin `*.author.py` files are Python-syntax authoring templates.
They contain typed functions, loops and unresolved authoring constants. They
are inputs to the development generators in their respective directories;
they are neither the public HIA assembly syntax nor directly executable
Python modules. The generators parse them with Python's `ast` module, build
HIA Core functions and render checked HIA assembly.

| Authoring template | Generated HIA source |
| --- | --- |
| `aarch64_darwin_cold_admission/admission.author.py` | `examples/hia_bootstrap/darwin_cold_construction_admit.hepta` |
| `aarch64_darwin_cold_construction/construction.author.py` | `examples/hia_bootstrap/darwin_cold_construction_owner.hepta` |
| `aarch64_darwin_leaf_owner/policy.author.py` | `examples/hia_bootstrap/darwin_leaf_process_owner.hepta` and the `uint`/`put` helpers in `darwin_leaf_process_owner_packer.hepta` |

The checked `.hepta` files start with `hia-asm.v1`. Their runtime behavior is
implemented in HIA. Reproducing them from these templates is a separate
development activity that uses Python. The existence of the templates does
not establish native bootstrap independence or qualify a Darwin runtime.

These templates previously had misleading `.hia` names. The naming repair
preserves their complete bytes, every generated `.hepta` source, the retained
`definition.json` records and recorded hardware evidence. The exact old and
new paths, source identities and generator edits are retained in
`tests/fixtures/hia_authoring_source_suffix_v1.json`. Historical path strings
remain historical; they are not rewritten to describe a run that did not
happen. `tests.test_hia_authoring_source_suffix` checks the migration and
reproduction boundaries. The Core-only source gate continues to reject
legacy HIA suffixes and rejects these templates if renamed to `.hepta`.
