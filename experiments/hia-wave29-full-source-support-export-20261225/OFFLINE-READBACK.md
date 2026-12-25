# Independent offline complete source-support archive custody

Exact #2214 head `5bf68c67f18e3c4d28a0b62dac80f9a3485ba915` was cloned read-only. All 31 binary fragments were assembled in manifest order and independently hashed. The resulting 24,375,010-byte gzip archive SHA-256 is exactly `973424f53c3fd14963220395b26408cae9856cdaf2b1144125155587cf2bde1a`. The source support JSON has the original exact SHA-256 `4f6f5e6cc7a6d69255343180db9e3d28237695e2b4ecea5aab7e077c43432aa2`.

The independent offline diagnostic reads the archive without extraction or execution, checking all 5,520 source pins and the support JSON itself. All 5,521 regular files (107,612,438 bytes) also match their Git blob SHA-1 and tracked executable mode at the exact source/evidence commit; zero discrepancies. Two repeat diagnostic results are byte-identical, SHA-256 `a147c7e5750ccbf5e9319713c55790aa59907c8cc219f66fd231f8af41490065`. Initial support lookup failure is explicitly preserved in initial-refusal.json: the original archive root is `source/`, not an unprefixed root. The checker now explicitly requires that original root; neither archive nor pins were changed.

## Repeat the read-only check

```sh
python -B -m unittest -v test_audit_full_support_archive
python -B audit_full_support_archive.py FULL-SOURCE-SUPPORT.tar.gz.parts.json 973424f53c3fd14963220395b26408cae9856cdaf2b1144125155587cf2bde1a 4f6f5e6cc7a6d69255343180db9e3d28237695e2b4ecea5aab7e077c43432aa2
```

11 fixture tests passed (one positive, ten negative). This is an independent archive and portable source identity check, not the original source validator, native author/cold execution, formal proof, installation, admission, production release or replacement of the bounded pip sdist. Original source, archive and all gates remain unchanged.
