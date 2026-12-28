# Native construction of six single-image filters

The six independent builders accept a paired `--source-builder-manifest` and
`--source-builder-manifest-sha256` selection. Each requires a matching cold report,
the qualified compiler and the reviewed v3 builder with both HIA helper families.
The original invocation, API return paths, installed filenames and runtime authorization
remain unchanged. The Core admission wrapper also retains its own source identity gate.

| Builder suffix | Native executable | Sealed children |
| --- | --- | ---: |
| agent_slice | hia-agent-slice | 29 |
| elf_linker | hia-elf-link | 29 |
| agent_snapshot_json | hia-snapshot-json | 23 |
| core_admission_cli | hia-verify-core | 23 |
| core_workspace_facts | hia-workspace-json | 23 |
| core_workspace_json_cli | hia-workspace-json | 23 |

The two workspace commands require separate directories. The facts filter conveys
no admission authority. The workspace linker output still requires general Core verification.
The HIA helper checks the role's packer header and exact kernel extent. The host
checks the admitted source, application digest, frame, packer command and final ELF
independently. Six substitutions between those workspace roles were refused. Identical
ELF filenames and frame magic never supply an identity.

## Reproduction

Run from a complete Linux x86-64 checkout with an executable private temporary directory,
strace and the ordinary project test prerequisites. Point `SEED` at the reviewed M3
compiler whose digest is checked in `run.sh`. Set `CHECK_PYTHON` to the offline test
interpreter. Run `bash experiments/hia_native_filters/run.sh` and retain the displayed
temporary directory for original diagnostics. The reproduction script runs the same
stages sequentially. The recorded run overlapped independent stages in separate output
directories. A stale observer reference in the initial consumer harness raised NameError
before tests started. After removing the reference the unchanged product passed all 61
consumer tests. The failed harness log was retained in the private workspace.

The predecessor product tree was `30cbe387ac31ca3362d2491020569963952e32c8`.
The 13-file product increment yielded `22b74d4be061bd1227ed7e6ea266ae6ca7e424b5`
before these experiments. `products.sha256` identifies those files separately from
test observations. `original.json` records the predecessor's six classic products
and independently compiled packer command identities. The fresh same-tree cold run
passed 11 checks in 66.739 seconds under the unchanged 180-second qualification deadline.

The observed API run checks all 150 subprocess starts against executable digests,
kernel seals, arguments, empty PATH, input and output bytes and original 20-second
command deadlines. It disables hosted compilation, packing and candidate-manifest
rendering. The default, selected CLI and observed API builds agree on kernel, manifest,
flat packer, frame and executable bytes. The six selected products were invoked 77 times
directly or under tracing. The 164 unique tests include 74 source and regression tests,
61 consumer tests and 29 kernel tests. Separate evidence covers 121 direct HIA helper
cases and 78 refusals including failed publication rollback, competing links and
diagnostic preservation. Report pins vary with the independent cold report.

The host still controls source admission, compiler selection, filesystem custody,
independent byte checks, diagnostics and publication. This increment grants no
production activation or native-only installation and changes no service.
