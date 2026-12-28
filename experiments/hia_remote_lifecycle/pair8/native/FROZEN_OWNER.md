# Binding a private Pair8 observation to fresh Worker reviews

This experiment requires the private [frozen baseline originals](FROZEN.md). Use the exact ordinary Worker installation from Hepta `ad61c55263e033cf19234b91b07d6ec60f0ba11a`, Runtime `7daf7537daf43a665a7b8adf385149bbddc22c8c`, Python 3.12, Z3 4.15.4 and Linux x86-64 with 4 KiB pages and pidfds. Run from the trusted source tree containing this experiment. A different Worker installation must stop the trial. The original private directory is read only.

## Scope of the existing owners

| Owner | Constraint on this pair |
| --- | --- |
| Ordinary static v9 validation | Proves one supplied ELF. Its profile grants no evaluation, adoption or execution authority. |
| Installed scalar-call execution | Requires a two-to-four-function scalar DAG. Both Core snapshots here have one function. |
| Installed selfhost scalar shared and leaf execution | Require their selected selfhost producer, delivery receipts and finite u8 ABI. These images use two u32 parameters and an ordinary or specialist producer. |
| Pair8 Worker review and specialist build | The first reviews an uploaded package. The private build service blocks evaluation and slot operations. |
| Approved local observation | Tests these two exact images in a disposable process under a trusted administrator. No production execution owner is selected. |

The qualifier uses the existing one-request `hepta.hia_agent_worker` twice for uploads and twice for successful static package reviews. A fifth Worker invocation must reject a different key with a valid request digest. No catalog, service, release predicate, Worker switch or installed runner mode changes.

## Run

The first command checks the private record and exercises static controls. It never loads a test image. The second command requires separate local approval to run the two fixed test images. Keep the output outside the original private directory.

```sh
python -IB test_qualify_frozen_owner.py --directory "$OUT" \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"

python -IB qualify_frozen_owner.py --qualify-frozen-worker-test --directory "$OUT" \
  --report-sha256 "$REPORT_SHA" --runtime-sha256 "$BINARY_SHA"
```

Each trial creates a fresh private Worker store. The first upload key commits to a fresh local nonce, caller process and user, pinned sources, full private inventory digest, both ELF subjects and receipt pins. The Worker checks its own completed upload against the exact package. The local test child checks its parent, rereads the original SSH record, independently regenerates the proofs and consumes the same read-only Worker upload before and after the mapped calls. It runs the existing Agent child setup with parent-death termination, a 512 MiB address-space limit, a 60-second CPU limit, no core dumps and a retained read-only descriptor to its own memory. The test has its own limits and consumes no Worker execution budget.

The parent observes process exit through a pidfd, reaps its own child and checks the complete response including both mapped pages. The final Worker upload key commits to that response, child identity and successful exit. The Worker rechecks the same package under this distinct key. Only after both static reviews and a final unchanged original inventory does the qualifier accept cleanup. No callable handle survives the child. The two review digests change with each fresh run. Compare the static subjects and observations across runs.

The local nonce and private pipes correlate a test parent and child. They cannot authenticate a remote Runtime principal. The Worker verifies package identity and journal ownership. The qualifier checks the mapping observations and child exit. These static Worker responses do not attest that the Worker executed an image or independently interpreted the test outcome. Historical reports grant no authority. The production loaded-byte, adoption and future-call obligations remain open.
