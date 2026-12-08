# Original package source-map guard

The package custody regression from commit `cdc4f9a918436ed06ae6a1c92ff21dbb7016f629` uses a data-only compiler, a deliberately non-JSON cold report, and an empty mocked admission map. Its source-builder assertion tests the original direct source-map refusal. Commit `299fd1af52044dbd68e9710a7235744d09a159fd` replaced that guard with `capture_builder_inputs`; the current helper first parses the report. That current refusal is correct for its input contract, while the retained diagnostic assertion needs the complete original builder as its test input.

`tools/hia_native_package_source_history.py` declares that scope explicitly. The fixed profile in `tests/fixtures/hia_native_package_source_map_cdc4f9.json` records the original and current full-file identities, the six exact source edits, their complete inverse and forward replay, and the original 23-method class identity. The entire original `NativePackageCustodyTests` class remains byte-for-byte unchanged. The suite keeps all original test IDs visible to the ordinary gate runner and selects the historical builder only for `test_original_source_cli_and_binder_source_map_guards_still_reject`.

Only `tools/build_hia_source_build.py` is projected in a temporary input view. The other five declared inputs remain complete current physical snapshots. The current seventh helper remains physical and is checked separately. This does not claim that the five other inputs are historical native source bytes, and does not transfer any cold or product qualification. The current producer files are never rewritten. Current bytes, file identity, mode, link count, the temporary source view, and the source review are checked again after the original test runs; the current module selection is restored.

| Source | Complete bytes | SHA-256 |
| --- | ---: | --- |
| Original source builder at `cdc4f9a` | 22,641 | `3b1e7d8a2f44f6fd56f5dd015c4b357a791d93442010ac5fb9edccbdc2f119c9` |
| Current source builder | 22,989 | `ddb71669d0d0f53e2282ad1368225b95363f632d776239333323dfc76d99318b` |
| Current input helper | 4,706 | `742ebc096f171d107c02f8708d4d8fd0a1166537a229f05739ebe8c4830a2d4d` |
| Entire original 23-method class | 20,473 | `a87377702197a854eb7afe347b1fd01b7d4534048dcfd179c82506e2c51bff56` |

The original source builder is Git blob `f390e54d222320e1780dacee31c00541be5d4c8f`. The current builder is `e1c2518cde306de22da3591e41aea4d682ef766d`. The profile was derived from those actual complete Git objects, not from an edited error message or a substitute guard result.

Run the complete 47 existing package custody/import controls and the eight source-history/current-refusal controls with:

```sh
python -B tools/run_hia_unittest_gate.py \
  tests.test_hia_native_package_custody \
  tests.test_hia_native_package_imports \
  tests.test_hia_native_package_source_history
```

The additional controls execute the current input helper and require its real JSON refusal before custody, physical cold admission, native compilation, or output creation. They also reject unknown or mixed source bytes, incomplete inverse relations, changed original methods, and changed physical or temporary inputs. These are hosted source/custody controls. Native execution and whole-product release qualification remain separate gates.

