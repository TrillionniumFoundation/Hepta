# Rebuild the machine and Core backend after a private rollback

[The integrated source tree](https://github.com/TrillionniumFoundation/Hepta/commit/b348e7aa6a652750f05fb24b79fc38dbfb1e8586)
produced two inventories with all 128 images and 133 runtime manifests
byte-identical. The executable compiler in the selected release rebuilt
the second inventory. The [receipt](result.json) records the source tree,
replay driver hashes, package identities and comparisons.

| Products | Images | Manifests |
| --- | ---: | ---: |
| Existing candidate roles, including the BSWAP encoder | 54 | 54 |
| State, instructions, ELF object and execution observation | 23 | 25 |
| Core lowering, Core emitter and byte wrapper | 51 | 54 |
| Total | 128 | 133 |

The [builder](from_seed.sh) starts with the [candidate replay](../hia_native_candidates/README.md).
Its HIA compiler builds both manifest commands and 74 additional images.
The HIA digest command hashes each source, image and ABI document.
The two HIA manifest commands produce the 74 unit records and five ABI
tables. Each of the 79 requests also ran with a trailing byte and with
the other command. All 158 invalid inputs returned 2 with empty output.

[The combined run](run.sh) builds an [eight-member release](../hia_seed_release/README.md)
from the first compiler, selects the flat Agent, selects the executable
Agent and rolls back to the flat Agent. It verifies selection 3 immediately
before and after the second build. The host supplies the initial trusted
executable, file handling, process supervision and independent checks.
The release includes the MCP service. The replay leaves it offline and
uses a fresh private store. It makes no production changes.

A first disk trial stopped with an empty initial installation receipt
after the Agent rebuild. That trial established no release result. The
complete replay passed on an executable memory filesystem with the same
programs, checks and command deadlines. The [consumer run](consumers.sh)
used the first separately built inventory on the same tree. All 95
distinct tests in eight upstream modules passed in development mode.
The count overlaps the candidate suite. It cannot be added to the
171-test total. These runs do not qualify an entire host replacement.

## Reproduction

Supply absolute paths to a reviewed executable compiler (`SEED`), an
unused directory outside the source tree (`FRESH`), a separate unused
consumer directory (`TESTS`) and the offline Python environment with the
project, packaging and Z3 dependencies (`CHECK_PYTHON`). Use Linux x86-64.

```sh
set -eu
p=experiments/hia_seed_backend
bash "$p/run.sh" "$PWD" "$SEED" "$FRESH"
python3 -IB "$p/check.py" "$FRESH/first" --compare "$FRESH/second"
CHECK_PYTHON="$CHECK_PYTHON" bash "$p/consumers.sh" "$PWD" "$FRESH/first" "$TESTS"
```

The [independent inventory check](check.py) reads the original reference
tables, checks source, ABI and image bindings, and compares two separate
sets of files. It never executes their contents.
