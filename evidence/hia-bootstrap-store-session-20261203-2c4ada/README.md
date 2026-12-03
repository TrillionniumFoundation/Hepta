# Native Worker bootstrap Store session — original evidence

Source candidate: [11c9ddb3cb57cc339a2252a766077cb2efcd8618](https://github.com/TrillionniumFoundation/Hepta/commit/11c9ddb3cb57cc339a2252a766077cb2efcd8618), tree `c9cbf502cec10483409ce6d8a6c27c5b7919a879`, sole parent `f514e5c4853e053d7de3ff363dff80f39d0a05b8`. Source PR: [#1126](https://github.com/TrillionniumFoundation/Hepta/pull/1126). This evidence branch is separate from the production source candidate.

## Scope

The candidate reuses one bootstrap-owned native Store for 27 document custody operations. Each native BEGIN still reopens and authenticates the current namespace, WAL and anchor. The four Store modules remain authenticated and sealed. The borrowed carrier checks sequence, generation, complete root/pipe identity, pending bytes and cleanup ownership. Every full Worker call authenticates all 168 role images.

This is component evidence. Normal source authoring, the seven-stage source-derived delivery, complete installation, the 600000 ms MCP context and 180+3 seconds cold gate are not qualified by these results. The source report keeps those qualifications false.

## Actual original controls

| Component | Actual result |
|---|---|
| Policy controls | 17 methods pass, including the six original private-root methods |
| Normal native construction | Exact old carrier reproduction, original B3 returned unchanged, then both new carriers normally built |
| Full entry | Old capsule/entry exactly reproduced; normal new capsule binds only the two changed carriers among 168 roles |
| Complete first Worker | Native exit 0 and `response.status=completed`, 1616 bytes, 25.819007560 seconds under 120+3 |
| Independent first-result reader | Original 22 refusal controls; all 364 installed files, 69 state files and 26 manifest references read back |
| Legacy/shared custody | 27 old + 27 shared calls and readiness, 55 native commands; all original receipts byte-identical |
| Refusal/recovery | 24 cases / 73 native commands; malformed controls, partial seals, pipe/root mismatch, pending bytes, wrong sequence/generation, overflow, Store death, and changed WAL/anchor/namespace |
| Parent failure cleanup | Intentionally old Discovery with new bootstrap refuses; actual parent reaps its Store, Worker exit 4 and no stdout |

The first actual sequence-accounting failure, wrong carrier stdout ABI, failed read-only anchor fault injection and all observer errors are preserved in their original reports and archive. An original HOLD is never edited into PASS.

## Fixed-order full Worker comparison

The complete original order is A, B, B, A. Four distinct copies of the same 69-file completed namespace were used. All four calls returned the same complete 1616 bytes and obeyed the original 120 seconds work + 3 seconds cleanup.

| Slot | Arm | Work seconds | Cleanup seconds |
|---:|---|---:|---:|
| 1 | Original A | 27.779580716975033 | 0.0016394840204156935 |
| 2 | Candidate B | 19.22084070596611 | 0.0017425870173610747 |
| 3 | Candidate B | 17.24376935098553 | 0.0017283399938605726 |
| 4 | Original A | 27.380175389000215 | 0.0017196740373037755 |

A mean: **27.579878052987624 s**. B mean: **18.23230502847582 s**. The mean reduction is **33.89272790312144% in these two samples per arm**.

This was an interrupted fixed-order comparison. The original v1 preflight failed before any native call because its observer compared the capsule filename/digest entry field to the full capsule bytes. Corrected v2 completed slots 1 and 2, then its second exclusive-create checkpoint write failed. Both successful samples and that original HOLD remain intact. The separately preregistered v3 observer ran only the unfinished B/A slots; no sample was replaced or repeated. The pause from the original HOLD report to slot 3 was **317.799886309 s**. Total native work was **91.62436616292689 s**; original job creation through final observation was **413.6282692871094 s**, including the interruption. The original aggregate owner remains HOLD.

Baseline authority is 168 roles / 79,056,748 bytes. Candidate authority is 168 roles / 79,159,794 bytes because the two carriers are larger. The other 166 role images are identical. No role authentication was removed.

Preregistrations: `99726300226b5c00a14ba615f19906f2c8bd40d8`, corrected preflight `181e8f3b6dc6a30d671fd7204d235232c068344f`, and continuation `e8ad5abb77a5b0fec4f395373995703877b66202`. Actual continuation job: `1a23d4ef5a5-e37d-6536`; independent zero-native readback: `1a23d50d5f5-e37d-654c`.

## Complete originals and publication

The original ROG archive contains **7,014 nodes, 6,480 regular files, 1,027,248,044 bytes of file content**, all eight exact source deltas and selected records from 19 named durable jobs. The unchanged complete Git source clone is referenced by its base and exact delta, not duplicated.

- Original compressed archive: 188,275,123 bytes / SHA256 `807102a93f6bcf871a2b2d28a2b204aecfa1ee8585c7fbacf6de919ea753cb65`.
- Original decoded tar: 1,035,960,320 bytes / SHA256 `04b7a4ed2a050ea7baf57420fe99cfa7c248c13676625c7b0ac73e574bd1e4da`.
- Complete original index: 3,924,025 bytes / SHA256 `e72a1ada329d05b86db10141d3ed88b0a963083751af481aa29f4259e3e84a30`.

ROG producer job `1a23d55e32a-e37d-657e` checked every member, complete decompression, original tar digest, and physical source identities before/after. Mac independent job `1a23d5ab283-e37d-65a4` copied and rechecked all originals, then deduplicated identical file contents into 1,176 objects. It **actually reconstructed the complete original tar with the exact original SHA256** and independently read every member of the resulting object package. Negative-fixture symlinks are recorded as metadata and never followed.

The portable object package is 71,908,654 bytes / SHA256 `1c63e35ecab1bb1488dab45a3096e1c601fa6802afe4785f380c92420ad17377`, split into 23 parts. It contains the complete original index and producer report plus all unique content; no original file bytes were discarded. See [FILES.json](FILES.json) for exact part and report pins. [PUBLICATION-STATUS.json](PUBLICATION-STATUS.json) explicitly distinguishes partial publication from completion.

The original compressed copy remains independently preserved on ROG and Mac under the task-owned `hia-bootstrap-store-session-evidence-20261203-2c4ada-v1` directories. Mac cannot independently confirm Linux stat identities; its report retains that limitation explicitly.

All files under `task/` are complete unedited original REPORT.json files. Raw inputs, outputs, receipts, traces, state, observers and job records are in the lossless object package. No code from the archive was executed during its independent readback.
