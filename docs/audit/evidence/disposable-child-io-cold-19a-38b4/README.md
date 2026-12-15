# Completed 19a cold build: original evidence and independent source supplement

The original run **49458292500**, job **152248736788**, completed successfully against Hepta **19a1453e6b3c06feafd3def2b02bdb4302030d59**, tree **917cc7e4328d8b85398cc3a306a66d098f73ec8d**. It retained the original 180-second qualification budget, three-second cleanup budget and two workers. The cold report records 98.823593134 seconds, 11/11 cold predicates and 5049/5049 inner checks. The 38 completed phase reports and all six generation binaries were independently read in full; B1, B2 and B3 are identical 673413-byte images with SHA256 9f5b9d548974b60156912bc56a9660a62a87b8021f8be3db305ad99d0c0e9c3e.

This is a standalone cold-build result. It does not qualify a new Runtime/Hepta pair, the larger current-source composition, deployment or business execution. The earlier Runtime 70ff/dafd 180-second timeout remains a separate failed observation.

## Original ZIP and full readback

Artifact **16842349300** is the original 61,946,206-byte ZIP, SHA256 **b653676ebd21aa70c5473f40b3b084438d8f2c4fa00735018b6aade9b0753c30**; its Git blob identity is **5c1d865ef51db7f3a1233f8ad93f755eb5cc6559**. The readback covered all 2,002 present ZIP members, 275,128,543 expanded bytes, every CRC and every declared present file's size, mode, SHA256 and Git identity. The full inventory is preserved as readback/ZIP-INVENTORY.json.gz. The original producer manifest declares 2,004 files, of which 2,001 are present, plus the manifest itself.

The ZIP omitted exactly three source files below .github/workflows. These omissions remain recorded in the unchanged original archive and readback. The original uploader lacked include-hidden-files. No replacement source bytes were inserted into that ZIP.

The separate data-only observer a21a603398e30b20592837340940dfd01f6a4ded, run 49467358896 / job 152278979815, completed in 19.562069092 seconds. It downloaded the same exact original archive, verified all 2,002 ZIP member CRCs and published four ordered chunks under raw-zip. Every chunk was fetched back through the Git blob API and compared byte for byte. Concatenating the four parts recreates the exact original 61,946,206-byte ZIP and its SHA256/Git identity above. The single whole-ZIP Git object was not created; the four chunks are the published transport. The observer executed no native or repository product code and created no refs. Its complete source, result, terminal metadata and official log are included under raw-zip-transport. This publication adds data custody only; the original qualification and omitted three hidden files remain unchanged.

## Independent three-file supplement

supplement/recovered-source contains the exact three files fetched from the immutable 19a source, verified against both the original producer manifest and the complete 3,335-entry source map. The independent transport manifest and 11,180-byte source-supplement.tar.xz preserve their original identities. These are later recovered source bytes, not members of the original ZIP.

The source map and physical map were equal before and after the original cold build. The independent source-map Merkle reconstruction equals the stated 19a tree. The owner receipt confirms ordinary process completion and cleanup; its historical_descendant_inventory_complete=false field is retained without reinterpretation.

## Future uploader correction

future-upload-fix contains the original uploader and a one-line candidate adding include-hidden-files: true. That candidate has not been executed and was not pushed to the completed cold branch. The Runtime audited workflow already has this setting.

The original native result, stdout/stderr, owner/request, complete phase index, official job log, complete readback, original runner sources and fresh terminal metadata are retained here. Metadata obtained through normalized connector responses is named JOB-LIST.json and ARTIFACT-LIST.json. No cold execution was repeated to recover or publish this evidence.

## Independent public-chunk readback

A later local reader independently fetched all four published Git chunks and verified the full original ZIP hash, Git identity, all 2,002 member CRCs and the unchanged three omissions in 18.360587021001265 seconds. This readback used an in-memory ZIP buffer and executed no native code. An earlier local copy attempt stopped with ENOSPC after verifying two chunks; its original HOLD report and reader remain preserved under readback/public-git. The execution host was subsequently replaced, so the old disposable partial cache was absent. No native attempt was repeated for either data readback.
