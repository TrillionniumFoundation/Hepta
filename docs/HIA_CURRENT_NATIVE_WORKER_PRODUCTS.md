# Current native Worker prerequisites

This module builds two real prerequisites for a current native Worker:
the owned reference executor and the four-entry Read carrier. It uses the
currently cold-admitted B3 compiler and the original native HIA packers. It
does not accept a historical executable or a historical qualification receipt.

The materials manifest has schema
`hepta.hia.current-native-worker-build-materials.v1`.
Its complete `sources` map is the exact union required by the selected
roles. Each source records an absolute ordinary path, byte length, SHA256,
Git blob ID and origin commit. The builder captures every file and checks
the Git blob from its full bytes. A supplied source cannot override a
different source at the same path in the compiler's current Core tree.

`owned-reference` uses an explicitly named
`current-flat-acyclic-owned-reference-v1` ABI. It validates the complete
current compiler observation, every function's frame prologue and complete
call graph, and proves a maximum of 256 frames and 6 MiB including the public
wrapper allowance. A cycle is rejected. The historical v95 private guard
remains unsupported by this profile; its earlier failed builds remain failed.

`read-carrier` recompiles all four policy bodies and packers. Each
member is verified against its captured adapter, then the original HIA final
packer links all four bodies. Full ELF bytes, every relocation and every
aligned member body are verified. No host linker writes the product.

Use the installed `tools/build_hia_current_worker_products.py` entry with
explicit compiler, cold-report and materials SHA256 arguments, one or both
role selections, and a new private output directory. Successful outputs have
a complete `BUILD.json` receipt. Failure retains intermediate outputs and
an explicit failed receipt; it does not authorize their installation.

These products alone do not qualify a complete Worker, installation,
request execution, release, terminal authority or recovery. The remaining
installation DAG must consume their actual receipts and complete the
original release and recovery controls. Default sealed memfd execution and
the separately selected connected fs-verity profile retain separate results.
