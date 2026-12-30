# Cold bootstrap and native controller replay at four Hepta revisions

Four fresh source checkouts ran on the same Linux x86-64 machine. All used
the original 180-second cold limit. No previous native image was supplied
to the source export. Each new B3 image was admitted against its own
cold report. The executable compiler derived from it had SHA-256
`763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60`.

| Retained summary | Cold checks | Time | Controller package |
| --- | ---: | ---: | ---: |
| [5f54fe9](first.json) | 11/11 | 63.582 s | 7,040,461 bytes |
| [780d89b](second.json) | 11/11 | 63.384 s | 7,040,461 bytes |
| [ed420bc](third.json) | 11/11 | 65.222 s | 7,040,461 bytes |
| [b02a624](fourth.json) | 11/11 | 66.149 s | 7,040,461 bytes |

The original B1, B2 and B3 images matched. A changed source produced a
different first image, then two matching successors. Each independent
[combined build](../hia_direct_controller/README.md) started from the
derived seed. The process census counted 1,096 HIA execution attempts
and 3,199 shell and file utility attempts per build. The traced interval
contained no Python, host assembler, compiler, linker or connect call.
Python and a system linker participate in the earlier cold bootstrap.
The tools that observe and test the result also use Python.

Each build reproduced the selected service, rolled back a second release
and regenerated a 20-file controller. The service observer, 362 schema
cases, 58 stateful cases and 681 stdio calls passed. The separate original
installer recorded 87 executions, with 36 additional rejection cases.
The package hash in all four receipts agrees with the previously recorded
controller. No deployment or external Worker call is covered here.

A constrained development container had previously exceeded the cold
deadline. With an independently admitted seed it rebuilt the package
but did not allow the original process tracing. The four results here
come from fresh checkouts on a host that permitted the original tests.
The unsuccessful run remains a failure on that environment.

## Reproduction

Use the revision recorded in each summary. Create WORK as a new private
directory on an executable filesystem, with a clean checkout under
WORK/source. The following prepares the compiler for the original
[controller replay](../hia_direct_controller/README.md#replay).

~~~sh
set -eu
umask 077
export TMPDIR="$WORK"
cd "$WORK/source"
python3 -B tools/replay_hia_selfhost_cold.py --output "$WORK/cold.json"
python3 -B - "$WORK" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys
from tools import qualify_hia_selfhost as q
from tools.build_hia_json_preflight import admit_cold_build
root = Path(sys.argv[1])
image = root / 'cold.cold/qualification.evidence/B3.image.bin'
admit_cold_build(image.read_bytes(), (root / 'cold.json').read_bytes())
out = root / 'seed'
out.mkdir(mode=0o700)
seed, _ = q.compile_stage(out, 'compiler-exec', image,
    q.profile_source(q.SOURCE.read_bytes(), 'selfhost_exec'), output_extension='.exe')
if sha256(seed.read_bytes()).hexdigest() != '763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60':
    raise ValueError('seed identity')
PY
SEED="$WORK/seed/compiler-exec.exe"
~~~

Reuse this WORK directory when following the linked replay from the
source root. Include its trace, installation and rejection checks.
Keep raw process logs private. The summaries retain selected cold report
fields, the trace observer output and the original installer receipt.

From a checkout with these summaries, run
`python3 -IB experiments/hia_release_replay/check.py` to compare their
stable fields to the independent controller inventory and retained
test transcripts. It checks summary consistency only. Recreating the
process observations requires the original commands and machines with
the requisite trace support.
