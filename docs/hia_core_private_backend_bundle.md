# Check a portable Core private bundle

After the ordinary build succeeds, its `bundle` directory can be copied as a
unit. Check that directory against the same pinned source profile before a
future catalog or Worker consumer chooses an owner adapter:

```sh
python -I -S -B tools/check_hia_core_private_backend_bundle.py \
  --bundle /absolute/path/to/bundle
```

This command reads data only. It never maps an executable image, calls a native
entry, runs a system linker, or creates an execution authorization.

The checker reads all 18 portable files completely, including the completion
manifest. It binds the seed identity, complete source inventory, all four source
packets, four native objects, three private images, three link frames, and the
bootstrap products to the fixed build profile. It compares each embedded link
object byte for byte with the corresponding exported object. Independent
object/image readers then check full typed interfaces, private budget prologues,
every relocation, placed text bytes, and the appended private ABI descriptors.

The result has status `BOUND_DATA_ONLY` and `execution_authorized: false`.
That means the complete bundle representations agree with this specific
profile. It does not prove every instruction's source semantics, ownership of
arbitrary pointers, whole-tree release readiness, or another platform.

The checker refuses missing/extra files, symbolic links, altered known
products, modified embedded objects even if the link frame was rehashed,
trailing link bytes, entry metadata that disagrees with the decoded image,
and manifest fields claiming broader authority. The portable manifest's
record of ten successful build calls remains a claim about the retained build
records; merely copying or checking the bundle does not independently replay
or prove that process history.

The three images retain their explicit private contract: OS entry UD2, RDI
argument slots, RSI result storage, and RDX packed remaining stack/depth budget.
Catalog and Worker execution still need an adapter that owns and retains the
actual buffers, establishes a fresh outer budget once, uses the decoded private
entry, and preserves that budget across private module calls. The existing
default emit/run path is unchanged.
