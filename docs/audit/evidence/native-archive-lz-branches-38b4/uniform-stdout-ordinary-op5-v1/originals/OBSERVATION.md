# Narrow uniform-stdout ordinary op5 component: correctness pass, performance hold

The sole product observation completed six driver calls and 192 normal compiler calls. The complete 416,362,182 logical journal bytes were compared using the frozen relation: all fixed header, source, output and workspace bytes, all receipt words, every job request byte, and the explicitly defined PID, file descriptor, deadline and elapsed fields. The three candidate journals contain 2,496 complete 65,504-byte stdout chunks, each exactly 8,188 equal words. No installed entry was executed.

The outer observation took 23.388172794 seconds and the component phase took 22.880816409 seconds. The original shared owner remained 180 seconds with three seconds for cleanup; each target retained its original 20-second window. Cleanup completed with ECHILD. All 19 fixed inputs and all eight fixed sources retained their full bytes and recorded physical identity.

| Historical input node | Original driver seconds | Candidate driver seconds | Original journal bytes | Candidate journal bytes |
|---|---:|---:|---:|---:|
| 28 | 2.532810054 | 2.371225846 | 948270 | 830102 |
| 78 | 2.532933012 | 2.270815299 | 948507 | 830379 |
| 299 | 2.479886187 | 3.077535604 | 948233 | 830456 |

These are sequential component pairs. Two were faster and one slower. They do not establish statistical speedup or assign the difference to a particular component. The candidate remains HOLD, is not adopted into the default generator, and no additional sampling run was performed. Whole-cold qualification remains open.

A later pure-data reader fully replayed the frozen comparison, checked all original streams, modes, owner receipts and inputs, and preserved 110 files / 19,198,132 expanded bytes in ORIGINALS.zip. The replay does not count as another native execution or an independent implementation of the comparison. Original raw journal bytes naturally differ in the explicitly checked dynamic fields; raw old/new equality is not claimed.

The first readback session was lost when the tool runtime was replaced, leaving an empty readback001 directory and no recoverable terminal result. The next pure-data reader stopped after its first complete journal replay because JSON object keys were compared directly to in-memory integer chunk-mode keys. Its source, empty output directory and actual failure streams are retained. The final reader only converts verified integer mode keys 0..3 to JSON string keys, retains full key/value equality, and writes readback003. No product, original result, budget or comparator source changed.
