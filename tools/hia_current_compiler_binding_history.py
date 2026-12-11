"""Explicit complete NDU inputs for the current source-compiler gate.

The physical reader is never replaced. The original reader constants and u64
loader remain unchanged; the new reader has a separate whole-source inverse.
Only the rank data read in a private copy of the complete original loader is
selected through the already checked constructor relation.
"""
from __future__ import annotations

from hashlib import sha256
from pathlib import Path
import types

from tools import hia_borrowed_u64_release_binding as binding
from tools import hia_ndu_binding_successor as strict
from tools.hia_audit_package_successor import project

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_compiler_binding_history.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
READER = "tools/hia_borrowed_u64_ndu.py"
BINDING = "tools/hia_borrowed_u64_release_binding.py"
BINDING_PIN = {"bytes": 12997, "sha256": "a96414490ef19dcc15b0586b4625318475faa4c2f0d032b3b2ad69bbc49bd369"}
RANK = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
PREVIOUS_RANK = {"bytes": 18186, "sha256": "d0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1"}
CURRENT_RANK = {"bytes": 18235, "sha256": "6666b081cae7e9c6c0fedf9a70c4837e35ed104e0ab83c49105975632419a9db"}
PUBLIC_CONSTRUCTOR = "3b7fbcdcfac2465c5b713a901b6eca66e176f970"
PUBLIC_CONSTRUCTOR_TREE = "96fa742df76f68a05c6aa3c509e97f2888c37b49"
READER_RELATION = {'after': {'bytes': 19072,
           'sha256': '3ac1cc7663ea329402ff05057c5bd66ee650d175ec859d2829428f71ae7ce2b8'},
 'before': {'bytes': 18227,
            'sha256': '71d1f4540a104459020282210af6bc3edb192147c6c60d4892fcb72cfdfb89ca'},
 'edits': [{'new_hex': '20202020636f6e7374727563746f725f70726f66696c65203d204e6f6e650a',
            'new_offset': 6921,
            'old_hex': '',
            'old_offset': 6921},
           {'new_hex': '202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f636f6e7374727563746f725f737563636573736f7220617320636f6e7374727563746f720a2020202020202020636f6e7374727563746f725f696e707574732c20636f6e7374727563746f725f70726f66696c65203d20636f6e7374727563746f722e7072656465636573736f727328726561642c20616c6c6f775f70726576696f75733d54727565290a2020202020202020696620636f6e7374727563746f725f70726f66696c65206973206e6f74204e6f6e653a0a20202020202020202020202063757272656e745f72656164203d20726561640a20202020202020202020202072656164203d206c616d626461206e616d653a20636f6e7374727563746f725f696e707574735b6e616d655d206966206e616d6520696e20636f6e7374727563746f725f696e7075747320656c73652063757272656e745f72656164286e616d65290a',
            'new_offset': 6975,
            'old_hex': '',
            'old_offset': 6944},
           {'new_hex': '20202020696620636f6e7374727563746f725f70726f66696c65206973206e6f74204e6f6e653a0a202020202020202073656c6563746564203d207b2a2a73656c65637465642c2022636f6e7374727563746f725f737563636573736f72223a20636f6e7374727563746f725f70726f66696c657d0a',
            'new_offset': 9376,
            'old_hex': '',
            'old_offset': 8985},
           {'new_hex': '2020202020202020726573756c74203d207374726963742e696e76656e746f72795f737563636573736f7228726573756c742c2073656c65637465645b227374726963745f62696e64696e675f737563636573736f72225d290a2020202069662022636f6e7374727563746f725f737563636573736f722220696e2073656c65637465643a0a202020202020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f636f6e7374727563746f725f737563636573736f7220617320636f6e7374727563746f720a2020202020202020726573756c74203d20636f6e7374727563746f722e696e76656e746f72795f737563636573736f7228726573756c742c2073656c65637465645b22636f6e7374727563746f725f737563636573736f72225d290a',
            'new_offset': 11034,
            'old_hex': '202020202020202072657475726e207374726963742e696e76656e746f72795f737563636573736f7228726573756c742c2073656c65637465645b227374726963745f62696e64696e675f737563636573736f72225d290a',
            'old_offset': 10525},
           {'new_hex': '2020202066726f6d20746f6f6c7320696d706f7274206869615f6e64755f636f6e7374727563746f725f737563636573736f7220617320636f6e7374727563746f720a20202020726563697065203d20636f6e7374727563746f722e72657461696e65645f726563697065287265636970652c20726561643d72656164290a',
            'new_offset': 11537,
            'old_hex': '',
            'old_offset': 10819}],
 'path': 'tools/hia_borrowed_u64_ndu.py'}
RANK_READ = (
    "            from tools.hia_ndu_binding_successor import retained_contract\n"
    "            raw_source = retained_contract(raw_source, read=lambda path: (root / path).read_bytes())\n"
)
CURRENT_RANK_READ = "            raw_source = _current_retained_rank(raw_source)\n"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pin(raw):
    require(type(raw) is bytes, "complete immutable compiler-binding input required")
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def reader_predecessor(raw):
    """Recover the exact 18,227-byte reader, never the original 17,011 reader."""
    require(pin(raw) == READER_RELATION["after"],
            "complete current constructor reader differs")
    previous = project(raw, READER_RELATION, reverse=True)
    require(pin(previous) == READER_RELATION["before"]
            and project(previous, READER_RELATION, reverse=False) == raw,
            "complete constructor reader inverse/forward differs")
    return previous


def prior_reader(raw):
    """Select only the two explicitly declared complete reader versions."""
    if pin(raw) == READER_RELATION["before"]:
        return raw
    return reader_predecessor(raw)


def historical_inputs(read):
    """Return zero or eight labelled preimages after capturing actual inputs."""
    require(read(SELF) == EXECUTED_SOURCE, "executing compiler history source differs")
    reader_raw, rank_raw = read(READER), read(RANK)
    if pin(reader_raw) == READER_RELATION["before"]:
        require(pin(rank_raw) == PREVIOUS_RANK,
                "retained reader and complete rank domain differ")
        return {}, {"schema": "hepta.hia.compiler-binding-constructor-history.v1",
                    "domain": "EXACT_PRE_CONSTRUCTOR_READER_AND_DATA",
                    "physical_reader": pin(reader_raw), "physical_rank": pin(rank_raw),
                    "replacements": {}, "current_constructor_selected": False}
    previous_reader = reader_predecessor(reader_raw)
    require(pin(rank_raw) == CURRENT_RANK,
            "current constructor reader and complete rank domain differ")
    from tools import hia_ndu_constructor_successor as constructor
    previous, profile = constructor.predecessors(read)
    require(len(previous) == 7 and READER not in previous
            and pin(previous[RANK]) == PREVIOUS_RANK
            and profile["public_predecessor"] == "6727d9d655e8465c165568669fd1ea4976cdf773",
            "complete constructor predecessor domain differs")
    result = {**previous, READER: previous_reader}
    require(len(result) == 8 and all(raw != read(name) for name, raw in result.items()),
            "exact eight complete historical replacements required")
    return result, {"schema": "hepta.hia.compiler-binding-constructor-history.v1",
                    "domain": "CURRENT_CONSTRUCTOR_WITH_EIGHT_NAMED_PREIMAGES",
                    "physical_reader": pin(reader_raw), "physical_rank": pin(rank_raw),
                    "replacements": {name: pin(raw) for name, raw in sorted(result.items())},
                    "current_constructor_selected": True}


def binding_profile(root, read):
    """Run every retained loader assertion with one explicit rank-data view."""
    root = Path(root).absolute()
    require(root == ROOT and Path(binding.__file__).absolute() == root / BINDING,
            "current binding loader came from another physical repository")
    raw = read(BINDING)
    require(pin(raw) == BINDING_PIN, "complete retained binding loader differs")
    previous, _ = historical_inputs(read)

    def current_retained_rank(physical_raw):
        require(physical_raw == read(RANK), "physical rank read differs from capture")
        selected_raw = previous.get(RANK, physical_raw)
        require(pin(selected_raw) == PREVIOUS_RANK, "complete selected rank domain differs")
        def retained_read(name):
            actual = read(name)
            return previous.get(name, actual)
        return strict.retained_contract(selected_raw, read=retained_read)

    retained = types.ModuleType("tools._hia_retained_compiler_binding_profile")
    retained.__file__, retained.__package__ = str(root / BINDING), "tools"
    exec(compile(raw, retained.__file__, "exec"), retained.__dict__)
    require(retained.load_profile.__code__ == binding.load_profile.__code__,
            "executing retained loader body differs from complete source")
    text = raw.decode("utf-8")
    require(text.count(RANK_READ) == 1 and CURRENT_RANK_READ not in text,
            "retained complete loader rank-read shape differs")
    selected_text = text.replace(RANK_READ, CURRENT_RANK_READ)
    require(selected_text.count(CURRENT_RANK_READ) == 1
            and selected_text.replace(CURRENT_RANK_READ, RANK_READ).encode("utf-8") == raw,
            "complete loader rank-read inverse differs")
    selected = types.ModuleType("tools._hia_current_compiler_binding_profile")
    selected.__file__, selected.__package__ = retained.__file__, "tools"
    selected._current_retained_rank = current_retained_rank
    exec(compile(selected_text, selected.__file__, "exec"), selected.__dict__)
    result = selected.load_profile(root)
    require(read(BINDING) == raw and read(SELF) == EXECUTED_SOURCE,
            "physical current loader inputs changed")
    return result
