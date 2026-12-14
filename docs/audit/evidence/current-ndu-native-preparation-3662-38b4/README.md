# Exact native preparation source freeze

Source commit: `25f28a4ee46cb2c2f0c8f0f374f9da37ffe8c18c`; tree: `f8e78bf259b21951b4170b65cdb85ddb35725dd2`; parent: `3662ec768295261dda7d55d970f80a5241248188`.

The original normal preparation ran eleven successful inner commands. Its outer observer remains FAILED because its output inventory omitted two legitimate generated files, `reference-core.json` and `cold_report_admit.hepta`. These original records are unmodified. No preparation command was repeated to obtain this source freeze.

An independent read-only custody job checked both full source snapshots, all 23 changed files, original owner requests, full streams and cleanup records, and built the exact source tree in its own Git object store. The frozen tree contains 11,227 files and 703,562,568 bytes. All 23 published generated files were read back in full and compared with the retained original bytes.

`SOURCE-BLOBS.json.gz` is a complete, lossless carrier for the 23 changed original files. `SOURCE_FREEZE.json` gives every path, mode, size, SHA256 and Git blob. The 4,336,271-byte original receipt ZIP is retained remotely and its complete checksum and 120-member index are bound by the original custody capsule; publication of that larger ZIP is pending in this evidence commit. The source carrier does not replace the full original receipt archive.

This commit is an evidence branch. The build source is the exact source commit above, without these added evidence files. Cold, post, delivery and whole Worker qualification remain open for that source.
