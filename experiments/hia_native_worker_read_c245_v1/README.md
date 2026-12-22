# c245 native Read source domain

This is an explicit source regeneration profile. Its implementation baseline is
Core `c245535dbccdc304c5076f36157d069c8d9952cf`, tree
`8ac44bc4ca4cffba97bae50fc0190a9b3bfaa3ac`: all 4,396 original files are captured by
their Git blob, extent and mode. The 178 retained extension files are separately
bound to the published f19/f504 source union, tree
`9a17eeda0416199a893d9d1d96cdb6b6b72761d5`. They cannot override an implementation
file. The original a9 profile, program pins, component reports and native
qualification remain in their original directory and keep their original scope.

The c245 catalog adds the v4 ARM64 lowering object format to six output-schema
enum locations. The input schema definitions are unchanged; the generated
input validator still changes because it binds the complete catalog digest.
This profile reruns the full
captured 225-input request author, including the 219-source MCP author closure,
and reproduces all five request programs. It also reruns the retained business
authors with the current Journal and complete current catalog, producing five
business programs and two transport packers. The complete response program must
equal its current checked-in generated fixture. No output-schema field is
dropped or projected back to a9.

Both full schema programs use the existing explicit four-part SCC partition.
The original binding verifies the complete function-body bijection, exact call
imports/exports and original budgets; functions are not removed to fit a bound.
This is source partitioning only. The existing native owner limits, 1,536-block
boundary and call budgets are unchanged and are not qualified by this replay.

## Reproduce and check

Run from a checkout whose original implementation and retained extension files
match the declared source union. The evidence directory must be new, outside
the checkout, and have no symlink or `..` alias.

```sh
python3 -I -B experiments/hia_native_worker_read_c245_v1/refresh_sources.py --write --evidence /absolute/new-source-write
python3 -I -B experiments/hia_native_worker_read_c245_v1/refresh_sources.py --check --evidence /absolute/new-source-check
```

Each command runs the request and business authors in separate isolated Python
children with an empty executable search path. Their complete source programs,
transport prefixes, original stdout/stderr and exit records are retained in the
evidence directory. Each source author has a 180-second development-process
deadline; this is independent of all native and release qualification budgets.
The two complete schema workspaces and partition facts are also retained there.

`--write` freezes `GENERATED_PROGRAMS.json` only after actual author replay and
complete input revalidation. `--check` runs the same authors again, checks the
business outputs against those explicit pins, partitions both complete schemas,
and compares every reproduced output pin and source binding. It does not update
checked-in files. It cannot repair stale pins by reading old reports.

The 4,396-file implementation domain is an immutable baseline, not a claim that
this new author already belongs to that old commit. The new generation drivers
are bound as a separate source domain in the generated manifest. A subsequent
native builder must capture its complete new source, use these regenerated
programs and establish fresh producer/ELF/process/cleanup relationships. It must
not accept a9 images or receipts as c245 native evidence. This source profile
does not admit a cold build, ordinary Worker, installed Worker, public provider,
release subject or recovery operation.
