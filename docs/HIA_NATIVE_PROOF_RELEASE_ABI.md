# Native proof release from current source

This checkpoint qualifies three independently executable HIA proof products and
their source-only native construction. It does not qualify the enclosing BG
installation, a complete cold build, or the final release owner execution.

| Product | HIA algorithm leaves | Native executable bytes | SHA-256 |
| --- | ---: | ---: | --- |
| hia-native-scalar-proof | 9 | 3481995 | 70723c58b11223654bfa000a31ad07c1688014e00e479148cb38bd221ee18a09 |
| hia-native-call-proof | 10 | 3267251 | a5440cfbc97727141c044f717626ff2f69b0b0a5e4435acee4809d34ba76c123 |
| hia-rank-public-proof.bin | 53 | 16146940 | 558c78e5578bc3b1be00a3591dc6b3f5988338e679d0593a496af9ce73a1f6b0 |

The public product contains 14 direct algorithm leaves, the 20-leaf normalizer,
the nine-leaf scalar product, and the ten-leaf call product. The qualification
records the exact byte offset, extent, and digest of every physical leaf. A
compiled HIA catalog counts as an algorithm leaf; no capsule renaming is used
to reduce the count. Every leaf fits the original 4 MiB limit and every product
fits the original 16 MiB / 64-leaf limits.

## Retained native recipe

`examples/hia_bootstrap/release_stage_proof.hiastd` imports exactly:

- `hia-source-build` and `selfhost.image.bin` from bootstrap;
- `hia-nominal-constructor` from the existing constructor stage.

The recipe captures the declared HIA sources, compiles each twice, checks source
and flat-image digests, constructs two native filter kits and four native packer
filters, constructs the scalar and call products, and then constructs the public
facade. It checks each final digest before publication. It publishes the three
executables above and `hia-native-proof-build.json`, which is the exact retained
qualification declaration. No old proof executable is a source input.

The normalizer was rebuilt from the current ROOT source with 25 double-compiled
construction modules, three native fixed transport templates, native embedding,
and the native ELF linker. Its 20 runtime leaves were located in the actual
5980873-byte executable. The result is the existing
84619bd15d8408f52c04519af11664cc4fa52cac352e7ad6680b6d50429123c6
normalizer. The original constructor HIASTD recipe was regenerated identically.
The proof stage imports that single upstream product.

The author `tools/generate_hia_proof_native_release.py` only writes HIASTD data.
Its `registration(...)` function returns source-table rows for the root's
single registration step. It does not edit the shared stage table, the source
authority, or the cold-file inventory. The actual HIASTD release owner execution
remains part of the final whole-cold release gate.

## Original behavior qualification

All 20 original scalar, call, and public-facade qualification groups were rerun
against these current-source products or their exact current compiled component
inputs. All original assertions, input domains, and timeouts were retained.
This includes the original syscall-failure, signal termination, diagnostic,
receipt, error-order, absolute-deadline, typed-input, and bounded-unroll domains.
The public typed group has 130 cases; the normalization group has 337; the
receipt group has 185; the signal group has all nine original cases; the
concentrated bounded case retains 53749 parameters. Complete reports, logs,
script identities, and component input identities are bound in
`docs/HIA_BACKGROUND_NATIVE_PROOF_QUALIFICATION.json`.

Missing historical fixture files were restored only inside the new private QA
directory from their exact original producers. The original repository oracle
was recovered from commit ab81b6fba9fc1025160249d19d2e76a78f151d94 after proving
the relevant Python source matches the original qualified revision and current
ROOT. Primitive normalization samples, the 8 MiB invalid diagnostic input, and
the 8 MiB valid signal input match their historical exact SHA-256 values. Both
the raw input and its canonical form are recorded separately. The initial
preflight failures and the incorrect raw-versus-canonical restoration assertion
are retained; no old report was relabeled as a current execution.

## Final integration boundary

The current-source public proof digest must replace the historical 744900be
development product in the final fixed proof catalog. The scalar proof digest
must likewise be rebound in the sole Runtime/global resource catalog. Those
parent bindings require their own actual construction and behavior gates.

The existing runtime stage already publishes the identical four-leaf
`hia-ndu-evaluator`; BG must import that product. The integer threshold data is
retained under
`source/examples/hia_bootstrap/background_optimizer_integer_threshold.hiadat`
with its existing 10100891-byte / 735f15939ea8fbf91283013a1719773d01018683e1fdb417c3f18ce22f2f1706
identity. It is not a second proof executable or an algorithm leaf.
