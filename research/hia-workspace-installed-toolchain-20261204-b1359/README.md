# Bind the installed multi-module compiler and linker

This source candidate closes one gap in the retained workspace observer. The
old observer verifies every member of the selected package, but replaces only
the test class's compiler path with the installed member. The original SHA
multi-module test still obtains its shared linker from the normal temporary
setup. A successful old observation therefore binds the compiler to the
installation and the linker to its source and cold compiler; it does not show
that the test used the installed linker member.

`tools/qualify_hia_installed_workspace_toolchain.py` is a separate observer
derived from original Git blob `76f0534035e787778fd8ed3e269a0c50a5ae1981`.
The published old observer and all 45 original test methods are unchanged.

## Exact change

After calling the original `setUpClass` body once, the new observer reads both
normal outputs and both corresponding installed files in full. It requires:

| Original class attribute | Member in the same admitted depot |
| --- | --- |
| `executable` | `hia-workspace-compile` |
| `shared_executable` | `hia-elf-link-direct-shared` |

The expected compiler argument must have its exact member name. The linker
path is derived from that same depot, so a second caller-selected installation
cannot be substituted. Both generated files keep their original mode `0700`;
both installed members require mode `0500`. Complete bytes must match the
normal generated output. The existing anchored path, full physical tuple,
ownership, hardlink and sticky refusal checks remain in effect.

The observer rereads all four files before changing either class attribute.
A missing, changed or mismatched linker leaves both original selections
untouched and records no successful binding. Only after all checks pass are
both attributes switched together. The original multi-module test copies its
compiler and shared linker from those selected attributes before running them.

The normal release table supplies the same four compiler sources and shared
linker/packer pair as the original test setup. This is a source relation;
actual generated-versus-installed bytes must still pass during a real gate.

## Existing implementation and remaining host boundary

The original workspace pipeline already contains separate native workspace
JSON/module policy, complete primitive Core admission, Core frontend and
selfhost compiler images. The original three-module SHA case compiles byte
and checked-word versions, links native shared libraries, and uses five fresh
processes for initial loading, restart, adoption, restart and old-image rollback.
Those processes read the same saved eleven requests and compare all digest
bits. The build and link regions disable the replaced host decoder,
materializer, renderer, semantic checker and code generator. Their original
traces require one exec and no file-open or child-process calls by the filters.

Python still owns authoring, observation, filesystem/request custody and the
isolated `ctypes` loading process. The public hosted selfhost route also retains
its separate primitive Core re-verification. This change does not retire those
responsibilities or switch the default public backend.

## Preserved gates and budgets

The complete parent acceptance report, both exact source trees, all package
members, both installed depots, nineteen role files, cold B0 through B3 custody
and original source inventory checks are retained. A JSON status field alone
does not admit the parent. No failed or unknown parent is upgraded.

The original suite remains 16 + 8 + 21 = 45 methods. Its aggregate limit stays
1800 seconds with the same three-second owner cleanup. Original native calls
retain their 20-second wall, 10-second CPU and 256-MiB address-space limits.
The cold wrapper's separate 180-second gate is unchanged. Added reads consume
the existing observer interval; no extra business allowance is introduced.

## Actual controls recorded here

One neutral complete-file control was first run against the entire original
observer. It deliberately changed only the installed shared linker's bytes.
The original binder did not reject them: the assertion failed in 0.002 seconds.
The identical control passed after the narrow change. The original failure,
unchanged control source and corrected result are retained.

The final ten neutral controls passed in 0.008 seconds. They cover complete
pair selection, compiler and linker mismatch, absent installed or generated
linker, non-ELF input, same-byte inode replacement, compiler replacement during
linker capture, wrong member names and original setup failure. The fixtures
are ordinary nonexecuted files with a minimal recognizable prefix. They are
not complete ELF artifacts, real packages or fabricated parent capabilities.

An independent pure source check applied the six-hunk delta forward and
backward and obtained both entire original files exactly. It also verified 21
unchanged function/class definitions as complete text and AST, the unchanged
budget/source/test constants, the original 45 method inventory and the exact
normal release recipe rows. An initial projection error involving `literal_eval`
on a constant shift expression is retained separately; it did not modify or
execute the product.

## Source profile and actual execution status

This preparatory candidate deliberately retains the old c379/0a exact source
prerequisite. It has not run the real 45-method suite and has not admitted a
successful parent. The later frozen F source
`b11771029bb1356fc5363fd9836dba5e4ad7b3d8` and its forthcoming normal D delivery
are different inputs. They need a separately frozen exact profile and genuine
parent/source/package/installation records before this observer can execute
against them. Ancestor relation, identical method bodies and historical b0
results are not substitute admission evidence.

No native, VM, model, MCP or device work was performed for these new controls.
Whole delivery, the P0 installation/recovery gate for the current candidate and
complete economic cost remain unsettled.
