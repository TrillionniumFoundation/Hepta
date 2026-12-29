# Explicit public current-module object builds

The hosted API and CLI can select one of the five existing current-module
composition profiles with the `current-module` backend. The profile is explicit;
program shape never chooses a compiler or grants execution authority.

```python
from hepta.hia_core_api import build_core
receipt = build_core(
    original_core_json_bytes, new_output_path,
    backend="current-module",
    module_profile="module-built-classic-v9-generational-native-json-core-object-development-v1",
    manifest=complete_composition_manifest,
    manifest_sha256=operator_selected_full_manifest_sha256,
    timeout_seconds=30,
)
```

The equivalent hosted command is:

```sh
hia build program.json -o program.o --backend current-module \
  --module-profile module-built-classic-v9-generational-native-json-core-object-development-v1 \
  --selfhost-manifest /absolute/module-generation-json-core-manifest.json \
  --selfhost-manifest-sha256 FULL_MANIFEST_SHA256
```

Use `build_profiles()["current-module"]["profiles"]` for the shared closed list.
Supply the complete manifest for the selected composition. An inner classic
compiler manifest is insufficient for a native Core or JSON composition.
The native JSON profile requires original bytes; a dict, decoded document or
VerifiedProgram cannot stand in for its same-call JSON intake. Other profiles
retain their existing primitive Core v8/v9 admission.

The public route uses the existing producer, checks its complete receipt and
selection before and after no-replace publication, and preserves one original
deadline through scope exit. Its call-local JSON input reference is not an
issued Agent artifact or a capability to read, execute, adopt or replay.
Object generation does not run the generated program and does not establish
whole-Worker self-hosting, native delivery qualification or backend refinement.

The selected native CLI keeps its existing closed grammar and rejects this
hosted-only backend. Unset a native CLI selection explicitly when using the
hosted route; no failure triggers a fallback or changes an installed selector.
Existing Worker `--selfhost-module-profile` dispatch remains unchanged.
