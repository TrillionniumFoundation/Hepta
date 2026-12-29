# Choose a large process startup explicitly and canonicalize Core in HIA

The [standalone compiler](README.md) normally sizes a small input
according to the shape of the *source being compiled*. The reader
itself fits in a small program, but it must process large programs.
A small executable startup prevents that use. This build adds one HIA
entry in front of the wide compiler. Instead of inferring the startup
from the source, [full_profile](full.hia.inc) sets the existing large
selector and calls the same HIA dispatch. It retains native frontend
checks. Its interface is unprefixed assembly or primitive Core.
Special command envelopes still use the ordinary entry.

The explicit tool has 952 functions. Compiling the original 126-function
bootstrap and 38-function reader without padding now produces the
pinned large-startup binaries. The explicit tool assembles itself to
identical bytes. The capacity is part of observable program behavior.
An optimizer may not freely change it.

## Reproduce

Use a fresh T on Linux x86-64. S is the output from `build.sh`.
The profile requires neither a previous canonicalizer installation nor
a previously generated Core file.

```bash
set -euo pipefail
D="$PWD/examples/hia_selfhost_capacity/standalone"
env -i /bin/bash "$D/profile.sh" "$PWD" "$S" "$T/profile" >"$T/profile.log"
cmp "$D/profile.log" "$T/profile.log"
```

* [profile.sh](profile.sh) starts with the second wide subject and
  constructs the explicit tool. It compares that tool's output for
  two helpers to an independent assembly using the bootstrap seed.
* [The HIA adapter](canonical.hia.inc) supplies storage and limits to
  the project's [JSON canonicalizer](../../hia_bootstrap/json_canonical.hepta).
  The 16 MiB temporary buffer holds keys and canonical output. The
  67,108,928-byte arena covers 56 bytes per node for 1,048,576 nodes,
  up to 8 MiB of wire bytes and 64 bytes of metadata. The depth limit
  is 64. Ordering the JSON is a representation operation. It cannot
  validate the meaning of the code.
* The HIA reader emits compact field-ordered JSON for both programs.
  The canonicalizer produces sorted JSON. A second canonicalization
  gives the same bytes. Both sorted inputs assemble into the pinned
  ordinary and wide products. See [the two-host log](profile.log)
  and the [independent frontend checks](FULL_SELF_CHECK.md).

The latter comparison ran in an isolated research instance with six
increased counters. The default hosted budgets still reject these
large inputs. Neither the proof scope nor the public configuration
changes.
