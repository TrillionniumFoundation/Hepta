"""Exact whole-buffer successor of the retained native support source.

This is a source comparison, not native execution qualification. The original
freeze and reader remain complete; only this named support buffer has an exact
forward/inverse relation. All changed source identities must also name actual
current bytes before selecting the successor.
"""
from __future__ import annotations

import ast
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import sys
from types import CodeType, FunctionType

from tools import hia_prepare_compiler_release_successor as products

ROOT = Path(__file__).resolve().parents[1]
SELF = "tools/hia_current_prepare_support_source.py"
EXECUTED_SOURCE = Path(__file__).read_bytes()
SUPPORT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
PREVIOUS_PIN = (371742, "996012f5734fab2d0ab9816aab7afe24eda6c6122ae618fd34b71ba1da8c0051")
CURRENT_PIN = (371742, "f5215b4a6ca9facb05905694fc0ab9b50eefa68095fb53fc01f4b743b904a2aa")
FROZEN_READER_AST = "4198cbd093d57484ff2fc1f5d48cae5a84faf78fe482c903c72f384be0399f5b"
TRANSITIONS = (
    ('docs/HIA_GENERATION_IDENTITY_COMPONENT_CATALOG.json', '33768fc7bed022c4448544690b9cb1c4f553fd9de46e818a264715b30f7b671c', 'c1b4095abeb4565f048810a10624645da124a14967b076076d21e434121ccedd'),
    ('docs/HIA_NATIVE_GENERATION_CANONICAL_SIDECAR_RELEASE_BUILD.json', 'cad8a06f55d68600f37eb544923f104b317bbb5832ca2167a3ca5a6dfde3b33b', 'bcd89bd6862e15642d1cbfef8775df10d4954e20c8d717f7e4157c4dba26e594'),
    ('docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json', '1d8ae4a136cf069675fdbbac632decd201cbd7248552dcee5b36c9620dc0898c', '90188e3c0c4e0aeef771ca2fc342cf08b16a27b5dd0405e391c58ded208dcd5b'),
    ('docs/HIA_NATIVE_GENERATION_ROOT_RELEASE_BUILD.json', 'd5810cb3f51e4849a798df2d898a073b0a7717b9c7c16cc93c34064c7c837fe8', '8e6822023bb540345609672677f8ac0449fc111f19ee3516d57ab24df21834d7'),
    ('docs/HIA_NATIVE_NDU_RANK_BUILD.json', 'd0fd5efae2bc3f7b8ea621984d445fd1da34c71b3c9b0b0a431ebe60205f43b1', '6666b081cae7e9c6c0fedf9a70c4837e35ed104e0ab83c49105975632419a9db'),
    ('examples/hia_bootstrap/background_rank_proof_depot_catalog.hepta', '3451c3f2b2c1f25a8cfc92127a20307dea7cdd7a2d0c2ddd12d288b97bf04319', '25836093c5b9698df3f15329ff68feb9a8895e0d9fd0cf4c0ebd47fa6b0fe132'),
    ('examples/hia_bootstrap/composite_constructor_owner.hepta', '477ca1ecd2c831d02f7fc1c144abfb2056d1e6f10b53ebd755fb226cbf3e45bf', 'ba472d16807ece02bb5d65276871326cf9b31006c1dee4bc01ab33fe3cdd1030'),
    ('examples/hia_bootstrap/core_cli/shared_build_report.hepta', '2bcca3c2ae9a1cf0ac3b25bf80999ef38a92f8fbd460a618854e62f2e33bee32', 'e32e4a1b7c681dc980cb58588de49605f0920aede987c7dc52829b1ad7bb1bed'),
    ('examples/hia_bootstrap/core_edit/nominal_constructor_adapter.hepta', '388cc11f774372fe8666ca8176be31f7d115f47d7f984afe00087c825c4d2d36', '7002020033dd62d15f095cdd55d9376550949c72a15480c839c8e4a65a9fd4d7'),
    ('examples/hia_bootstrap/generation_component_identity_catalog.hepta', '2953f61d0cbba17c5b8f5b1c137db6456d680d366a7f25ba1c510e96eb99e2be', 'f656ea0bb0e665eadef93d61e0e9a4841045c38b930bd12182e21b601a9c7f2b'),
    ('examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta', '457d42f96279f14857ff7a2d398e6adf4beef3660dcacc9ae08acce014fe2d71', '8db75012b63512dc4b2938679b96902b2c3c1ab5410753f5592ad894befc13e3'),
    ('examples/hia_bootstrap/generation_lease_owner_runtime_policy.hepta', '97a4513e2a3567b404ea273380d8dfc9b9bf4117c427135884cb8cef3f947cf2', 'd1eb4de3eb34d07072f4d16f466278c1598b7ff7ec6478f8795ae790794fb2e1'),
    ('examples/hia_bootstrap/generation_public_compile_adapter.hepta', 'de852ef682b4482f626542bd1156ac45bd2003f10fd0d5b8baa61c63f0c82404', 'eddd8826e8b6b51296f01cfcc1e7ad3047562bbf3a1e7f88c0957531707f6fac'),
    ('examples/hia_bootstrap/generation_runtime_owned_fusion_packer.hepta', 'd3b8ab15a450f35be0fa11d062452794b4cce169edf43ac4c225572f8a56996b', '31b59a0b53a3ad0b17772638f7e522205c285009bc2b3c8c22dcda6bf971da38'),
    ('examples/hia_bootstrap/generation_sidecar_canonical_future_packer.hepta', '98fecba13c0ba2517fa5ef0986af17ff6a5de0743f87bf1bf9a7abd7120811b6', 'c67e262ac76f4954c480e881b1c721477ee91bb07cd46b54fa9ad6a1a042910e'),
    ('examples/hia_bootstrap/generation_sidecar_generator_capability_owner.hepta', '47887bd4d15442f08309a2e3a947306d6466e6a66744fd471b3929d4543ef360', '01752e491fcedf92a8f13682142aa3feaeb815de8d375e67096a1052c3b64613'),
    ('examples/hia_bootstrap/native_runtime_depot_resource_catalog.hepta', '932283356a43d0d9334c6d4bc238821fb28e8b9c6f6bdbe140c100e8291272dc', '65af0485567e8b26d56ff01ca8a085ca16b7e5ea731954bf99520499beb14a81'),
    ('examples/hia_bootstrap/ndu_package_members.hepta', 'c814ce40983b7b115fa9ce5c741700c81ca078ed693408cd997b9cdb78a090eb', '3db18e5393fdec9eaedeb781bde2674909997016c9ba296a89991d5c2278ee56'),
    ('examples/hia_bootstrap/nominal_constructor_transport_adapters.hepta', '0690cafc81ac86a1497dbae55955c2fe920def3ae199971f07a85525c74c6463', '29c1d90a3d785ec7986fc9c3b5283e7a299dee3c3a0dd0cdb201e4cf77128458'),
    ('examples/hia_bootstrap/nominal_constructor_transport_tail.hepta', 'c20baffea9d334c1cd9ccdabe3be84b2ec57cfd951ffb016c069d53951cf3698', 'ebb78d68f24f96c1153b7fbfc1348e4b14994c50c78b2458fa51df8ee6e04ca9'),
    ('examples/hia_bootstrap/release_stage_background_rank.hiastd', '829d1e11df4e71c58dfda4ee6dc400c5eee836a6c96d540a40353827bf4f0edf', '03f9b7458f03001c282b855fa04ddcb728bae97a6b5b950bb3d513bde9a343a6'),
    ('examples/hia_bootstrap/release_stage_generation_prepare.hiastd', '5ceca91b72a24ee2e7ef7b337a11a9c5d3cf4615fa55f0fe7a8ca03235acce06', 'b32cbe2cd58b0b7a39a7bff46492b5e7c9b5c805e5725c12ebe9974f43e919c4'),
    ('examples/hia_bootstrap/release_stage_generation_root.hiastd', '372ea4e16d9465f70e1251503eb6c95d595263d5076b1418168f55435c20d208', 'c5f20e4523dc59762f5014299ace8281fe0c6cf1ccf1c02fb892bface21f0e8a'),
    ('examples/hia_bootstrap/release_stage_generation_sidecar.hiastd', '2754e95c4e2b6c9e1b0fdf7b565df67a62a907bc027c4e31dc3b63e4668fc40f', 'c38a0f18568fd8a28b8d7983f5350f6d846e4bdcd26ed888de67d1b66cb931d8'),
    ('examples/hia_bootstrap/release_stage_ndu_evaluator.hiastd', '43e966f3b7e73c8822f74033d505aad146665c719542151af7c510f5c4b62e2b', '61cbc90330ee3b53f816e59933b20645a12cefd3f52737589b92e18888e40914'),
    ('examples/hia_bootstrap/source_core_edit_link.hepta', 'f34b4a0028ece21670863a05f44e478500b00b57d8a646f04a01cf665f21127b', '713a53302794f7be63d2a141061d3542d2b6b2f95ac80b06073ad9726946a949'),
    ('tools/hia_generation_canonical_sidecar_native_bridges.S', 'd6df8db7b88414d5d1065f1f7f5c61a83de3d771e60937b5b4d596ed1b020d49', '02b2ac0aabe3542b404fb3e3888298e221bd3b2132d60b427f8f5a93b08720e9'),
    ('tools/hia_generation_public_compile_bridge.S', '73b32c047ac636d3d39f4860199c9ff4dd702f8141fc140202541c496edebcb6', 'a932947df9358124388bdb83f68389ce0e3b32b8acccc1c4d893c17f2185f30e'),
    ('tools/hia_generation_public_prepare_plumbing.S', '5348c5b1080dec51eb404a43ae7a6af4dd1bf526cfda800804de21676cda6e35', '28b79c2d90863a482f576220039906d6203100142b3b4a7c20ac122c5501b31c'),
    ('tools/hia_generation_runtime_publication_env_root_bridge.S', '63e319898d07a40971deba9473e4ffd9a3ea9f5669c448220ea08832ecd79b0f', '94400d159050d655cad2773d561044323bbec026a793c9a423eca10f1cbb5970'),
    ('tools/hia_nominal_constructor.S', '2088f72aa419a0787fb2a348f1e3ae44ce5942ab0efe2e3777b9997bb33e0fbd', 'ab9977c4f1e3e00a8ec6fb8a0cbe6f7e52939359b20069cac4451da2fe3e7c33'),
)
SOURCES = (SELF, SUPPORT, *(name for name, _, _ in TRANSITIONS))
require, pin, canonical = products.require, products.pin, products.canonical


def _identity(raw):
    require(type(raw) is bytes, "complete support bytes are required")
    return len(raw), sha256(raw).hexdigest()


def transform(raw, *, inverse=False):
    """Reconstruct every byte of the sole named support predecessor/successor."""
    require(type(inverse) is bool, "support source direction must be explicit")
    before, after = (CURRENT_PIN, PREVIOUS_PIN) if inverse else (PREVIOUS_PIN, CURRENT_PIN)
    require(_identity(raw) == before, "complete support source endpoint differs")
    require(len(TRANSITIONS) == 31 and len({name for name, _, _ in TRANSITIONS}) == 31,
            "complete support source transition domain differs")
    result = raw
    for name, old, new in TRANSITIONS:
        source, target = (new, old) if inverse else (old, new)
        left = ('"' + name + '":"' + source + '"').encode()
        right = ('"' + name + '":"' + target + '"').encode()
        require(result.count(left) == 1 and result.count(right) == 0,
                "exact support source token differs: " + name)
        result = result.replace(left, right, 1)
    require(_identity(result) == after, "complete support source replay differs")
    return result


def predecessor(raw, read):
    """Read every selected successor source and retain complete old support bytes."""
    identity = _identity(raw)
    require(identity in (PREVIOUS_PIN, CURRENT_PIN), "complete current support source differs")
    if identity == PREVIOUS_PIN:
        return raw, None
    old = transform(raw, inverse=True)
    require(transform(old) == raw, "complete current support roundtrip differs")
    sources = {}
    for name, before, after in TRANSITIONS:
        actual = read(name)
        require(type(actual) is bytes and sha256(actual).hexdigest() == after,
                "complete support successor source differs: " + name)
        sources[name] = {"historical_sha256": before, "actual_current": pin(actual)}
    return old, {
        "schema": "hepta.hia.current-prepare-support-source-transition.v1",
        "path": SUPPORT, "historical_predecessor": pin(old), "actual_current": pin(raw),
        "complete_source_identity_edges": 31, "sources": sources,
        "whole_buffer_inverse_and_forward_verified": True,
        "native_execution_qualification_transferred": False,
        "source_identity_is_execution_qualification": False,
        "current_source_controls_reexecuted": False,
    }


def checked_frozen_reader(frozen, read):
    """Keep the entire original freeze/contract/reference checks executable."""
    require(type(frozen) is FunctionType
            and frozen.__module__ == "tools.hia_current_prepare_source_generation"
            and frozen.__name__ == "capture_frozen_source_generation",
            "explicit complete frozen source reader is required")
    module = sys.modules[frozen.__module__]
    require(frozen.__globals__ is vars(module)
            and module.capture_frozen_source_generation is frozen,
            "complete frozen source reader identity differs")
    raw = read(module.SELF)
    require(raw == module.EXECUTED_SOURCE, "executing complete frozen source reader differs")
    program = ast.parse(raw, filename=str(module.__file__))
    nodes = [node for node in program.body if isinstance(node, ast.FunctionDef)
             and node.name == frozen.__name__]
    require(len(nodes) == 1, "complete frozen source reader is ambiguous")
    original = deepcopy(nodes[0])
    original.name = "capture_source_generation"
    require(sha256(ast.dump(original, include_attributes=False).encode()).hexdigest()
            == FROZEN_READER_AST, "complete original frozen source reader AST differs")
    compiled = compile(program, str(module.__file__), "exec", dont_inherit=True,
                       optimize=sys.flags.optimize)
    codes = [code for code in compiled.co_consts
             if type(code) is CodeType and code.co_name == frozen.__name__]
    require(len(codes) == 1 and codes[0] == frozen.__code__,
            "executing frozen source reader code differs")
    return module


def capture_current_generation(read, report, frozen):
    """Expose actual current captures and a separately named frozen comparison."""
    require(read(SELF) == EXECUTED_SOURCE, "executing support source successor differs")
    module = checked_frozen_reader(frozen, read)
    current = read(SUPPORT)
    previous, relation = predecessor(current, read)
    if relation is None:
        frozen(read, report)
        return
    captures = {}

    def comparison_read(name):
        actual = read(name)
        require(captures.setdefault(name, actual) == actual,
                "complete support source comparison input changed: " + name)
        if name == SUPPORT:
            require(actual == current, "complete support source changed during comparison")
            return previous
        return actual

    historical = {}
    frozen(comparison_read, historical)
    retained = historical["source_generation"]
    selected = deepcopy(retained)
    selected.update(
        schema="hepta.hia.current-prepare-source-generation-inputs.v2",
        retained_frozen_source_comparison={
            "role": "complete original frozen-source comparison only",
            "record": retained, "actual_current_capture": False,
            "current_physical_execution_qualification": False},
        support_source_transition=relation,
        historical_source_substitutions=False,
        predecessor_buffers_used_only_for_named_comparison=True,
    )
    selected["actual_current_inputs"]["native_qualification_inputs"][SUPPORT] = pin(current)
    reference = products.construction(read)
    selected["reference_comparisons"] = {
        "original_construction": module._capture_comparison(
            read, reference, products.RECORDED_SOURCE, 158),
        "previous_physical_replay": module._capture_comparison(
            read, module.retained_physical._REPORT_VALUE,
            module.retained_physical.RECORDED_SOURCE, 162),
    }
    for name, raw in captures.items():
        require(read(name) == raw, "terminal support source comparison input changed: " + name)
    require(read(SUPPORT) == current, "terminal complete support source changed")
    report["source_generation"] = selected
    report["historical_reference_role"] = historical["historical_reference_role"]
