# Preserve original complete source checks while reducing POSIX metadata overhead

On the actual #1731 complete 4,389-member source inventory, the retained
metadata-only change uses ordinary `os.stat` on the same POSIX source names,
instead of joining a new `Path` for every metadata entry. File content hashing
is byte-for-byte the original implementation (`Path.read_bytes` once per
member), the original inventory walker, metadata tuple, symlink semantics,
independent before/after checks, original contract read and all gates remain.
Non-POSIX uses the original `Path.stat` handling. No cache or source
qualification authority is introduced.

Actual final candidate method versus the original metadata method on the
same current source tree: 16 alternating paired full-member scans, every
metadata tuple and full source digest map exactly equal; every pair faster,
median wall ratio 0.43186 and CPU ratio 0.43185. This is the metadata scan
alone, not a measured cold-compiler speedup. Two added real filesystem
Unicode/space/symlink/fresh-mutation/dangling-link/directory-error controls
and all 48 original noncold contract/snapshot tests passed. Original
`make source` passed (722 HIA, 4,389 support, unchanged packaged sources).

The broader direct-open prototype was measured and actually passed the
original unit-test cold in 173.575 seconds, **but failed one original
instrumented read-count control**. It is explicitly rejected; its content
read implementation is not included here, its cold pass does not qualify
this retained source, and the original test is unchanged. The alternative
`Path(os.path.join(...)).read_bytes` produced mixed paired timing and was
not retained either. The observations include both negative trials. A
fresh unchanged-budget cold of this narrower candidate remains separate.
No default-release/production/installed or whole-native claim.
