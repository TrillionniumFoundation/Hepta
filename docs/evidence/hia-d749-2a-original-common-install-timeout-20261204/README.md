# Original d749 / 2a public installation timeout

This evidence preserves the original AI395 job `1a240bda85b-e37d-9301`, its authoritative FAILED exit 1 outcome, and the complete original reports. The outer process did not time out. No business request was replayed and no original report or output directory was changed.

The first omitted public default build completed the original 60-phase cold qualification within its 180-second budget. The subsequent complete native distribution build, its ordinary release, installation, verification, installed-source rebuild, wheel construction, and 369-member readback passed. The actual package is 314,617,743 bytes with SHA-256 `e0e7c2bd9a73e5b78b5df3017f39cf5f53c46af7e96fef258334a9d3e4e51bd8`. This is not the earlier standalone `379b6828…` package.

The following public `ordinary-native-install` call retained its original 60-second limit and timed out after 60.051625940948725 seconds. Its original stdout and stderr are empty. Its 786-byte trace contains the release-set entry exec followed by termination. `default-result.json` retains the full TimeoutExpired traceback from the unmodified capture function. The reports remain HOLD, `cases` remains empty, and Worker, business MCP, lifecycle, and actual Rust MCP qualification were not reached.

`native-distribution-build.json` and `native-distribution.json` are complete original successful subreports. Their scope does not turn the failed outer campaign into a pass. In particular, `installed_members_verified` is the original integer 369. The complete raw reports, including physical timestamps, were decoded without JSON round-tripping and checked against the original full-file SHA-256 values. `READBACK.json` is a separately authored index of those bytes.

The next candidate investigates tracing overhead while retaining every execve/execveat observation, original installation budget, and cleanup condition. No repair or performance claim is made by this evidence commit.
