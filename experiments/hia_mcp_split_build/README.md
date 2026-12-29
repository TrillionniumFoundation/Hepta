# Recheck a split MCP build

Use an unmodified Hepta checkout at
`d458514b6da89bdd1bdbee4576d32af46f5fbaae`. Run this helper outside that
checkout. The [original build](https://github.com/TrillionniumFoundation/Hepta/blob/d458514b6da89bdd1bdbee4576d32af46f5fbaae/experiments/hia_mcp_native_rebuild/README.md)
must have finished with a nonempty set of complete physical receipts and
an explicit HOLD for all remaining role sources. Preserve the predecessor
folders, build report, owners, guarded output files and all original
filesystem identities. A report copy alone cannot qualify.

The helper checks the source commit and tree and pins the three original
programs. It only writes observers in a new private directory. The generated
programs embed private paths. Keep those programs and the full observations
local. Two different physical file systems were used for the trial. Allocate
two fresh mode-0700 work directories with enough quota. Use absolute paths.

```bash
set -eu
python3 -IB prepare.py --root "$ROOT" --output "$PROGRAMS" split \
  --previous "$PRIOR" --previous-sha256 "$PRIOR_SHA" --volumes "$LEFT" "$RIGHT"
DEST="$RIGHT/joined"
export HOME="$LEFT" TMPDIR="$LEFT" LANG=C.UTF-8 LC_ALL=C.UTF-8 TZ=UTC
python3 -IB "$PROGRAMS/split-builder.py" --root "$ROOT" \
  --expected-head d458514b6da89bdd1bdbee4576d32af46f5fbaae \
  --baseline "$BASE" --baseline-report-sha256 "$BASE_SHA" \
  --generations "$G3" --generations-report-sha256 "$G3_SHA" \
  --object "$OBJECT" --object-report-sha256 "$OBJECT_SHA" \
  --slot-packer "$SLOT" --slot-packer-report-sha256 "$SLOT_SHA" \
  --jobs 4 --output "$DEST"
```

Only the scheduling block changes. It verifies each retained receipt and
its original compiler and bridge files. It sends missing sources in descending
size order to the two directories alternately. The original package code
still re-admits all 62 complete sources, including the retained sources.
Any remaining failure blocks packaging. The original whole run remains a
HOLD. The joined evidence represents a separate build.

## Independent re-admission and optional private discovery

Use the digest printed for the generated builder as `BUILDER_SHA`.
Observe the new `build.json` digest as `BUILD_SHA` and the independent
`reconciled.json` digest as `ADMISSION_SHA`. Keep the compiler and evidence
roots unchanged. The re-admission observer binds this checkout and generated
builder. Its source, owner, byte and packer checks remain unchanged.

```bash
python3 -IB "$PROGRAMS/current-readmit.py" --root "$ROOT" --build "$DEST" \
  --build-sha256 "$BUILD_SHA" --output "$READMISSION"
python3 -IB prepare.py --root "$ROOT" --output "$OBSERVERS" discovery \
  --builder "$PROGRAMS/split-builder.py" --builder-sha256 "$BUILDER_SHA" \
  --admission "$READMISSION/reconciled.json" --admission-sha256 "$ADMISSION_SHA"
python3 -IB "$OBSERVERS/current-discovery.py" --root "$ROOT" --build "$DEST" \
  --admission "$READMISSION/reconciled.json" --admission-sha256 "$ADMISSION_SHA" \
  --controller "$CONTROLLER" --output "$DISCOVERY"
```

Discovery requires the original 19-role private controller on Linux x86-64
and strace. The preparer compares the 62 source and image identities and
three ELF products with the archived f94386a measurements before writing
the observer. It changes only the earlier admission digest in discovery.
The final command starts private stdio sessions for discovery and local
read-only operations. It does not select a production service or exercise
a remote Worker. Keep the independent Rust SSH Worker result separate.
