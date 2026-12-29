# Checked CLI compatibility and compiler restoration

Run after the [text bootstrap](CHECKED_CLI.md), retaining its NEW
directory. Use ROOT at `a3b05d17d91020620cb13b0b07c62a414d56752e`,
WORD for this directory, Python 3.12 with Z3 4.15.4 on Linux x86-64,
and QEMU AArch64 Linux user mode 10.2.1. Leave Hepta selection
variables unset.

```sh
python3 -IB "$WORD/checked_cli_corpus.py" --hepta "$ROOT" --checked "$NEW" >checked_cli_corpus.json
cmp checked_cli_corpus.json "$WORD/checked_cli_corpus.json"
```

The [driver](checked_cli_corpus.py) pins its compiler inputs and checks
the earlier [subjects](../hia_a64_cli/subjects.json) and
[scheduled tasks](../hia_a64_cli/tasks.json). It checks the source and
Core digests before rebuilding each of the 74 subjects. The one echo
fixture comes from the frozen authoring literal via the earlier HIA
Builder. The other subjects use retained source bytes and the specified
one-line edit. This separate Python replay does not take part in the
text bootstrap.

## Two changes of compiler state

The test runs the historical five-build sequence and repeats it for
the checked compiler. Each sequence starts with the checked k3 and
changes one constant in the compiler source. It builds the edited
source three times using each result as the next compiler. Then it
builds the original source twice. The second and third edited images
agree. The first restoration product still carries code made by the
edited emitter. The second restores the original image byte for byte.

| Compiler under test | Different images in five builds | Changed transfers in each matched comparison |
| --- | ---: | ---: |
| Earlier CLI | 4 | 1,110 |
| Checked CLI | 4 | 1,114 |

For the same input source, all changed instruction words must be the
specified move of the call result. The checker decodes ORR X9, XZR, X0
and ADD X9, X0, #0. Assuming the ordinary AArch64 instruction semantics,
Z3 finds no 64-bit X0 that changes X9. Changing the immediate to 1 must
yield a counterexample. These local checks do not cover all instruction
semantics or prove the compiler correct.

## Compatibility results

Every AArch64 result is compared with the output of an x86-64 compiler
using the corresponding transfer encoding. All 74 earlier products
must also match the complete recorded ELF and machine body. The five
historical edit and restoration builds are included in those 74. The
other 69 subjects use the freshly restored checked compiler. The new
five-build compiler sequence is additional.

| Historical materials checked | Count | Total bytes |
| --- | ---: | ---: |
| Source inputs, including repeated builds | 74 | 10,077,875 |
| Machine bodies | 74 | 11,145,200 |
| Complete AArch64 executables | 74 | 14,221,312 |
| Source partition results | 62 | 200,888 |

The [result](checked_cli_corpus.json) records trace
`3ec8afcad62e5a3fe26962300df9648f81562d64043f60047e2676b54ca5797d`
for the builds and
`5a4c37512bdb872aad9d6d9156094227819e35f2347cd8d7331d47d2bfd72bb0`
for the partition outputs. Each trace hashes the ordered ASCII lines
of label, input SHA-256, decimal output size and output SHA-256,
separated by single spaces and terminated with LF.

The source partitioner runs on both architectures over 62 retained
role sources. Only fixed compiler and partition executables run.
The 62 service images are compared as files. There is no service
execution, production selection, network operation or new physical
device observation.
