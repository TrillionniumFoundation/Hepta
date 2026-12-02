# Actual loaded-byte validation before timing

Before the first timed sample, the complete v8 runner now loads every copied candidate library in an independently owned process. It reads the exact current ELF, parses every executable PT_LOAD, matches the actual procfs maps to the same device/inode/file offsets and read/execute permissions, reads every actual executable byte, and compares all those bytes with the same file. It rechecks the file identity after loading. Complete receipts and the full command wall/CPU cost are retained.

These are real validation mappings, separate from each subsequent timing process. The unchanged timing driver still executes the exact copied and hashed libraries; no claim is made that the validation process is a timing process.

This addition is frozen before any v8 performance sample. It changes no arm, input, layout, iteration count, original v6/v7 source, protocol denominator or budget. The first registration commit and its zero-sample controls remain retained. The exact prospective source must be a clean descendant of D2; its whole actual head and all source inputs are rechecked before and after.
