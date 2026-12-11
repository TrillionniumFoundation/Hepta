"""Whole policy predecessors around current physical native preparation.

The original proof-only preparer and all its retained gates stay unchanged.
This explicit layer admits the complete Store and first Prepare admission
successors. Historical evidence reads eleven whole predecessors; physical
capture, publication and terminal readback still describe current files.
"""
from __future__ import annotations
import ast
from copy import deepcopy
import json
from pathlib import Path
from types import CodeType, FunctionType, SimpleNamespace
import sys
ROOT=Path(__file__).resolve().parents[1]
if __package__ in (None,''):
    sys.path.insert(0,str(ROOT))
from tools import hia_native_final_release_prepare as previous
from tools import hia_service_store_release_binding as store
from tools import generate_hia_service_store_admission as store_admission
from tools import hia_prepare_admission_release_successor as prepare_admission
from tools import generate_hia_prepare_admission as prepare_author
from tools import generate_hia_prepare_admission_packer as prepare_packer
SELF='tools/hia_native_final_policy_prepare.py'
MODULE='tools.hia_native_final_policy_prepare'
EXECUTED_SOURCE=Path(__file__).read_bytes()
PREVIOUS_PIN=[26407,"669aee406e9a2ac8f70782c972bff60b1fcf6ad19d46ddd54559977859744e8f"]
RELATION_PINS={
  "docs/HIA_NATIVE_GENERATION_PREPARE_RELEASE_BUILD.json": {
    "after": [
      168312,
      "1d8ae4a136cf069675fdbbac632decd201cbd7248552dcee5b36c9620dc0898c"
    ],
    "before": [
      46547,
      "541c8378dfc210aa0e2c9ac16de63e7873d2fed99880c509b5b20ef93742ec68"
    ]
  },
  "docs/HIA_NATIVE_SERVICE_SLOT_LEASE_RELEASE_BUILD.json": {
    "after": [
      47625,
      "979b86a7ebc3d6bb00bca078be7599b244f58d90dfdacd3ce3ff3dc5943a830e"
    ],
    "before": [
      45106,
      "508978445d7bb7592c6ea6bcb0f0f07b13dd18fd4824ed7e3a3a3f330cc33fbe"
    ]
  },
  "examples/hia_bootstrap/generation_lease_owner_public_generation_packer.hepta": {
    "after": [
      201758,
      "457d42f96279f14857ff7a2d398e6adf4beef3660dcacc9ae08acce014fe2d71"
    ],
    "before": [
      190058,
      "cccdf6df4a9394f0a578ce1203489c77dfe9d364828c553b6ceacdb8db26b301"
    ]
  },
  "examples/hia_bootstrap/generation_lease_owner_public_prepare.hepta": {
    "after": [
      172800,
      "27a2668a28263ad960bde16fd4981f42e483ba5708eebf6ddd2fbf093507048a"
    ],
    "before": [
      157050,
      "dd789894782962f006841e385b3e194e3420c88e75aba38bf25153ff96b0e0b6"
    ]
  },
  "examples/hia_bootstrap/release_stage_generation_prepare.hiastd": {
    "after": [
      44769,
      "5ceca91b72a24ee2e7ef7b337a11a9c5d3cf4615fa55f0fe7a8ca03235acce06"
    ],
    "before": [
      44769,
      "0c67a8e73ae78ef151be5cf50fc6356430e9b9a4f7319461e2c8a71209abc496"
    ]
  },
  "examples/hia_bootstrap/release_stage_service_slot_lease.hiastd": {
    "after": [
      42304,
      "c368d03d3bbb6c7b621772ce1a9e6c3f34abb692fbefe1272af5d01e5555131c"
    ],
    "before": [
      42168,
      "eae445faeb4601228021cd93a63dee698c5860a55aaf3ba00d07aa6fe525b9df"
    ]
  },
  "examples/hia_bootstrap/service_slot_lease_store_packer.hepta": {
    "after": [
      35602,
      "bd93342d782aaace69e33bafdcc7e8a6ccee25f2b7bea4251ff2d103a08412e0"
    ],
    "before": [
      33493,
      "a88f0cc37877fe43b61bb68cb0f6c5dd024fb2dde3d63f2f608d8e67f79d77d8"
    ]
  },
  "examples/hia_bootstrap/service_slot_lease_store_transport.hepta": {
    "after": [
      202371,
      "61923fbc5415378553d2458c748d61b2ddea3691f2696442858919d100b19cdd"
    ],
    "before": [
      191790,
      "f10deac457ffbea9f538fc65b6c5f3e410ef9d5360b11fbb79629935c9682727"
    ]
  },
  "tools/hia_generation_public_prepare_plumbing.S": {
    "after": [
      47616,
      "5348c5b1080dec51eb404a43ae7a6af4dd1bf526cfda800804de21676cda6e35"
    ],
    "before": [
      47616,
      "68e6d4cd918cf7e9dc1b4abee833260091bae67d3b24eda3083a4a8e5f0aeb77"
    ]
  },
  "tools/hia_service_slot_lease_store_unique.S": {
    "after": [
      5634,
      "0fe42fbec77900da6b4945ada55ee1419bd80caca91839a0dc7d597597d3b855"
    ],
    "before": [
      5087,
      "30f9af5b11846faa3d5e3cd11ce714b0e81c2f3a9848eb5e1963c33d47bfa054"
    ]
  }
}
HOST_INPUT_PINS={
  "docs/HIA_SERVICE_STORE_ADMISSION_NATIVE_20261210.json": [
    47049,
    "23c5d42a299f89a950b29c1d0eecf810539cc17266d316993708fb0ecaaedc11"
  ],
  "tests/fixtures/hia_service_store_admission_predecessor.json": [
    41436,
    "89e00bbce6e7718d37530cbadb255c5fe901ac1b2a98c05fe39b56166c794f14"
  ],
  "tests/fixtures/hia_service_store_release_predecessor.json": [
    160798,
    "88e677562ede9b5099c67b7df7b186dfafb21817c53f9de06b1b4cd930fab090"
  ],
  "tests/test_hia_prepare_admission.py": [
    18917,
    "6e6c456509341f69616f8228eff20ca72414f3ac2433b8efe365670bf98ae27a"
  ],
  "tests/test_hia_prepare_admission_release.py": [
    17258,
    "ba3692f70e6b6c4edbd7da8d22d8ebcf9010e02e9e3cb386e50be5cf819394e0"
  ],
  "tests/test_hia_service_store_admission.py": [
    15217,
    "311d4b32a39906da52764e2a0c68c3b95f920a4caca7f48799380a13ddda6b10"
  ],
  "tests/test_hia_service_store_release_binding.py": [
    6511,
    "d2ea5b36937ed3f0a817ea96c5d70ccb30ecc5325e40f5589b2154cf5e9172ad"
  ],
  "tools/generate_hia_prepare_admission.py": [
    12094,
    "f455bd634abb78d36cdec17a56ad26e22454852f0dff1c955454f1df7d5b0e19"
  ],
  "tools/generate_hia_prepare_admission_packer.py": [
    4092,
    "104ad27f6b175c7a4cefe9a4679cfcf72c8160cc9028f5a5d2514cedde352b49"
  ],
  "tools/generate_hia_prepare_admission_release.py": [
    824,
    "f48f2ecf7996f8fe8188e383c3953844fdd5e009b645748e83b770ed1d828ac0"
  ],
  "tools/generate_hia_service_store_admission.py": [
    15540,
    "6b32a634f504cc6c8933a2a4f9d741edc1fb3f1346171bcac5ea279932cdae6f"
  ],
  "tools/hia_prepare_admission_release_successor.py": [
    17011,
    "c9ba7609665e6cc4bb35b094dd20ec735a29153bf0afadc34523602bd741d97a"
  ],
  "tools/hia_service_store_release_binding.py": [
    13441,
    "001e61391e51e0844aa3ef93502aba8d16b3878585fbc218d7ccc883b13b183a"
  ]
}
ENTRYPOINT_PINS={
  "tools/hia_native_final_native_prepare.py": [
    5435,
    "88bfa4eb300ae4bb2ae2bffec78f0890948118b6fd71de68326c958db7bb109c"
  ],
  "tools/hia_native_final_source_derivation.py": [
    11090,
    "30e5441ebfe71d867e9350c84f9c8af03c0f973a47698cba28751da1f326d6d8"
  ]
}
POLICY_PATHS=tuple(sorted(RELATION_PINS))
PROOF=previous.PROOF
CURRENT_PATHS=tuple(sorted((*POLICY_PATHS,PROOF.RECIPE)))
GRAPH_PATHS={'proof':PROOF.RECIPE,
             'generation_prepare':prepare_admission.GRAPH,
             'service_slot_lease':store.RECIPE}
SOURCES=tuple(dict.fromkeys((*previous.PROOF_SOURCES,SELF,
                            *HOST_INPUT_PINS,*POLICY_PATHS,*ENTRYPOINT_PINS)))
# Existing final selectors capture this explicitly named complete source set.
PROOF_SOURCES=SOURCES
require,pin=previous.require,previous.pin
Capture,HISTORY,LOADED=previous.Capture,previous.HISTORY,previous.LOADED
POLICY_MODULES=(store,store_admission,prepare_admission,prepare_author,prepare_packer)

def checked_previous():
    require(sys.modules.get(previous.__name__) is previous,
            'complete predecessor preparation module identity differs')
    raw=Path(previous.__file__).read_bytes()
    require(pin(raw)==tuple(PREVIOUS_PIN) and previous.EXECUTED_SOURCE==raw,
            'complete proof-only preparation source differs')
    require((ROOT/SELF).read_bytes()==EXECUTED_SOURCE,
            'executing whole-policy preparer differs')
    parsed=ast.parse(raw)
    compiled=compile(raw,str(Path(previous.__file__).resolve()),'exec',
                     dont_inherit=True,optimize=sys.flags.optimize)
    codes={node.co_name:node for node in compiled.co_consts if type(node)is CodeType}
    for node in parsed.body:
        if isinstance(node,ast.FunctionDef):
            actual=vars(previous).get(node.name)
            require(type(actual)is FunctionType and actual.__globals__ is vars(previous)
                    and LOADED._code_shape(actual.__code__)==LOADED._code_shape(codes[node.name]),
                    'complete predecessor function differs: '+node.name)
        elif isinstance(node,ast.ClassDef):
            actual=vars(previous).get(node.name)
            methods={item.co_name:item for item in codes[node.name].co_consts
                     if type(item)is CodeType}
            require(type(actual)is type and actual.__module__==previous.__name__
                    and actual.__bases__==(object,),
                    'complete predecessor class differs: '+node.name)
            for method in node.body:
                if isinstance(method,ast.FunctionDef):
                    selected=vars(actual).get(method.name)
                    require(type(selected)is FunctionType
                            and selected.__globals__ is vars(previous)
                            and LOADED._code_shape(selected.__code__)==
                                LOADED._code_shape(methods[method.name]),
                            'complete predecessor method differs: '+node.name+'.'+method.name)
    require(len(POLICY_PATHS)==10 and len(CURRENT_PATHS)==11
            and set(prepare_admission.NATIVE_PATHS)<=set(POLICY_PATHS)
            and set(POLICY_PATHS)-set(prepare_admission.NATIVE_PATHS)==
                {store_admission.SOURCE,store_admission.PACKER,
                 store_admission.ADAPTER,store.METADATA,store.RECIPE},
            'whole registered policy domain differs')
    return raw

def _checked_policy_module(module,read):
    namespace=dict(vars(previous),PINNED=dict(previous.PINNED,**HOST_INPUT_PINS))
    checked=FunctionType(previous._checked_module.__code__,namespace,
                         previous._checked_module.__name__,previous._checked_module.__defaults__)
    return checked(module,read)

def _selected_source(name,changes=(),*,kind=ast.FunctionDef):
    """Recover the entire unchanged predecessor after every explicit edit."""
    raw=checked_previous().decode()
    nodes=[node for node in ast.parse(raw).body if isinstance(node,kind) and node.name==name]
    require(len(nodes)==1,'one complete predecessor body required: '+name)
    original=ast.get_source_segment(raw,nodes[0])
    require(original is not None,'complete predecessor source span is missing')
    selected=original
    for before,after,count in changes:
        require(selected.count(before)==count,'complete source edit preimage differs: '+name)
        selected=selected.replace(before,after)
    restored=selected
    for before,after,count in reversed(changes):
        require(restored.count(after)==count,'complete source edit inverse differs: '+name)
        restored=restored.replace(after,before)
    require(restored==original
            and ast.dump(ast.parse(restored),include_attributes=False)==
                ast.dump(ast.parse(original),include_attributes=False),
            'whole predecessor source and AST inverse differ: '+name)
    return selected


# Exact complete-byte successor; the original ENTRYPOINT_PINS remain authoritative.
CANONICAL_COLD_ENTRYPOINT = 'tools/hia_native_final_native_prepare.py'
CANONICAL_COLD_ENTRYPOINT_PIN = (6027, '6d1cf1ef9fe03b60af5ffc74bc8d54061845729f2a7f8f3ef556041d53f4d2f1')
CANONICAL_COLD_ENTRYPOINT_EDIT = (
    b'    edits=(\n        (\'from tools.hia_public_typed_source_profile import generate\',\n         \'from tools.hia_native_final_source_profile import generate\',1),\n        (\'module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])\',\n         \'module("u64-c2-construction-check", "tools.hia_native_final_source_profile", ["--source", str(source)])\',1))\n',
    b'    edits=(\n        (\'from tools.hia_public_typed_source_profile import generate\',\n         \'from tools.hia_native_final_source_profile import generate\',1),\n        (\'module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])\',\n         \'module("u64-c2-construction-check", "tools.hia_native_final_source_profile", ["--source", str(source)])\',1),\n        # The final domain admits exact canonical bytes, including key order.\n        # Keep the original writer for every other preparation artifact.\n        (\'write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)\',\n         \'from tools.hia_native_final_source_profile import canonical as _final_cold_canonical, inverse_cold as _final_cold_inverse\\n\'\n         \'_final_cold_bytes = _final_cold_canonical(source_files)\\n\'\n         \'_final_cold_inverse(_final_cold_bytes)\\n\'\n         \'(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").write_bytes(_final_cold_bytes)\',1))\n',
)


# Complete-byte successor for idempotent cold/catalog author selection.
IDEMPOTENT_WRITE_ENTRYPOINT_PIN = (6852, 'a50b51fad3f0329958e67673d800e12616315a3af4f2f0c97167b9802790e5ef')
IDEMPOTENT_WRITE_ENTRYPOINT_EDITS = (
    (b'from tools import hia_native_final_policy_prepare as release\n',
     b'from tools import hia_native_final_policy_prepare as release\nfrom tools import hia_native_final_worker_sources as worker_sources\n'),
    (b'\nTYPED_SOURCES=tuple(dict.fromkeys((*previous.TYPED_SOURCES,*selected.SOURCES,SELF,*selected.ADDITIONS,*release.PROOF_SOURCES)))\nSOURCES=tuple(dict.fromkeys((*previous.SOURCES,*selected.SOURCES,SELF,*release.PROOF_SOURCES)))\n',
     b'\nTYPED_SOURCES=tuple(dict.fromkeys((*previous.TYPED_SOURCES,*selected.SOURCES,SELF,*selected.ADDITIONS,*release.PROOF_SOURCES,*worker_sources.SOURCES)))\nSOURCES=tuple(dict.fromkeys((*previous.SOURCES,*selected.SOURCES,SELF,*release.PROOF_SOURCES,*worker_sources.SOURCES)))\n'),
    (b'    edits=(\n        (\'from tools.hia_public_typed_source_profile import generate\',\n         \'from tools.hia_native_final_source_profile import generate\',1),\n        (\'module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])\',\n         \'module("u64-c2-construction-check", "tools.hia_native_final_source_profile", ["--source", str(source)])\',1),\n        # The final domain admits exact canonical bytes, including key order.\n        # Keep the original writer for every other preparation artifact.\n        (\'write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)\',\n         \'from tools.hia_native_final_source_profile import canonical as _final_cold_canonical, inverse_cold as _final_cold_inverse\\n\'\n         \'_final_cold_bytes = _final_cold_canonical(source_files)\\n\'\n         \'_final_cold_inverse(_final_cold_bytes)\\n\'\n         \'(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").write_bytes(_final_cold_bytes)\',1))\n',
     b'    edits=(\n        (\'from tools.hia_public_typed_source_profile import generate\',\n         \'from tools.hia_native_final_source_profile import generate\',1),\n        (\'module("u64-c2-construction-check", "tools.hia_public_typed_source_profile", ["--source", str(source)])\',\n         \'module("u64-c2-construction-check", "tools.hia_native_final_source_profile", ["--source", str(source)])\',1),\n        # The final domain admits exact canonical bytes, including key order.\n        # Keep the original writer for every other preparation artifact.\n        (\'write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)\',\n         \'from tools.hia_native_final_source_profile import canonical as _final_cold_canonical, inverse_cold as _final_cold_inverse\\n\'\n         \'_final_cold_bytes = _final_cold_canonical(source_files)\\n\'\n         \'_final_cold_inverse(_final_cold_bytes)\\n\'\n         \'if (source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").read_bytes() != _final_cold_bytes:\\n\'\n         \'    (source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json").write_bytes(_final_cold_bytes)\',1),\n        (\'module("worker-native-authority", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path)])\',\n         \'module("worker-native-authority", "tools.hia_native_final_worker_sources", ["--native-source-authority", str(authority_path)])\',1),\n        (\'module("worker-native-authority-check", "tools.generate_hia_native_worker_sources", ["--native-source-authority", str(authority_path), "--check"])\',\n         \'module("worker-native-authority-check", "tools.hia_native_final_worker_sources", ["--native-source-authority", str(authority_path), "--check"])\',1))\n'),
)

def entrypoint_predecessor(name,raw):
    require(name in ENTRYPOINT_PINS and type(raw)is bytes,
            'registered complete producer entrypoint required')
    if name==CANONICAL_COLD_ENTRYPOINT and pin(raw)==IDEMPOTENT_WRITE_ENTRYPOINT_PIN:
        selected_raw=raw
        for before,after in reversed(IDEMPOTENT_WRITE_ENTRYPOINT_EDITS):
            require(raw.count(after)==1,'complete idempotent producer edit is not unique')
            raw=raw.replace(after,before,1)
        require(pin(raw)==CANONICAL_COLD_ENTRYPOINT_PIN,
                'complete canonical producer predecessor differs')
        replay=raw
        for before,after in IDEMPOTENT_WRITE_ENTRYPOINT_EDITS:
            require(replay.count(before)==1,'complete idempotent producer preimage is not unique')
            replay=replay.replace(before,after,1)
        require(replay==selected_raw,'complete idempotent producer source forward replay differs')
    current_raw=raw
    if name==CANONICAL_COLD_ENTRYPOINT and pin(raw)==CANONICAL_COLD_ENTRYPOINT_PIN:
        original_edit,current_edit=CANONICAL_COLD_ENTRYPOINT_EDIT
        require(raw.count(current_edit)==1,
                'complete canonical producer edit is not unique')
        raw=raw.replace(current_edit,original_edit,1)
        require(raw.count(original_edit)==1 and raw.replace(original_edit,current_edit,1)==current_raw,
                'complete canonical producer source inverse differs')
    before=b'from tools import hia_native_final_release_prepare as release'
    after=b'from tools import hia_native_final_policy_prepare as release'
    require(raw.count(after)==1 and raw.count(before)==0,
            'current producer must select the explicit whole-policy layer')
    old=raw.replace(after,before,1)
    require(pin(old)==tuple(ENTRYPOINT_PINS[name]) and old.replace(before,after,1)==raw,
            'complete original producer entrypoint inverse differs')
    return old

def store_batch_program():
    """Run the whole original context once, then each unchanged path guard."""
    _checked_policy_module(store,lambda name:(ROOT/name).read_bytes())
    raw=Path(store.__file__).read_text()
    nodes=[n for n in ast.parse(raw).body if isinstance(n,ast.FunctionDef) and n.name=='predecessor']
    require(len(nodes)==1,'complete Store predecessor function differs')
    original=ast.get_source_segment(raw,nodes[0])
    require(original is not None,'complete Store predecessor source is missing')
    header='def predecessor(path,raw,root=ROOT):'
    require(original.count(header)==1,'complete Store predecessor signature differs')
    start=original.index('    need(path in originals_by_path')
    tail=original[start:]
    first='    if raw==old_raw:return old_raw'
    last='    return old_raw'
    require(tail.count(first)==1 and tail.count(last)==1,
            'complete original Store early/final returns differ')
    body=tail.replace(first,
        '    if raw==old_raw:\n        results[path]=old_raw\n        continue',1)
    body=body.replace(last,'    results[path]=old_raw',1)
    replacement='    results={}\n    for path,raw in current.items():\n'+''.join(
        '    '+line if line.strip() else line for line in body.splitlines(keepends=True))
    if not replacement.endswith('\n'):
        replacement+='\n'
    replacement+='    return results'
    selected=original[:start]+replacement
    selected=selected.replace(header,'def all_predecessors(current,root=ROOT):',1)
    restored=selected.replace('def all_predecessors(current,root=ROOT):',header,1)
    require(restored.count(replacement)==1,'complete Store batch inverse span differs')
    restored=restored.replace(replacement,tail,1)
    require(restored==original and ast.dump(ast.parse(restored),include_attributes=False)==
            ast.dump(ast.parse(original),include_attributes=False),
            'whole original Store function and AST inverse differ')
    return selected

def store_predecessors(current,root):
    paths={store_admission.SOURCE,store_admission.PACKER,store_admission.ADAPTER,
           store.METADATA,store.RECIPE}
    require(type(current)is dict and set(current)==paths,
            'all five complete Store current inputs are required')
    namespace=dict(vars(store))
    exec(compile(store_batch_program(),'<whole-store-predecessor-batch>','exec'),namespace)
    result=namespace['all_predecessors'](current,root)
    require(type(result)is dict and set(result)==paths,
            'complete Store predecessor result domain differs')
    return result

class PolicyReader(previous.ProofReader):
    """Actual descriptors plus eleven registered, whole historical buffers."""
    def __init__(self,root=ROOT,read=None):
        checked_previous()
        self.policy_namespaces=[]
        self.policy_captures={}
        self.current_files={}
        self.previous_files={}
        super().__init__(root,read)
        for name in SOURCES:
            raw=self.physical.read(name)
            require(self.take(name)==raw,
                    'policy callback differs from actual physical bytes: '+name)
            if name in HOST_INPUT_PINS:
                require(pin(raw)==tuple(HOST_INPUT_PINS[name]),
                        'complete policy support input differs: '+name)
            elif name in ENTRYPOINT_PINS:
                entrypoint_predecessor(name,raw)
            elif name==SELF:
                require(raw==EXECUTED_SOURCE,'current policy selection source differs')
            self.policy_captures[name]=raw
        for module in POLICY_MODULES:
            _checked_policy_module(module,self.physical.read)
            self.policy_namespaces.append((module,HISTORY._namespace(module)))
        self.current_files[PROOF.RECIPE]=self.current
        self.previous_files[PROOF.RECIPE]=self.previous
        for name in POLICY_PATHS:
            require(pin(self.policy_captures[name])==tuple(RELATION_PINS[name]['after']),
                    'current policy endpoint is not the complete registered successor: '+name)
        store_current={name:self.policy_captures[name] for name in POLICY_PATHS
                       if name not in prepare_admission.NATIVE_PATHS}
        store_old=store_predecessors(store_current,self.root)
        for name in POLICY_PATHS:
            raw=self.policy_captures[name]
            old=(prepare_admission.predecessor(name,raw)
                 if name in prepare_admission.NATIVE_PATHS else store_old[name])
            require(type(old)is bytes and pin(old)==tuple(RELATION_PINS[name]['before'])
                    and old!=raw,'complete policy predecessor differs: '+name)
            self.current_files[name],self.previous_files[name]=raw,old
        checked_preimages(self.current_files,self.previous_files)
        self.verify()

    def verify(self):
        super().verify()
        for module,before in self.policy_namespaces:
            require(sys.modules.get(module.__name__) is module,
                    'policy relationship module was replaced')
            HISTORY._verify_namespace(module,before)
        for name,raw in self.policy_captures.items():
            require(self.take(name)==raw,
                    'terminal policy callback differs from actual complete bytes: '+name)
        self.physical.verify()

    def read(self,name):
        actual=self.take(name)
        if name in self.current_files:
            require(actual==self.current_files[name],
                    'physical current policy bytes changed: '+name)
            self.verify()
            return self.previous_files[name]
        return actual

    def forward_graph(self,stage,raw):
        require(stage in GRAPH_PATHS,'registered policy graph required')
        name=GRAPH_PATHS[stage]
        require(raw==self.previous_files[name],
                'retained author did not reproduce the complete registered graph')
        if stage=='proof':
            result=PROOF.forward(raw,self.physical.read)
        elif stage=='generation_prepare':
            result=prepare_admission.graph_forward(raw)
        else:
            result=store.graph_forward(self.root)
        require(result==self.current_files[name],
                'policy author did not reproduce the actual complete current graph')
        self.verify()
        return result

    def record(self):
        self.verify()
        return {'schema':'hepta.hia.native-final-whole-policy-selection.v1',
            'paths':{name:{'actual_current':dict(zip(('bytes','sha256'),pin(self.current_files[name]))),
                           'historical_predecessor':dict(zip(('bytes','sha256'),pin(self.previous_files[name])))}
                     for name in CURRENT_PATHS},
            'registered_whole_predecessors':11,
            'original_evidence_checks_preserved':True,
            'actual_physical_source_capture_rewritten':False,
            'historical_buffers_written_to_current_source':False,
            'historical_qualification_transferred':False,
            'native_execution_claimed':False,
            'whole_cold_qualified':False,'whole_native_delivery_qualified':False}

def checked_preimages(current,old):
    require(type(current)is dict and type(old)is dict
            and set(current)==set(old)==set(CURRENT_PATHS),
            'copied fixture requires exactly eleven complete registered buffers')
    for name in CURRENT_PATHS:
        if name==PROOF.RECIPE:
            require(PROOF.pin(current[name])==PROOF.CONSTANTS['graph_after']
                    and PROOF.pin(old[name])==PROOF.CONSTANTS['graph_before'],
                    'copied proof buffers differ from both complete registered endpoints')
        else:
            require(pin(current[name])==tuple(RELATION_PINS[name]['after'])
                    and pin(old[name])==tuple(RELATION_PINS[name]['before']),
                    'copied policy buffers differ from both complete registered endpoints: '+name)
        require(current[name]!=old[name],'registered copied policy difference is empty')
    return True

def bridge_program():
    changes=(
      ("if stage == 'proof':","if stage in GRAPH_PATHS:",2),
      ('raw == selected.current','raw == selected.current_files[GRAPH_PATHS[stage]]',1),
      ('raw = selected.previous','raw = selected.previous_files[GRAPH_PATHS[stage]]',1),
      ('result == selected.previous','result == selected.previous_files[GRAPH_PATHS[stage]]',1),
      ('result = PROOF.forward(result, selected.physical.read)',
       'result = selected.forward_graph(stage,result)',1),
      ('result == selected.current','result == selected.current_files[GRAPH_PATHS[stage]]',1))
    return _selected_source('bridge_view',changes)

def copied_fixture_program():
    original=_selected_source('CopiedFixture',kind=ast.ClassDef)
    start=original.index('\n            target = self.destination / PROOF.RECIPE')+1
    end=original.index('\n            self.fixture_capture = _capture_copy',start)+1
    # Retain the entire original descriptor write, inside its original try.
    block=original[start:end]
    require(block.startswith('            target =')
            and block.endswith('                os.close(fd)\n'),
            'complete original descriptor replacement span differs')
    loop='            for policy_name in sorted(self.current):\n'+''.join(
        '    '+line if line.strip() else line for line in
        block.replace('PROOF.RECIPE','policy_name').replace('self.previous','self.previous[policy_name]').splitlines(keepends=True))
    changes=(
      ("require(PROOF.pin(current) == PROOF.CONSTANTS['graph_after']\n"
       "                and PROOF.pin(previous) == PROOF.CONSTANTS['graph_before'],",
       "require(checked_preimages(current,previous),",1),
      ("require(PROOF.RECIPE in self.names, 'copied source lacks the complete proof graph')",
       "require(set(current)<=set(self.names), 'copied source lacks a complete registered policy')",1),
      ("require(self.source_capture.rows[PROOF.RECIPE][0] == current,",
       "require(all(self.source_capture.rows[name][0]==raw for name,raw in current.items()),",1),
      ("self.previous if historical and name == PROOF.RECIPE else source",
       "self.previous[name] if historical and name in self.previous else source",1),
      (block,loop,1),
      ("different == [PROOF.RECIPE]","different == sorted(self.current)",1),
      ('Bind all source/copy files around the one complete proof replacement.',
       'Bind every file around exactly eleven registered complete policy replacements.',1))
    return _selected_source('CopiedFixture',changes,kind=ast.ClassDef)

def _policy_namespaces():
    rows=previous._namespace_snapshot()
    for module in POLICY_MODULES:
        _checked_policy_module(module,lambda name:(ROOT/name).read_bytes())
        rows.append((module,HISTORY._namespace(module)))
    return rows

def _previous_view():
    """Retain complete original function code with private, explicit bindings."""
    checked_previous()
    namespace=dict(vars(previous),MODULE=MODULE,ProofReader=PolicyReader,
                   PROOF_SOURCES=SOURCES,GRAPH_PATHS=GRAPH_PATHS,
                   checked_preimages=checked_preimages,
                   _namespace_snapshot=_policy_namespaces)
    for name,value in vars(previous).items():
        if type(value)is FunctionType and value.__globals__ is vars(previous):
            selected=FunctionType(value.__code__,namespace,name,value.__defaults__,value.__closure__)
            selected.__kwdefaults__=value.__kwdefaults__
            selected.__annotations__=value.__annotations__.copy()
            namespace[name]=selected
            require(LOADED._code_shape(selected.__code__)==LOADED._code_shape(value.__code__),
                    'whole retained preparation function code differs')
    namespace['_namespace_snapshot']=_policy_namespaces
    exec(compile(bridge_program(),'<whole-policy-bridge-view>','exec'),namespace)
    exec(compile(copied_fixture_program(),'<whole-policy-complete-copied-fixture>','exec'),namespace)
    changes=(('CopiedFixture(root, fixture, selected.current, selected.previous)',
              'CopiedFixture(root, fixture, selected.current_files, selected.previous_files)',1),)
    exec(compile(_selected_source('run_borrowed',changes),
                 '<whole-policy-complete-borrowed-controls>','exec'),namespace)
    return SimpleNamespace(**namespace)

def historical_reader(read,*,root=ROOT):
    selected=PolicyReader(root,read)
    def retained(name):
        return selected.read(name)
    selected.verify()
    return retained

def bridge_view():
    return _previous_view().bridge_view()

def binding_view(selected_bridge=None):
    return _previous_view().binding_view(selected_bridge)

def native_bridge_view():
    return _previous_view().native_bridge_view()

def common_native_view():
    return _previous_view().common_native_view()

def bridge_derivation_view():
    return _previous_view().bridge_derivation_view()

def prepare(root=ROOT,*,write=False):
    selected=PolicyReader(root)
    try:
        result=_previous_view().prepare(root,write=write)
        return dict(result,native_final_policy_selection=selected.record())
    finally:
        selected.verify()

def run_borrowed(root=ROOT,*,suite='borrowed'):
    selected=PolicyReader(root)
    try:
        result=_previous_view().run_borrowed(root,suite=suite)
        require(result['copied_fixture_custody']['changed_paths']==list(CURRENT_PATHS),
                'complete original borrowed fixture differs from eleven registered paths')
        return dict(result,native_final_policy_selection=selected.record())
    finally:
        selected.verify()

def main():
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--write',action='store_true')
    parser.add_argument('--suite',choices=('borrowed',))
    args=parser.parse_args()
    require(not(args.write and args.suite),'historical controls never write current sources')
    result=run_borrowed(args.root,suite=args.suite) if args.suite else prepare(args.root,write=args.write)
    print(json.dumps(result,sort_keys=True),flush=True)

if __name__=='__main__':
    main()
