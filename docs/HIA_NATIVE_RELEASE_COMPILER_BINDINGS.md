# Current compiler bindings for the retained release DAGs

The line-scan compiler is already the compiler in the current source bootstrap.
The retained release recipes still expected the previous compiler and kits.
The first ordinary release therefore refused its actual 812,797-byte source
builder with exit 65. This source profile binds the existing fourteen recipes
to the compiler that they actually construct and use.

## Authority and generation

Run the normal data author from a clean source checkout:

```sh
python -B -m tools.hia_release_compiler_bindings --write
python -B -m tools.hia_release_compiler_bindings --check
python -B -m unittest -v tests.test_hia_release_compiler_bindings tests.test_hia_proof_source_domain
```

The author accepts only the registered source profile and exact original or
fully current recipe bytes. It derives compiler sites from capture, import,
selection, length and digest dependencies. It then reverses every allowed
change and requires the complete result to equal the original recipe SHA256.
It rejects partial old/current profiles, foreign product digests, changed
topology, missing bytes and trailing bytes.

The original 14,224 nodes, 28 publication roles, operations, handles and
dependencies remain present. The only typed argument changes are the kit body
extent and its footer offset. All other changes are guarded data literals.
There are no new paths in the 1,882-path native source authority.

`docs/HIA_NATIVE_RELEASE_COMPILER_BINDINGS.json` is deterministic author
metadata. Its qualification flags remain false. Historical build receipts
retain their original bytes and compiler identities. The existing proof source
test separately verifies its historical author against the full inverse and
the current projection against the checked-in recipe; its original kit bounds,
344 equalities and rejection cases remain tested.

`tools.hia_native_cold_prepare` checks this profile both before normal source
preparation and after recipe regeneration. The native source author workflow
admits exactly the fourteen changed recipe pins below, regenerates the native
contract and source manifest through the original producer, and preserves all
other contract metadata. Its original 14-source / 53-call preseed, 60 phases,
479,882 nodes, 180-second work budget and 3-second cleanup budget are unchanged.

## Actual construction, separate from release qualification

The current source builder was obtained from the original failed R12 release
and bound by complete bytes: 812,797 bytes,
`6cd7d54def674af26ba3ddbb70c5233ace45e1567b708f6ef32e24f9916b13e3`.
Two actual self-build generations reproduce that builder. The current
639,666-byte compiler is
`d6e24541d0c922f2de424ed400e8540971d2d76c187410b6dfcbcf6a9896c60c`.

The historical compiler and both kits were also freshly reconstructed from
their explicit historical source profile. Their complete expected bytes
matched their retained identities. The six historical generation/service
recipes then completed all 5,532 nodes and 141 original native calls with
every historical guard intact. This constructs a reference; it does not borrow
a historical cold or installation qualification.

Current construction identified ten further compiler-dependent guards: nine
in `generation_sidecar` and one in `generation_root`, which imports the same
sidecar. The affected values are the HIACOP01 compiler-wrapper frame, its
constructed flat function, the HIASCW03 sidecar frame, the constructed ELF
object and the final shared ELF. The three affected native construction outputs
were each independently executed twice and compared byte for byte. The
registered target, measurement, equality and publication relationships are
fixed in the source profile; expected literals cannot become construction
inputs or guard unrelated values.

After freezing those expected values, the six current recipes were executed
again without changing any expected value and without reusing native call
results: 141 actual calls, 5,532 nodes, 1,725 equalities and 15 products passed
in 44.339983600 seconds. The earlier first eight recipes had independently
completed 206 native calls, 8,692 nodes and 13 products. Together these are
component coverage of the fourteen registered recipes. They do not claim one
successful native release-owner run, a completed wheel, installation, matching
cold admission or deployment.

Every native component child retained 120 seconds of work, 3 seconds of cleanup,
2 GiB address space, 120 seconds of CPU, 64 MiB output file size, no core dump,
256 file descriptors, an empty PATH, and sealed executable/input custody.
The component observer used its original 1,800-second outer work bound.
The two earlier observer HOLD results remain unchanged: bundle ordering is not
whole-byte identity, and a final publication digest is a second guard of the
same target rather than a construction input. The earlier partial recipe
refusal at the old embedded-compiler hash also remains in the evidence.

## Current recipe pins

| Recipe | Nodes | Publications | SHA256 |
| --- | ---: | ---: | --- |
| `background_core` | 3135 | 2 | `1a721c91af49f2d628b378055652bf44a27412fedf060c3aeb96a79fff85658b` |
| `background_rank` | 936 | 2 | `4b8e4b5fb1d5d4e9e3dbf96838d4c86f7e5bc5393fb55caea5859899fe51fc5b` |
| `generation_frontend` | 755 | 1 | `6c96c5dad3b18d5aa1cb8688554608d4b40709fd36fb6b9cc7b81394f126bc7c` |
| `generation_prepare` | 768 | 1 | `5bc2af05a411c14ce52f4771dca17649360a8ce569adac129a8ef3ffa542e04a` |
| `generation_root` | 1867 | 1 | `5b664bde7835adb3fd40289cc3862302bb10b0786c4430334b0bac618659b6db` |
| `generation_sidecar` | 1250 | 1 | `eda0321d18a9f3b8bd2c5b61d8de9ad91d822913bd77304f71b226758d4a3d0f` |
| `llvm_budget` | 427 | 1 | `10c418b840e558aa229f5dd9313582d46fad7973bb480e56594966c77224f7de` |
| `llvm_engine` | 458 | 1 | `65732e5f8e041eeefeffeaad4dd9a42f16199c3ba0a9094a50077171f3b1e3d6` |
| `llvm_public` | 1650 | 1 | `a75957cd3c36c3c15f8bd46e2171ee60c4e1ee38ff2b96e0646b72944f17a69c` |
| `proof` | 935 | 4 | `9eddf27cd812b1ae0b7d30cf61fab6b6848df68307e62af1280226ab2d90586c` |
| `service_slot_lease` | 521 | 6 | `717fe8db5a971570ce16dcbd6cdcc44c19b223c66f67ff155f85e1e9f5a5d369` |
| `service_slot_lease_entry` | 371 | 5 | `babdd2fb9a603e9cae8f307728ab7f664448b58e2b20551b6d8a87596cf612fd` |
| `value` | 501 | 1 | `3528254d673369e97d4a96f90b394db52ee5fe1b24c60e8d04456b7bfbc264ff` |
| `value_extension` | 650 | 1 | `cde89439e699966c564216c62e1cc294f8deb94b19b3fc154ce7ac0c4dd84a4b` |

## Original component reports

| Scope | Bytes | SHA256 |
| --- | ---: | --- |
| Current compiler and kits, continued original construction | 50,996 | `44ecacf82a8bb205e07b20540cd116c272d201cf1f1e0bc589f3b3671d38a631` |
| Fresh historical compiler and kits | 51,312 | `d2d1ee721b2b61480c4aa2995e0ae7f414371e7a4a9961000ec9c146dc4f2764` |
| Six historical recipes, fixed original guards | 530,811 | `944957dc03dc64268ee02f0b60178f275c529567cd4f714ef5a1bb12d0523205` |
| Current construction of compiler-dependent artifacts | 571,684 | `a6719be3bea09956c0d42dfe34daedc5bdd85b01df49240eb0104bf4c382d16f` |
| Six current recipes, fixed guards and fresh native calls | 525,802 | `d7216690c96ef42eaab1333edb895b3ae191eb575ace62715920e8bdc16fae24` |

These records preserve all actual inputs, output identities and owned process
receipts. Normal source authoring, the original seven-stage derivation and
thirteen delivery files, a fresh complete cold replay, and the common installed
campaign remain separate required gates on the final common source tree.
