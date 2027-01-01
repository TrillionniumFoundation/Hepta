# Android device shell argument preservation

This is the external finite test APK consumer, bound to Core `0605017aae16820ec4dbb1a948b3d87914a5bd5f` and Runtime `121c17d79028c9194c6bb5a70f96c3ce2d3f5ccd`. It does not change either product source or claim Android Worker qualification.

The original device operation `1a2d0425103-17916-b83` failed when the remote shell interpreted the `|` characters in the `stat` format as pipelines. Its complete original archive, request inventory and hashes are retained in `COMPLETE_HANDOFF.json`. One acknowledged private staging-directory creation occurred; no APK installation or trial occurred.

`Device.shell` now passes one `shlex.join(args)` command to `adb shell`. All 50 other functions and methods remain unchanged. The original 900-second operation budget and 90-second cleanup reserve remain unchanged.

Nine actual inert shell boundary controls exercise empty arguments, spaces, quotes, pipes, dollars, newlines, argument order, the actual stat format and keyword delegation. The previous implementation failed eight; the corrected implementation passed all nine. All 69 existing metadata controls also passed under their original 180-second owner and 3-second cleanup allowance. Complete commands, stdout, stderr and original report bytes are in the handoff.

The corrected real device operation requires fresh explicit input binding and a new operation identity. The earlier failed operation is retained. No successful device A-to-B-to-exact-A result is claimed by this commit.
