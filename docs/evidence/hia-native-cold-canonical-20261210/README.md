# Canonical cold-catalog repair and original failed preparation

The original ordinary preparation was bound to public `055720fb344fd5f768b7782f56703752505d3eb7`, tree `a008d0da093cf2b160d97a71325aa30b756c8ff7`. It stopped after 297.790911538 seconds in the third stage; the fourth stage did not run. Source-input and all 61 preseed native invocations passed. Of 14 preparation calls, the first 13 returned zero, and the final `u64-c2-construction-check` returned one. Its original 120-second work and 3-second cleanup bounds were preserved; cleanup and ECHILD were confirmed. This was not a timeout.

The real native contract producer completed with stdout of 371742 bytes, SHA256 `786a712cf9994b1137a9cb94a04c5fb9b18276f46723a3904fb005746272485f`. Those bytes match the contract written during that failed run. They belong to that run and confer no qualification on repaired source.

The strict final-domain check found that the generic writer had reordered only the cold catalog top-level keys. Both versions contain the same 1877 paths in the same order and are 112837 bytes, but their complete hashes differ: canonical `c127eab28922f36cb43ba2d4d53231d5c438362ca7b11bc9d3e10c1164cc9a5f`, generated noncanonical `b8ffff61cb5511865c81c3e6cf372517e4a98a96a07186499460c53e7802f8c5`.

## Repair and verification

The three-file repair selects the existing canonical encoder and complete inverse check for this single catalog write. A complete byte relation admits the new producer selector while preserving the original entrypoint pins. The complete original AST inverse, other JSON writes, invoke/module functions, owner implementation and budgets remain intact. Three ordinary source/in-memory positive checks passed in 33.133 seconds. Independent review confirmed the full forward/inverse relationships and eleven unchanged protected files. The initial development failure is preserved separately from the passing final tests.

The original eleven repair evidence files are in `repair/`, with their original manifest. The complete first preparation failure is in `failed-prepare-055720.tar.gz`: 113 files and 4162941 uncompressed bytes, excluding repeated ELF image files. Its SHA256 is `1e5d921c2854236a18882d7fd95d14a38120ae129e00350ae70d30fc9263e872`; its inner manifest remains unchanged. A compact summary is provided alongside it. Original working directories and raw outputs remain available during this session.

## Retained-controls environment prerequisite

A separate one-line workflow repair adds the already-used `setuptools==78.1.1` pin to the Python environment in `hia-retained-native-default-controls.yml`. The original failure occurred during discovery through `hia_wheel_backend`, before any retained controls ran. `pyproject.toml` already requires `setuptools>=68`; the adjacent native-default-install workflow uses this exact pin. YAML/source checks confirmed this is the only workflow change. These observations and the exact patch are in `environment/`. No retained/native test result is claimed by this environment check.

## Next qualification boundary

The selector, policy and existing test are additional physical source-history inputs. They require a public implementation commit and explicit pending consumer profile/history/reader re-freeze before another independent ordinary preparation. These source results do not qualify production, cold build, installation or whole-native delivery. All existing consumer qualification flags remain false. No historical receipt is transferred and no prior contract output is reused as repaired-source output.
