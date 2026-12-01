# FileCapture public observations, version 3

## The corrected boundary

Version 3 keeps the owned-descriptor version 2 reference bodies, all 5,101
ordered inputs (the immutable 4,885-case prefix plus 216 owned-descriptor
faults), and every actual effect and cleanup observation. Its one explicit
contract revision separates the top-level `explicit_gc_collected` value
from the canonical public comparison.

That integer is the return value of the process-wide cyclic collector. It
counts unrelated interpreter, import, diagnostic, and traceback garbage as
well as objects associated with the call. It is not a count of the call's
live tokens or unclosed descriptors. The public observations still include
the complete `alive` values, deletion events and their order, exception
identity/context, descriptor and stream closures, all fault cutpoints, and
every other raw field. Unknown additional public fields are retained.

The exact version 2 oracle still executes the actual builtin `gc.collect()`
at its original source line. Version 3 does not add a collection, change its
threshold/debug/enabled configuration, clear a traceback, or change a
product object's lifetime to match a process-global garbage count.

## Earlier results remain earlier results

The old version 2 qualification has not been relabelled as passing:

- The version 8 HIA source in PR 998, workflow run 46660257964, artifact
  15504802519, reached 4,296 rows before its 1,800-second VM deadline. Its
  retained differences contained the same four top-level collector fields;
  the four original lanes had empty difference streams.
- The subsequent complete version 2 VM run executed all 5,101 cases and
  295,414 VM entries. Its four differences were
  `stable.explicit_gc.outer0` (1,660 to 22,222),
  `stable.explicit_gc_failure.outer1` (232 to 262),
  `capture.explicit_gc.outer0` (12,417 to 12,571), and
  `capture.explicit_gc_cleanup.outer1` (457 to 491).
  These raw observations and the version 2 failure are retained.
- An independent diagnostic on CPython 3.12.14 ran the same 124 original
  basis cases in fresh processes. Holding one unrelated list self-cycle
  until the first explicit collection changed only its collector count,
  from 201 to 202. All other fields were identical. This diagnostic is
  evidence about the observation boundary, not qualification on CPython
  3.14 or a replacement for the complete gate.

The three original version 2 oracle/observer/qualifier files, four frozen
reference definitions, basis fixture, and immutable legacy complete input
fixture have fixed byte pins in the version 3 reader. They remain unchanged.

## Evidence produced by one actual child

The version 3 observer directly calls the unchanged version 2
`observer.run()`. The complete version 2 report and all three exact streams
remain under `raw-v2/`, including the original collector integer, raw
tracebacks, raw differences, and actual version 2 return code. A complete
raw comparison returning 1 may produce a version 3 public PASS only when
the independently read differences are exclusively the declared telemetry.
An exception, incomplete stream, changed source, or invalid raw report
cannot be projected into a PASS.

At the version 3 lane root, `observations.jsonl` is the complete public
projection, `differences.jsonl` is its full comparison, and
`raw-tracebacks.jsonl` is an exact copy of the retained raw traceback
stream. `collector-witness.json` records the actual collector start/stop
events. The original test bodies can keep their complete-byte comparison
of the lane-root observation streams.

The collector witness appends one callback and removes only that exact
callback in `finally`. It identifies the original oracle's exact code
object and original collection source line. It never reads frame locals
or retains a frame, World, Token, or exception. All eight explicit cases
must produce one generation-2 start/stop pair in the frozen order.
The stop counters must sum to the raw collector integer. The builtin
collector identity/type and every other callback and GC configuration
remain unchanged. A skipped call, replaced collector, missing witness,
or changed count is refused.

The independent reader consumes every original/candidate raw row,
recomputes the raw version 2 differences, validates the witness, and
rederives every public row and public difference. Every retained stream is
bound by SHA-256 and byte length and is physically re-read. After all
iterators and all lanes finish, each outer reader re-reads the union of
the complete consumed artifact bindings, including earlier raw streams,
tracebacks, witnesses, reports, and the expected original. A later stream
or lane cannot silently invalidate an earlier one. Actual child
receipts bind the report used by the parent. The complete original
authority requires both raw originals and both public originals to match,
reconstructs the full input domain from the confirmed original basis, and
binds all four original child receipts. It never executes the candidate
to create its expected observations.

## Budgets and source custody

The existing 600-second original child, 1,800-second candidate child, and
3-second owned-process cleanup remain unchanged. A single actual child
contains the entire raw version 2 execution, collection witness, public
projection, and independent readback; no second candidate process or
additional candidate timeout is introduced. The original process-group
cleanup functions remain byte-equivalent in syntax.

The original three Source test method bodies and eight Native test method
bodies are retained. Their qualifier import selects version 3. A new
Source method runs the independent reader controls. The component build
input closure includes the version 3 observer, reader, qualifier, controls,
and this contract document.

The controls generate actual original evidence and reject missing raw
files, final-byte changes, self-re-signed count tampering, incorrect types,
missing/extra/reordered rows, witness omission/reordering, skipped actual
collection, and altered public fields. Real provider controls retain a
token, emit an extra event, or raise a different exception; the public
reader refuses each behavior change. These controls also verify that
other callbacks and all GC configuration survive unchanged. Physical
late-write controls change an earlier raw stream while the last iterator
finishes, and an earlier lane's witness while a later lane is read; the
terminal closure rejects both and accepts the original evidence only
after its exact bytes are restored.

A version 3 component result does not establish the native whole-stack
release, default installed distribution, or repository-finalization
gates. Those require their original independent evidence.
