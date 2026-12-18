# Installed-release source integration

This integration joins the restored installed-release ledger at
e8135d70116bd9894dd738e5cf7aca4a6b6cdca9 to the compiler-owner source tree at
4f531ada0265bb174d2bf68f3d9ecdba8be8a7bd. Their actual Git merge base is
189e32e281e98b6de471a3b02a2bea3e0d7e300c. The shared native loader has no text
conflict: the main-side file is unchanged from that base.

The complete installed-release HIA source, current author, native transition
adapter, held-descriptor journal, seven captured helper modules, fixed helper
entry, finite qualification tools and exact historical prepared-subject fixture
are included in the current source contract. Regeneration with the merged
compiler authoring code reproduces the retained 70,936-byte HIA source exactly,
SHA-256 699fc626434ab5420a938e6565a05e8c71f2add1697e2c970908b331b48eb46d.

## Qualification boundaries

The historical restoration manifest and raw 18 journal / 9 helper control
reports retain their original compiler and image identities. They are evidence
for those original executions. They do not qualify the merged source tree or a
newly compiled image. The ordinary development candidate builder still requires
explicit compiler/source pins and does not admit a cold source contract.

The new build_hia_installed_release_ledger.py entry uses the same complete-source
cold admission as the other native component builders. It refuses before output
creation when the complete cold report is missing or differs, and checks the
original source, compiler, report, complete source map and image receipt before
publishing its manifest. It performs no runtime selection or lease operation.

After a fresh complete cold run of the final integrated source, build this owner
from that run's B3 image and run both retained qualification tools with the new
image digest. The helper qualification uses the retained prepared-subject bytes
as an explicit historical input, fresh local authority and a fresh journal.
Its business Worker execution and production-selection fields remain false.

The CI source job regenerates this HIA owner and runs the source/custody controls.
The CI native job builds it from the current complete cold report, executes the
real journal controls, and executes the captured-helper controls. Its artifacts
are retained even when a step fails. Recording compile stages in source tests
are explicitly non-executable and supply no native success evidence.

No default Worker route, executable selector, lease recovery rule or retirement
permission is changed. Unknown or cross-boot owners remain blocked. Rust/Python
effect adapters and the old production stack remain required until their actual
replacement paths pass their own qualifications.
