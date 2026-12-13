# Runtime 119f original complete official CI

Original run: https://github.com/TrillionniumFoundation/hepta-runtime/actions/runs/49111542192 (attempt 1, completed success at 2026-12-13 15:17:01 UTC).

The archive contains both complete original UTF-8 job logs. The root reviewer read the actual checkout identity, test summaries, release and terminal steps, then verified every archive member's bytes, SHA256 and CRC.

| Job | Actual checkout | all-features | no-default |
| --- | --- | --- | --- |
| 151072237094, exact head | 119f8f8ee173f1142f689e028a717f79f25ab121 | 2,781 passed, 46 original skipped | 2,736 passed, 34 original skipped |
| 151072237308, prospective merge | 21099b0de22d51205f698b3b35edb93e67fb4010 | 2,781 passed, 46 original skipped | 2,736 passed, 34 original skipped |

The prospective merge tree is exactly the source tree, `38effbc7aad12a68dc3f91df46e3b6e08ff20cab`. Both jobs completed all original steps, including release build, JavaScript cancellation/recovery and stderr backpressure checks. No manual retry or cancellation was requested.

The separate audited integration run 49111542185 failed at its original six-owner ARM 60,000 ms context. Its HOLD and original evidence remain preserved. This full Rust success does not override that failure and does not qualify the later 69d observer-order repair.

Files: [original-job-logs.zip](original-job-logs.zip), [ROOT_READBACK.json](ROOT_READBACK.json).

Archive: 508,411 bytes, SHA256 `0393a81c22c85872b99c0f793fc94c0ba98c54e09e1c0956cefd13238d6fb4da`. ZIP creation is a lossless evidence packaging step and executes no new qualification.
