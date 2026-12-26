# Independent review of the saved native qualification

The `repo_audit` reviewer inspected the frozen generator, HIA source, fixture
construction and qualification driver, then ran the standard-library-only
`audit_saved_evidence.py` against the retained original files. The audit did
not import the archived actor, optimizer or codec, load either shared library,
invoke a model/native service, or rerun the scientific experiment. Its first
execution passed; the private execution receipt records 0.165806268 seconds.

The original native qualification remains one run: exit 0, wrapper wall time
16.850672025 seconds, inner wall time 16.697487199 seconds and coordinator CPU
8.116009016 seconds. Five formal evaluation workload cases are separate from
the 40 owned calls; the latter is not the total amount of native work.

## Evidence checked

| Saved evidence | Independent check |
| --- | --- |
| Frozen source/protocol | All local/reference pins match; freeze predates the command start |
| Compiler source | All 324 Python files match SHA-256, size and Git blob identity at Hepta `4c1b7b8775acbbf4d68b36a42a313bb3a362e7a3` |
| Compilation and admission | Two native image hashes, proved Core/encoding receipts, successful fixed-workload evaluation and two isolated generation-1 adoptions |
| Owned calls | All 40 SQLite request/result records match the original input, output, artifact, generation and retained result |
| Optimizer | 32 calls: 17 accepted; 15 refusals preserve every `0xa5` output byte |
| Accepted parameters | Every accepted vector has only coordinate 101 editable; its F64 value equals the returned integer divided by `2^48` exactly |
| Source parameters | The native output equals the original scientific 1,272-byte vector, SHA-256 `095c187c6f67fa925c8d5c50a390e4efea905b27e1d8ca751fae011f0658a755` |
| Affine composition | All 1,744 input Q96 words decode to the saved F64 values exactly; all 48 Q192 scores agree with the saved exact scores and the direct integer affine identities |
| Decisions | Eight target actions and tie masks match both the saved exact and original F64 outputs |
| Ownership | One closed owner, two released leases, 40 completed calls, zero pending calls and zero active leases |
| SQLite integrity | `integrity_check` succeeds; the backup is opened `mode=ro&immutable=1` and remains byte-identical afterward |

The accepted source integer is `19129849214024`. Its exact envelope margin is
`164551862822961/2^53`; the native conservative joint lower bound is one Q53
unit lower. Every competing point has envelope upper bound at most
`164551862822939/2^53`, leaving a strict certified advantage of at least
`21/2^53`. The earlier scientific report records the actual joint margin,
which is stronger than this conservative native bound.

The frozen driver performs two completed-key replay attempts and asserts
that its owned-call count remains unchanged. Its passed terminal and final
40-row database support this check. Individual replay attempts were not
separately timestamped in the tool journal; the review does not claim such a
trace exists. The journal independently contains 28 completed formal tool
operations, each paired with its intent.

## Rechecking the private evidence

`INDEPENDENT_AUDIT.json` records raw input identities and all checked output
identities. The audit script requires the private original evidence bundle,
the frozen theoretical result and the older eight-state fixture. It is not a
new native qualification and does not generate missing scientific files.

```sh
python audit_saved_evidence.py \
  --example-root EXAMPLE_DIRECTORY \
  --evidence-root ORIGINAL_Q1_DIRECTORY \
  --log-root ORIGINAL_Q1_LOG_DIRECTORY \
  --compiler-root PINNED_HEPTA_CHECKOUT \
  --theory-root ORIGINAL_ETA1_MAXMARGIN_DIRECTORY \
  --old-fixture ORIGINAL_ETA1_NATIVE_FIXTURE_MANIFEST \
  --reference-root EXAMPLE_DIRECTORY/reference \
  --output NEW_AUDIT_JSON
```

The output must not already exist. This script reads original bytes; it does
not rewrite raw JSON, databases or parameters. Original SQLite, native images
and host logs remain in the private evidence package.

## Limits

The finite qualification does not establish a whole-language/compiler
soundness theorem. The native kernel relies on the host's source-bound
envelope, error bound, radius and fixed eight-state features. Q96 admission
is exact transport for the accepted inputs, not a general-purpose approximate
quantizer. The final 32 bytes of the affine output are scratch; all 200
semantic bytes are checked separately from the full 232-byte output hash.

No new NDU gain, population result, full 159-parameter optimization,
production adoption, independent random source or complete native WSP
controller is established. The source policy decisions and previously
selected minimum-disturbance candidate remain unchanged.
