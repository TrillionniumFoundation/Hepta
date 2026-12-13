# Fixed failed-original reader, V8 v1

This offline reader accepts the bounded originals of one successful case from the already published read-only carrier fa5a2a672ad0bd199362d7374e02b0f48e9b5a9e. It does not call a network, extract ZIPs, import product code, run qualifications, change a source/ref or trigger CI. The two historical qualifications remain FAILURE.

## Fixed sources

The carrier is the four-file tree 7e1d2be27242bb3a9e1ee6a6d33959fc45fba138, sole parent 7974d68b031475285fd615c43073d1a16795dd50, branch audit/typed-native-original-failures-a6095. The method is 37,323 bytes / SHA256 1ae3e783959e2fe93b18b2fc2474c1b71bd5788d981387954276b3a31ab26960 / Git 693308a1aad62ff751de50f5556b75ab46644c14. Exact active method, workflow and both input texts are included in the bundle.

| Case | Original run / job | Original artifact | ZIP bytes / SHA256 |
| --- | --- | --- | --- |
| typed-native6 | 49056849391 / 150898896108 | 16657636733 | 74361203 / 52d0faf754eab31403bcd8fa040e8cc1f715c1d6c62f627de77ec0da91deeaff |
| keyword-matrix | 49055460721 / 150894309120 | 16657482490 | 66480815 / 70c28d05856d82a232a878d278278618445645f8b9c4893adb6176202206f919 |

## Exact input requirements

Verify every code/dependency byte identity in the manifest before evaluating the trusted verifier. Untrusted log/API/member text is parsed as data, never evaluated.

reader.read receives:

- case_id: typed-native6 or keyword-matrix.
- binding: finalized:true and exact actual carrier_commit/tree/run_id/job_id/run_attempt:1, input_sha256 and method_sha256. Finalization requires real original API and log observations, not a prediction.
- input, method, workflow: the exact complete reviewed active file texts, not reserialized JSON.
- carrier_run_api: full original response from https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/runs/RUN or /actions/runs/RUN/attempts/1.
- carrier_jobs_api: full original collection from /actions/runs/RUN/jobs, optionally ?per_page=100. Its total_count must equal the returned unique job array length. Only the two fixed job names are permitted. The current full collection may contain just the first observed job; no second job ID is invented.
- carrier_commit_api: full original response from /git/commits/fa5a2a672ad0bd199362d7374e02b0f48e9b5a9e.
- log: exact original complete selected carrier job log returned by fetch_workflow_job_logs, with isError:false, correct repository, actual job_id and operation.

Every RawRecord is {raw,bytes,sha256,git_blob,complete:true,isError:false}; API records add url, and log adds repository,job_id,operation. Sizes are UTF-8 bytes. Do not reserialize a selected API object or reconstruct frames and present it as an original log. A Transport closed tool error, an incomplete response or an orphan COMPLETE marker is rejected.

The discovered carrier run is 49074664990, attempt 1. Its first snapshot had read_native6 job 150955783855 queued; keyword job was unknown. Binding templates remain finalized:false and keyword job_id:null. Discovery is not readback acceptance.

## Acceptance is per case

The exact current case job must be completed/success, with unique successful reader and upload steps and valid final framed result/terminal records. The outer run may be completed/success, completed/failure due to the other case, or in_progress with conclusion:null while the other case is still running/not yet visible. The reader does not require overall success or overall completion. Queued/cancelled/unknown outer states are rejected by this version.

Both original historical run and job must independently be completed/failure. All original required step outcomes, including Source32/cold API success and Native6/collector failure, must equal their fixed policies. Those API step outcomes are not formal qualification receipts. No original FAIL, owned-before-deadline:false, partial stream or missing optional report is reclassified. The reader does not infer timeout or root cause.

## Original framing and bounds

Only HIA_ORIGINAL_BYTES_BEGIN/CHUNK/END and the two exact final labels are accepted. A single optional U+FEFF is allowed at the physical line start, then an optional existing GitHub timestamp. CR removal and timestamp/BOM stripping are parsing views; original log bytes remain untouched. A second BOM or malformed reserved-marker line is rejected.

Fixed raw members occur in their configured order; the five fixed original API files follow in lexical order. Chunks are canonical base64, exactly 3072 bytes except the last, with contiguous offsets. Header keys/order-independent values, BEGIN/END identity, full size/SHA256/true-NUL Git blob and independently recomputed returned-member CRC32 must agree. Empty originals have no chunks and remain distinct from absent originals. Only configured optional members may be absent; at least one nonempty diagnostic member is mandatory.

All raw members plus APIs together are at most 512 KiB. Protocol stdout is at most 1800 KiB with the carrier's 65536-byte final-publication reserve; full original carrier job log is limited to 3 MiB. Both result and terminal times must be finite, nonnegative and strictly below 180 seconds, terminal no earlier than result. Successful actual reader-step/job API is additionally required after final flush. No qualification time budget changes.

All five original API bodies are fully reconstructed. Their exact run/job/artifact/source values are joined to result fields and original step objects. HTTP observations must follow the exact API sequence, no retries, with raw-body length/SHA joins. The reported ZIP download must match the fixed original size/SHA and reviewed storage suffix, without forwarded Authorization or retained signed URL. No download occurs in this verifier.

## Explicit nonclaims

The carrier read and hashed the complete ZIP, but its ZIP and full central-directory bytes are not inline. This reader verifies only the reported ZIP identity against the original artifact API plus the selected directory/member descriptors. It returns:
- whole_original_ZIP_independently_rehashed:false
- central_directory_full_bytes_received:false
- hash_only_member_bytes_received:false
- terminal_result_file_digest_independently_checked:false
- qualification_pass:false, original_failure_reclassified:false, root_cause_inferred:false

Unselected member CRCs are not independently checked. The optional keyword qualification.json remains hash-only: no reader_copy/frame is allowed. Terminal result-file SHA has only syntax/size checks because the exact indent-formatted result file is not framed; the reader does not reconstruct it and pretend it was received.

Returned files is a Map of reader_path to {header,bytes:Uint8Array,offset}. Those bytes are authoritative. Original member JSON is never automatically parsed: partial JSON and empty failure streams survive. parseLosslessOriginalJSON is an optional derived view; unsafe integer tokens, including nanoseconds, become their exact decimal strings. Duplicate object keys are rejected for protocol/API views. Reserializing a derived view does not recreate the original.

## Versioned reuse and validation

Basis: reviewed Helper reader a9701359b29f579791e81b7441ef3dd49907c4c1, 17256 B / e1f4da3e2b0df37fd06c828545a2f1be54eee0e8310ae12a04cf15513a321d2c, bundle33cb56ee11e76a382995c352190c8ebf0a269e1e. Exact hash/base64/strict UTF-8/lossless JSON dependencies are included unchanged. integer, digest, stable, rawId, crc32 and fileIdentity function bodies were mechanically compared byte-identical. The two-case protocol loop, schemas, pins, API/HTTP/member joins, duplicate-key rejection and single-BOM allowance are explicit new adaptations, not represented as unchanged old code.

Only pure V8 synthetic controls were executed: final 115/115, comprising 9 scoped accepted fixtures and 106 rejected fixtures. They include both directions of overall-run failure with own success, overall in_progress with own success, first-job-only actual collection, raw unsafe ns/partial/empty data, binding/API mismatches, malformed/missing/duplicate/tampered frames, CRC/bounds/hash-only violations, false qualification promotion and late final samples.

The initial negative-control attempt stopped on a case-sensitive expected-message mismatch: the reviewed codec correctly rejected invalid base64 with BASE64_ALPHABET_OR_PADDING. Only the test's expected message changed, and that failure is retained. The 113-control prior pass and the subsequent per-case-live-run source/test delta are also retained. No actual carrier log, original ZIP/member, product qualification or device execution was read/run here. Actual readback remains pending.

## Invocation

const H = Function("return (" + deps.hash_factory.content + ")")()();
const codec = Function(deps.base64_factory.content)();
const utf8 = Function("return (" + deps.strict_utf8.content + ")")();
const lossless = Function("return (" + deps.lossless_json.content + ")")();
const factory = Function("return (" + readerSource + ")")();
const accepted = factory(H, codec, utf8, lossless).read(actualInputs);

Retain actualInputs, exact raw API/log records and original returned Uint8Arrays beside the acceptance result. Keep the original failures intact.
