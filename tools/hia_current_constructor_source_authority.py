"""Add one proof metadata resource without changing original cold operations.

Both predecessor catalogs and all three source-index tables are reproduced by
the unchanged serializer. Bootstrap rebinding and complete execution remain
separate from this exact source relation.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
from types import CodeType
from tools import hia_current_constructor_consumers as consumers
from tools import hia_native_final_source_profile as previous
from tools import generate_hia_cold_toolchain_build as serializer

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_constructor_source_authority.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
PROFILE = "current-constructor-metadata-1879-v1"
DOCUMENT = "docs/HIA_CURRENT_CONSTRUCTOR_SOURCE_AUTHORITY_V1.json"
DOCUMENT_PIN = {'bytes': 3147, 'sha256': '024f7982ec98f2484249ef38960145fffd0295985bdee373ba89dd95e6423cac'}
AUTHORITY, COLD_FILES, CONTRACT = previous.AUTHORITY, previous.COLD_FILES, previous.CONTRACT
PATHS = (AUTHORITY, COLD_FILES, serializer.AUTHORITY, serializer.RECIPE, serializer.POST_RECIPE)
BEFORE = {
    AUTHORITY: {"bytes": 112859, "sha256": "f9ee94c7937c40ef68aacac70bcebd9a799ea920e22d99f90fced558f2d380ec"},
    COLD_FILES: {"bytes": 112837, "sha256": "c127eab28922f36cb43ba2d4d53231d5c438362ca7b11bc9d3e10c1164cc9a5f"},
    serializer.AUTHORITY: {"bytes": 119440, "sha256": "7c94303a7ca1b73388afc3adecde7d719e7e0571a4f9ade96d3bc8b7b198e590"},
    serializer.RECIPE: {"bytes": 54400, "sha256": "db25215bb6ce7c53a9b6daacea2c812ab301c9dc53bdda11c2d9b81fbfdf32a0"},
    serializer.POST_RECIPE: {"bytes": 9600, "sha256": "701d84a4cfe503452b530250cee270aa3b8337637e45060e4a06ca04014ca5ba"},
}
BUILD_PLAN = "examples/hia_bootstrap/cold_build_plans/build-plan.json"
SOURCE_PLAN = "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"
SERIALIZER = "tools/generate_hia_cold_toolchain_build.py"
INPUTS = {
    SERIALIZER: {"bytes": 38085, "sha256": "a84584cab2d91946cdaa2ee3bb9df807e67b89fbe6a584036bdcc2cbfd557cdb"},
    BUILD_PLAN: {"bytes": 76115, "sha256": "b554ba4dc70a7b3a7b4062dea4f285a61a7fcddf3fb5da190e1324a727a7c3ca"},
    SOURCE_PLAN: {"bytes": 14362, "sha256": "2fa85942161b00f88fe04436b9d3db05662e3086c2f2c3e3ba35a6cd7310b660"},
}
require, pin, canonical = consumers.require, consumers.pin, consumers.canonical
FALSE_CLAIMS = (*consumers.FALSE_CLAIMS, "bootstrap_rebinding_qualified")


def read_default(name):
    return (ROOT / name).read_bytes()


class _Output:
    def __init__(self, owner, name):
        self.owner, self.name = owner, name

    def is_file(self):
        return (ROOT / self.name).is_file()

    def write_bytes(self, raw):
        require(self.name in PATHS[2:] and type(raw) in (bytes, bytearray),
                "serializer attempted an undeclared output")
        raw = bytes(raw)
        require(self.name not in self.owner.outputs or self.owner.outputs[self.name] == raw,
                "complete cold serializers disagree on their shared authority table")
        self.owner.outputs[self.name] = raw
        return len(raw)


class _Outputs:
    def __init__(self):
        self.outputs = {}

    def __truediv__(self, name):
        return _Output(self, str(name))


def serialized(paths, read=read_default):
    """Execute the unchanged complete serializer into an explicit output map."""
    from hepta import hia_loaded_source as loaded
    sources = {name: read(name) for name in INPUTS}
    require({name: pin(raw) for name, raw in sources.items()} == INPUTS,
            "complete original cold serializer or construction plans differ")
    code = compile(sources[SERIALIZER], serializer.__file__, "exec", dont_inherit=True)
    expected = {value.co_name: value for value in code.co_consts if type(value) is CodeType}
    for name in ("encode_metadata", "q"):
        require(loaded._code_shape(getattr(serializer, name).__code__)
                == loaded._code_shape(expected[name]), "loaded original serializer differs: " + name)
    build, source = json.loads(sources[BUILD_PLAN]), json.loads(sources[SOURCE_PLAN])
    require(len(build["stages"]) == 7 and build["maximum_stage_imports"] <= 64,
            "complete original seven-stage construction differs")
    output = _Outputs()
    first = serializer.encode_metadata(output, build, paths)
    second = serializer.encode_metadata(output, source, paths, recipe_path=serializer.POST_RECIPE)
    require(set(output.outputs) == set(PATHS[2:])
            and first["sources"] == second["sources"] == len(paths)
            and all(read(name) == raw for name, raw in sources.items()),
            "complete source-table serialization or terminal inputs differ")
    return output.outputs


def catalogs(authority, cold):
    values = []
    for name, raw, field, count in ((AUTHORITY, authority, "paths", 1878),
                                    (COLD_FILES, cold, "files", 1877)):
        value = json.loads(raw)
        require(canonical(value) == raw and value[field] == sorted(set(value[field]))
                and len(value[field]) in (count, count + 1), "complete source catalog shape differs")
        if consumers.METADATA in value[field]:
            require(len(value[field]) == count + 1, "resource already belonged to the old domain")
            value[field].remove(consumers.METADATA)
        old = canonical(value)
        require(pin(old) == BEFORE[name], "complete original source catalog differs")
        values.append(old)
    previous.inverse_authority(values[0])
    previous.inverse_cold(values[1])
    require(json.loads(values[1])["files"] == [name for name in json.loads(values[0])["paths"] if name != CONTRACT],
            "cold domain differs from authority minus contract")
    return values


def generated(read=read_default):
    captured = {}

    def take(name):
        raw = read(name)
        require(type(raw) is bytes and captured.setdefault(name, raw) == raw,
                "source-authority input changed during capture: " + name)
        return raw

    require(take(SELF) == EXECUTED_SOURCE, "executing complete authority relation differs")
    selected = consumers.source_profile(take)
    metadata = take(consumers.METADATA)
    require(pin(metadata) == selected["additions"][consumers.METADATA], "complete current metadata differs")
    old_authority, old_cold = catalogs(take(AUTHORITY), take(COLD_FILES))
    old_names = json.loads(old_authority)["paths"]
    old = {AUTHORITY: old_authority, COLD_FILES: old_cold, **serialized(old_names, take)}
    require({name: pin(raw) for name, raw in old.items()} == BEFORE,
            "unchanged serializer did not reproduce every complete earlier table")
    names = sorted([*old_names, consumers.METADATA])
    current = {
        AUTHORITY: canonical(dict(json.loads(old_authority), paths=names)),
        COLD_FILES: canonical(dict(json.loads(old_cold), files=[name for name in names if name != CONTRACT])),
        **serialized(names, take),
    }
    require(len(names) == 1879 and set(names) - set(old_names) == {consumers.METADATA}
            and set(old_names) < set(names), "exactly one complete native resource must be added")
    profile = {"schema": "hepta.hia.current-constructor-source-authority.v1", "profile": PROFILE,
        "added_native_sources": [consumers.METADATA], "source_count": 1879, "cold_source_count": 1878,
        "historical_source_count": 1878, "historical_cold_source_count": 1877,
        "unchanged_serializer_inputs": INPUTS, "native_metadata": pin(metadata),
        "relations": {name: {"before": pin(old[name]), "after": pin(current[name])} for name in PATHS},
        "construction_stages": 7, "native_source_contract_generated": False,
        "original_construction_plans_changed": False, "native_limits_changed": False,
        **{name: False for name in FALSE_CLAIMS}}
    for name, raw in captured.items():
        require(read(name) == raw, "source-authority input changed at terminal readback: " + name)
    return current, old, canonical(profile)


def predecessors(read=read_default):
    current, old, profile = generated(read)
    require(DOCUMENT_PIN is not None and pin(profile) == DOCUMENT_PIN
            and read(DOCUMENT) == profile and all(read(name) == raw for name, raw in current.items()),
            "complete authority relation or physical output differs")
    return old, json.loads(profile)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args()
    current, old, profile = generated()
    text = (ROOT / SELF).read_text()
    lines = re.findall(r"^DOCUMENT_PIN = .*$", text, re.MULTILINE)
    require(len(lines) == 1, "one complete authority relation pin required")
    selected = text.replace(lines[0], "DOCUMENT_PIN = " + repr(pin(profile)))
    if args.write:
        for name, raw in current.items():
            path = ROOT / name
            require(path.read_bytes() in (old[name], raw), "unregistered occupied native source table")
            path.write_bytes(raw)
            require(path.read_bytes() == raw, "complete source-table author readback differs")
        (ROOT / DOCUMENT).write_bytes(profile)
        (ROOT / SELF).write_text(selected)
    else:
        require(text == selected, "complete authority reader pin differs")
        predecessors()
    print(json.dumps({"profile": PROFILE, "sources": 1879, "cold_sources": 1878,
                      "complete_predecessor_tables_reproduced": 5,
                      "native_source_contract_generated": False, "whole_cold_qualified": False}))


if __name__ == "__main__":
    main()
