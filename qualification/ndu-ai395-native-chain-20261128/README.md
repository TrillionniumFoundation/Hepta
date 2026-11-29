# Matching current native cold, release, installation and rebuild

The unique AI395 campaign on production commit e671746ad7b0c8c40532bb2bf43c4d7538532e0f completed naturally. All 60 cold phases and 479,882 qualification nodes ran under the original 180-second deadline and 3-second cleanup limit. The inner qualification took 178.637349101 seconds. The eight post-bootstrap tools, ordinary release, depot install, depot verify, and installed-source rebuild then completed with status zero.

The 339-member package is 234,443,896 bytes. Ordinary release and installed-source rebuild both produced SHA256 0527d06797ebb65fdb4589297ee3996a59456f34a2e140d6af7146bc64c2bb67 and identical receipts. All 9,455 source files retained their initial bytes and modes. The complete 17 formal preparation changes are preserved explicitly; the native authority remains 1,488 files.

The original 14,788 physical files represent 7,110,648,916 bytes. The archive stores 752 distinct content blobs and refers to 9,168 fully verified Git blobs from the exact source tree. Every archive member and every referenced Git blob was independently read and verified on Mac after the AI395 capture. The archive includes every original command, receipt, trace, resource observation, source, generation, build output, package, and installed/rebuilt artifact in the captured roots. No prior failure is replaced: the Desktop deadline failure remains in the parent commit.

Run the portable reader from any checkout with the exact source objects available:

    python3 -I -B qualification/ndu-ai395-native-chain-20261128/verify_complete_chain.py --repository /absolute/repository --output /absolute/new-output

The reader checks all 16 parts, the complete archive, every member, both source snapshots, all referenced Git objects, actual three generation bytes, and both package identities. It requires a new output directory and does not execute products.

This establishes the matching native cold/release/install/rebuild scope. Whole Worker, public facade, strict Python wheel/PEP 517, and final legacy retirement remain separate gates. All delivery/retirement flags in publication.json remain false. Git normalizes artifact modes; original physical modes remain in the complete archive manifest.
