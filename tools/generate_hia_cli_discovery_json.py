"""Author a complete HIA capabilities/opcode-catalog JSON semantic component.

This file is authoring only. Runtime selection, version filtering, ordering,
JSON construction and SHA-256 are HIA. No final JSON or catalog digest is stored.
The existing CLI parser/formatter remain unchanged; JSON selection is explicit.
"""
from __future__ import annotations
import ast
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import struct
import sys

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT
if __package__ in {None, ''}:
    sys.path.insert(0,str(ROOT))
TARGET=ROOT/'examples/hia_bootstrap/cli_discovery_json.hepta'
STANDALONE_CAPABILITIES = ROOT / 'examples/hia_bootstrap/core_cli/capabilities.hepta'
from hepta import cli
from hepta import hia_opcodes as original
from hepta.hia_schema import PRIMITIVE_PROFILES
from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder,compact_authoring_cfg,total_scalar_functions
from tools.generate_hia_sha256 import source_program as sha_source
from tools.hia_build_profiles_source import DATA_SOURCES, build_profiles_from_source
# Exact R20 authoring helper is private to this component. The retained
# streaming-SHA owner and its generator keep their current baseline bytes.
STREAM_WORD_HELPERS = r'''
def get(w:mutbuf, index:u64) -> u64:
    value = byte(w, index)
    value = value | (byte(w, index + 1) << 8)
    value = value | (byte(w, index + 2) << 16)
    value = value | (byte(w, index + 3) << 24)
    value = value | (byte(w, index + 4) << 32)
    value = value | (byte(w, index + 5) << 40)
    value = value | (byte(w, index + 6) << 48)
    value = value | (byte(w, index + 7) << 56)
    return value

def put(w:mutbuf, index:u64, value:u64) -> u64:
    store(w, index, value & 255)
    store(w, index + 1, (value >> 8) & 255)
    store(w, index + 2, (value >> 16) & 255)
    store(w, index + 3, (value >> 24) & 255)
    store(w, index + 4, (value >> 32) & 255)
    store(w, index + 5, (value >> 40) & 255)
    store(w, index + 6, (value >> 48) & 255)
    store(w, index + 7, (value >> 56) & 255)
    return 0
'''

# Current discovery owns its complete fixed workspace before invoking these
# helpers. All eight-byte cells are in-bounds, including their high bytes.
DISCOVERY_WORD_HELPERS = r'''
def get(w:mutbuf, index:u64) -> u64:
    return word_load(w, index)

def put(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value)
    return 0

def sha_get32(w:mutbuf, index:u64) -> u64:
    return word_load(w, index) & 4294967295

def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value & 4294967295)
    return 0
'''

MAGIC=int.from_bytes(b'HCLJSON1','little')
WORK_BYTES=131072
TABLE_BASE=4096
STACK_BASE=32768
JSON_BASE=65536
JSON_BYTES=65536
COUNT_AT=2048
RAW_HASH=1152
HEX_HASH=1184
DEPENDENCIES=('hepta/cli.py','hepta/hia_opcodes.py','hepta/hia_schema.py',
              'tools/generate_hia_selfhost.py','tools/generate_hia_sha256.py',
              'hepta/hia_agent_assembly.py',
              'hepta/hia_core_api.py', 'hepta/hia_agent_contract_profile.py',
              'hepta/hia_loaded_source.py', 'hepta/hia_native_admission_io.py',
              'docs/HIA_AGENT_NATIVE_CONTRACT_PROFILE.json',
              'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')

class Array:
    def __init__(self,items,sort=False):self.items=items;self.sort=sort
class Marker:
    def __init__(self,kind,items=()):self.kind=kind;self.items=items

class Table:
    def __init__(self):self.nodes=[];self.intern={}
    def add(self,kind,flags,data):
        signature=(kind,flags,data)
        if signature in self.intern:return self.intern[signature]
        index=len(self.nodes)+1
        self.nodes.append((kind,flags,data));self.intern[signature]=index
        return index
    def node(self,value):
        if value is None:return self.add(0,0,0)
        if type(value)is bool:return self.add(1,0,int(value))
        if type(value)is int:
            if not 0 <= value < (1 << 64):
                raise ValueError('discovery integer must be an unsigned 64-bit value')
            return self.add(2 if value < 65536 else 10,0,value)
        if type(value)is str:
            raw=value.encode('ascii')
            return self.add(3,0,raw)
        if isinstance(value,Array):
            children=tuple((self.node(item),since) for item,since in value.items)
            return self.add(4,int(value.sort),children)
        if isinstance(value,Marker):
            return self.add(value.kind,0,tuple(self.node(x) for x in value.items))
        if type(value)in(list,tuple):
            return self.node(Array([(x,1) for x in value]))
        if type(value)is dict:
            return self.add(5,0,tuple((self.node(k),self.node(v)) for k,v in value.items()))
        raise TypeError(type(value))
    def encode(self):
        offset=TABLE_BASE+len(self.nodes)*8
        payload=bytearray();headers=[]
        for kind,flags,data in self.nodes:
            n=0;value=0;extra=0
            if kind in(0,1,2):value=data
            else:
                value=offset+len(payload)
                if kind==3:
                    n=len(data);payload.extend(data)
                elif kind==4:
                    n=len(data)
                    for child,since in data:payload.extend(struct.pack('<HBB',child,since,0))
                elif kind==5:
                    n=len(data)
                    for key,child in data:payload.extend(struct.pack('<HH',key,child))
                elif kind in(6,7,8):
                    n=len(data)
                    for child in data:payload.extend(struct.pack('<H',child))
                elif kind==9:
                    value=HEX_HASH;n=64
                elif kind==10:
                    n=8;payload.extend(struct.pack('<Q',data))
                else:raise ValueError(kind)
            headers.append(struct.pack('<BBHHH',kind,flags,value,n,extra))
        return b''.join(headers)+payload

def metadata_domain(schema_version=None):
    maximum=len(PRIMITIVE_PROFILES) if schema_version is None else schema_version
    if (type(maximum) is not int or maximum not in (8,9)
            or tuple(PRIMITIVE_PROFILES) != tuple('hepta.hia.program.v'+str(i)
                                                 for i in range(1,len(PRIMITIVE_PROFILES)+1))
            or maximum>len(PRIMITIVE_PROFILES)):
        raise ValueError('explicit reviewed eight/nine-schema metadata domain required')
    profiles={name:profile for i,(name,profile) in enumerate(PRIMITIVE_PROFILES.items(),1)
              if i<=maximum}
    opcodes=tuple(spec for spec in original.OPCODES.values() if spec.since<=maximum)
    return profiles,opcodes


# Fixed installation labels; the projector has no caller-selectable profile.
_CAPABILITY_DEFAULTS = {'agent-extended-v1': 'native', 'native-c703-v1': 'auto'}
_CAPABILITY_NAMES = frozenset((
    'BUILD_TARGETS', 'HIA_BUILD_BACKENDS', '_default_build_backend', 'extended_contract',
    'build_profiles',
))


def _capability_assignment(tree, name):
    declarations = [node for node in tree.body if isinstance(node, ast.Assign)
                    and any(isinstance(target, ast.Name) and target.id == name
                            for target in node.targets)]
    if (len(declarations) != 1 or len(declarations[0].targets) != 1
            or not isinstance(declarations[0].targets[0], ast.Name)):
        raise ValueError('one literal capability source binding required: ' + name)
    return declarations[0].value


def _capability_function_body(node):
    if (not isinstance(node, ast.FunctionDef) or node.decorator_list or node.returns is not None
            or node.args.posonlyargs or node.args.args or node.args.kwonlyargs
            or node.args.vararg is not None or node.args.kwarg is not None
            or node.args.defaults or node.args.kw_defaults
            or getattr(node, 'type_params', ())):
        raise ValueError('unsupported capability function signature')
    body = node.body
    if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
            and type(body[0].value.value) is str:
        body = body[1:]
    return body


def _capability_ast_equal(actual, expected):
    return ast.dump(actual, include_attributes=False) == ast.dump(expected, include_attributes=False)



def _check_capability_module_bindings(tree, allowed):
    """Admit exact source declarations, not another module-level assignment."""
    accepted = {node for node in allowed.values() if node is not None}
    def bind(name):
        if name in allowed:
            raise ValueError('unsupported module capability binding: ' + name)
    def visit(node):
        if node in accepted:
            return
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bind(node.name)
            # Definition headers execute here; their bodies have another scope.
            headers = list(node.decorator_list)
            if isinstance(node, ast.ClassDef):
                headers += list(node.bases) + [item.value for item in node.keywords]
            else:
                headers += list(node.args.defaults)
                headers += [item for item in node.args.kw_defaults if item is not None]
                headers += [item.annotation for item in (
                    *node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs,
                    *(() if node.args.vararg is None else (node.args.vararg,)),
                    *(() if node.args.kwarg is None else (node.args.kwarg,)),
                ) if item.annotation is not None]
                if node.returns is not None:
                    headers.append(node.returns)
            for item in headers:
                visit(item)
            return
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            for alias in node.names:
                if alias.name == '*':
                    raise ValueError('unsupported module capability binding: *')
                bind(alias.asname or (alias.name.split('.')[0]
                                     if isinstance(node, ast.Import) else alias.name))
            return
        if isinstance(node, ast.Lambda):
            for item in (*node.args.defaults, *node.args.kw_defaults):
                if item is not None:
                    visit(item)
            return
        if isinstance(node, ast.comprehension):
            # The iteration target is local; named expressions in inputs and
            # filters still bind their enclosing scope and are checked.
            visit(node.iter)
            for item in node.ifs:
                visit(item)
            return
        if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            bind(node.id)
        if isinstance(node, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar)):
            bind(node.name)
        if isinstance(node, ast.MatchMapping):
            bind(node.rest)
        for child in ast.iter_child_nodes(node):
            visit(child)
    visit(tree)


def _current_capability_bindings(tree, capfn, actions):
    """Validate known source forms; read only the fixed installed data owner."""
    capabilities = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                    and node.name == "agent_capabilities"]
    if len(capabilities) != 1 or capabilities[0] is not capfn:
        raise ValueError("one current capability function required")
    declared_actions = ast.literal_eval(_capability_assignment(tree, "HIA_AGENT_ACTIONS"))
    if (type(declared_actions) is not tuple or not declared_actions
            or any(type(item) is not str or not item for item in declared_actions)
            or len(declared_actions) != len(set(declared_actions)) or declared_actions != actions):
        raise ValueError("invalid CLI capability action constant")
    defaults = [node for node in tree.body if isinstance(node, ast.FunctionDef)
                and node.name == '_default_build_backend']
    expected_default = ast.parse(
        'from .hia_agent_contract_profile import EXTENDED, NATIVE_C703, installed_contract_profile\n'
        'return {EXTENDED: "native", NATIVE_C703: "auto"}[installed_contract_profile()]\n').body
    if len(defaults) != 1:
        raise ValueError('one fixed default-backend capability source required')
    default_body = _capability_function_body(defaults[0])
    if (len(default_body) != len(expected_default)
            or not all(_capability_ast_equal(a, b) for a, b in zip(default_body, expected_default))):
        raise ValueError('unsupported default-backend capability source')

    expected_prefix = ast.parse(
        'from .hia_agent_contract_profile import EXTENDED, installed_contract_profile\n'
        'extended_contract = installed_contract_profile() == EXTENDED\n').body
    body = _capability_function_body(capfn)
    if (len(body) != 3 or not isinstance(body[-1], ast.Return)
            or not all(_capability_ast_equal(a, b) for a, b in zip(body[:2], expected_prefix))):
        raise ValueError('unsupported current capability source prefix')

    expected_import = ast.parse(
        'from .hia_core_api import BUILD_BACKENDS, BUILD_TARGETS, BUILD_TARGET_HELP\n').body[0]
    profiles_import = ast.parse(
        'from .hia_core_api import BUILD_BACKENDS, BUILD_TARGETS, BUILD_TARGET_HELP, build_profiles\n').body[0]
    imports = [node for node in tree.body if isinstance(node, ast.ImportFrom)
               and any((alias.asname or alias.name) in ('BUILD_BACKENDS', 'BUILD_TARGETS')
                       for alias in node.names)]
    if len(imports) != 1 or not any(_capability_ast_equal(imports[0], item)
                                  for item in (expected_import, profiles_import)):
        raise ValueError('unsupported Core capability constant import')
    include_profiles = _capability_ast_equal(imports[0], profiles_import)
    for name, expression in (
            ('HIA_BUILD_BACKENDS', '("auto", *BUILD_BACKENDS)'),
            ('HIA_BUILD_TARGETS', 'BUILD_TARGETS')):
        if not _capability_ast_equal(_capability_assignment(tree, name),
                                     ast.parse(expression, mode='eval').body):
            raise ValueError('unsupported CLI capability constant: ' + name)
    if any(isinstance(node, ast.Assign) and any(
            isinstance(target, ast.Name) and target.id in ('BUILD_BACKENDS', 'BUILD_TARGETS')
            for target in node.targets) for node in tree.body):
        raise ValueError('Core capability import was rebound')
    allowed_cli = {
        'BUILD_BACKENDS': imports[0], 'BUILD_TARGETS': imports[0],
        '_default_build_backend': defaults[0], 'agent_capabilities': capfn,
        'list': None,  # These calls use the unshadowed builtin.
    }
    if include_profiles:
        allowed_cli['build_profiles'] = imports[0]
    for name in ('HIA_AGENT_ACTIONS', 'HIA_BUILD_BACKENDS', 'HIA_BUILD_TARGETS'):
        value = _capability_assignment(tree, name)
        allowed_cli[name] = next(node for node in tree.body
                                 if isinstance(node, ast.Assign) and node.value is value)
    _check_capability_module_bindings(tree, allowed_cli)

    api_tree = ast.parse((BASE / 'hepta/hia_core_api.py').read_text())
    constants = {}
    allowed_api = {}
    for name in ('BUILD_BACKENDS', 'BUILD_TARGETS'):
        declaration = _capability_assignment(api_tree, name)
        allowed_api[name] = next(node for node in api_tree.body
                                 if isinstance(node, ast.Assign) and node.value is declaration)
        value = ast.literal_eval(declaration)
        if (type(value) is not tuple or not value
                or any(type(item) is not str or not item for item in value)
                or len(value) != len(set(value))):
            raise ValueError('invalid Core capability constant: ' + name)
        constants[name] = value
    _check_capability_module_bindings(api_tree, allowed_api)

    # Reject an unreviewed descriptor source before installation-profile I/O.
    projected_profiles = (build_profiles_from_source(BASE, _check_capability_module_bindings)
                          if include_profiles else None)

    # Existing closed read-only installation admission, never the CLI policy.
    from hepta.hia_agent_contract_profile import installed_contract_profile
    profile = installed_contract_profile()
    if type(profile) is not str or profile not in _CAPABILITY_DEFAULTS:
        raise ValueError('unsupported capability installation profile')
    bindings = {
        'HIA_AGENT_ACTIONS': actions,
        'BUILD_TARGETS': constants['BUILD_TARGETS'],
        'HIA_BUILD_BACKENDS': ('auto', *constants['BUILD_BACKENDS']),
        'extended_contract': profile == 'agent-extended-v1',
        '_default_build_backend': _CAPABILITY_DEFAULTS[profile],
    }
    if include_profiles:
        bindings['build_profiles'] = projected_profiles
    return bindings


def _project_current_capability(node, bindings):
    """Interpret reviewed data forms, without eval or CLI policy execution."""
    if isinstance(node, ast.Constant) and type(node.value) in (str, int, bool, type(None)):
        return node.value
    if isinstance(node, ast.Name) and node.id in bindings \
            and node.id not in ('_default_build_backend', 'build_profiles'):
        return bindings[node.id]
    if isinstance(node, (ast.List, ast.Tuple)):
        values = [_project_current_capability(item, bindings) for item in node.elts]
        return values if isinstance(node, ast.List) else tuple(values)
    if isinstance(node, ast.Dict):
        value = {}
        for key, item in zip(node.keys, node.values):
            if not isinstance(key, ast.Constant) or type(key.value) is not str or key.value in value:
                raise ValueError('unsupported capability dictionary key')
            value[key.value] = _project_current_capability(item, bindings)
        return value

    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) \
            and node.value.id == 'BUILD_TARGETS':
        if _capability_ast_equal(node, ast.parse('BUILD_TARGETS[0]', mode='eval').body):
            return bindings['BUILD_TARGETS'][0]
        if _capability_ast_equal(node, ast.parse('BUILD_TARGETS[1:]', mode='eval').body):
            return bindings['BUILD_TARGETS'][1:]
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and not node.keywords:
        if node.func.id == '_default_build_backend' and not node.args:
            return bindings['_default_build_backend']
        if node.func.id == 'build_profiles' and not node.args and 'build_profiles' in bindings:
            return bindings['build_profiles']
        if node.func.id == 'list' and len(node.args) == 1:
            argument = node.args[0]
            allowed = (isinstance(argument, ast.Name)
                       and argument.id in ('HIA_AGENT_ACTIONS', 'BUILD_TARGETS', 'HIA_BUILD_BACKENDS'))
            allowed = allowed or _capability_ast_equal(
                argument, ast.parse('BUILD_TARGETS[1:]', mode='eval').body)
            if allowed:
                return list(_project_current_capability(argument, bindings))
    raise ValueError('unsupported current capability expression: ' + type(node).__name__)


def capabilities_from_source(source):
    # Preserve the literal mapping order: metadata node numbering and the
    # authored HIA bytes depend on it, even when public JSON values are equal.
    # This reads literal data and never executes the old Python policy.
    tree=ast.parse(source)
    action=next(n.value for n in tree.body if isinstance(n,ast.Assign) and
                any(isinstance(t,ast.Name) and t.id=='HIA_AGENT_ACTIONS' for t in n.targets))
    actions=ast.literal_eval(action)
    capfn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='agent_capabilities')
    value=next(n.value for n in capfn.body if isinstance(n,ast.Return))
    if any(isinstance(node, ast.Name) and node.id in _CAPABILITY_NAMES
           for node in ast.walk(value)):
        bindings = _current_capability_bindings(tree, capfn, actions)
        return _project_current_capability(value, bindings)
    class LiteralActions(ast.NodeTransformer):
        def visit_Call(self,node):
            assert isinstance(node.func,ast.Name) and node.func.id=='list'
            assert len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=='HIA_AGENT_ACTIONS'
            return ast.List(elts=[ast.Constant(x) for x in actions],ctx=ast.Load())
    return ast.literal_eval(LiteralActions().visit(value))


def structured_table(*, capabilities=None, schema_version=None):
    profiles,opcodes=metadata_domain(schema_version)
    if capabilities is None:
        capabilities=capabilities_from_source((BASE/'hepta/cli.py').read_text())
    # Exactly one metadata table; the selected profiles share instruction records.
    def visible(values):
        return Array([(x,7 if x=='chain' else 1) for x in reversed(sorted(values))],sort=True)
    catalog={
        'schema':'hepta.hia.opcode-catalog.v1',
        'core_schema':Marker(6,tuple(profiles)),
        'profile':Marker(7,tuple(profiles.values())),
        'word_bits':64,
        'types':visible(original.TYPES),
        'type_groups':{k:visible(v) for k,v in original._GROUPS.items()},
        'signature_rules':{
            '=N':'same type as zero-based operand N',
            'declared:T':'explicit result type in group T',
            'null':'arity/types/effects determined by verified callee interface'},
        'instructions':Array([(asdict(spec),spec.since) for spec in opcodes]),
        'terminators':[{'name':name,'fields':list(fields)} for name,fields in original.TERMINATORS.items()],
        'function_contract':{'return_loans':Marker(8,(
            'loan returns forbidden','explicit formal-name/null per return; parameter origin checked'))},
        'conditional_effects':{'int.cast':'checked mode requires trap','call':'all callee effects'},
        'resource_checks':'all guards, transitions, exact CFG joins and return cleanup remain mandatory',
        'backend_scope':'VM, direct LLVM and direct x86-64 machine backends have separate supported-target/entry-ABI checks; catalog inclusion grants no native entry ABI',
        'admission_authority':'hepta.hia_program.verify_program','safety_certificate':False,
        'generated_checker_scope':'opcode/version, operand/result signatures, attributes, effects, named resource guards',
        'not_generated_or_proved':['CFG ownership algorithm','interpreter','LLVM lowering','machine code'],
        'catalog_sha256':Marker(9),
    }
    original_fn=next(n for n in ast.parse((BASE/'hepta/hia_opcodes.py').read_text()).body
                     if isinstance(n,ast.FunctionDef) and n.name=='opcode_catalog')
    declaration=next(n.value for n in original_fn.body if isinstance(n,ast.Assign) and
                     any(isinstance(t,ast.Name) and t.id=='result' for t in n.targets))
    assert set(catalog)=={ast.literal_eval(x) for x in declaration.keys}|{'catalog_sha256'}
    t=Table();cap=t.node(capabilities);cat=t.node(catalog)
    return t,cap,cat

SEMANTICS=r'''
def discovery(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32:
        return 4294967295
    if read64(s, 0) != MAGIC:
        return 4294967295
    operation = read64(s, 8)
    mode = read64(s, 16)
    n = read64(s, 24)
    if n != length(s) - 32:
        return 4294967295
    if operation != 1 and operation != 2:
        return 4294967295
    if mode > 1 or (mode == 0 and n != 0):
        return 4294967295
    if operation == 1 and (mode != 0 or n != 0):
        return 4294967295
    version = SCHEMA_VERSION
    if operation == 2 and mode == 1:
        if n != 20:
            return 4294967293
        i = 0
        while i < 19:
            if byte(s, 32 + i) != schema_prefix(i):
                return 4294967293
            i = i + 1
        version = byte(s, 51) - 48
        if version < 1 or version > SCHEMA_VERSION:
            return 4294967293
    if length(w) < WORK_BYTES:
        return 4294967292
    initialize(w)
    sort_tables(w)
    root = CAP_ROOT
    if operation == 2:
        root = CAT_ROOT
        n = render(w, root, version, 0, 0)
        if n >= JSON_BYTES:
            return 4294967291
        hash_json(w, n)
        i = 0
        while i < 32:
            value = byte(w, RAW_HASH + i)
            store(w, HEX_HASH + i * 2, hex_digit(value >> 4))
            store(w, HEX_HASH + i * 2 + 1, hex_digit(value & 15))
            i = i + 1
    n = render(w, root, version, 1, 1)
    if n >= JSON_BYTES:
        return 4294967291
    emit(w, 10)
    n = get(w, COUNT_AT)
    if length(o) < n:
        return 4294967294
    i = 0
    while i < n:
        store(o, i, byte(w, JSON_BASE + i))
        i = i + 1
    return n

def schema_prefix(index:u64) -> u64:
    return 0

def record(node:u64) -> u64:
    return TABLE_BASE + (node - 1) * 8

def u16(w:mutbuf, at:u64) -> u64:
    return byte(w, at) | (byte(w, at + 1) << 8)

def u32(w:mutbuf, at:u64) -> u64:
    return u16(w, at) | (u16(w, at + 2) << 16)

def set32(w:mutbuf, at:u64, value:u64) -> u64:
    store(w, at, value & 255)
    store(w, at + 1, (value >> 8) & 255)
    store(w, at + 2, (value >> 16) & 255)
    store(w, at + 3, (value >> 24) & 255)
    return 0

def read64(s:readbuf, at:u64) -> u64:
    result = 0
    i = 0
    while i < 8:
        result = result | (byte(s, at + i) << (i * 8))
        i = i + 1
    return result

def less_string(w:mutbuf, a:u64, b:u64) -> bool:
    pa = record(a)
    pb = record(b)
    la = u16(w, pa + 4)
    lb = u16(w, pb + 4)
    aa = u16(w, pa + 2)
    bb = u16(w, pb + 2)
    i = 0
    while i < la and i < lb:
        x = byte(w, aa + i)
        y = byte(w, bb + i)
        if x != y:
            return x < y
        i = i + 1
    return la < lb

def sort_tables(w:mutbuf) -> u64:
    node = 1
    while node <= NODE_COUNT:
        p = record(node)
        kind = byte(w, p)
        if kind == 5 or (kind == 4 and byte(w, p + 1) == 1):
            data = u16(w, p + 2)
            count = u16(w, p + 4)
            i = 1
            while i < count:
                value = u32(w, data + i * 4)
                j = i
                moving = 1
                while j > 0 and moving == 1:
                    previous = u32(w, data + (j - 1) * 4)
                    if less_string(w, value & 65535, previous & 65535):
                        set32(w, data + j * 4, previous)
                        j = j - 1
                    else:
                        moving = 0
                set32(w, data + j * 4, value)
                i = i + 1
        node = node + 1
    return 0

def resolve(w:mutbuf, node:u64, version:u64) -> u64:
    p = record(node)
    kind = byte(w, p)
    at = u16(w, p + 2)
    if kind == 6 or kind == 7:
        return u16(w, at + (version - 1) * 2)
    if kind == 8:
        if version >= 8:
            return u16(w, at + 2)
        return u16(w, at)
    return node

def allowed(w:mutbuf, entry:u64, kind:u64, version:u64, include_hash:u64) -> bool:
    if kind == 4:
        return byte(w, entry + 2) <= version
    child = u16(w, entry + 2)
    return include_hash == 1 or byte(w, record(child)) != 9

def emit(w:mutbuf, value:u64) -> u64:
    n = get(w, COUNT_AT)
    if n < JSON_BYTES:
        store(w, JSON_BASE + n, value)
    put(w, COUNT_AT, n + 1)
    return 0

def fixed(w:mutbuf, value:u64, size:u64) -> u64:
    cursor = get(w, COUNT_AT)
    i = 0
    while i < size:
        cursor = append(w, cursor, value & 255)
        value = value >> 8
        i = i + 1
    put(w, COUNT_AT, cursor)
    return 0

def append(w:mutbuf, cursor:u64, value:u64) -> u64:
    if cursor < JSON_BYTES:
        store(w, JSON_BASE + cursor, value)
    return cursor + 1

def hex_digit(value:u64) -> u64:
    if value < 10:
        return value + 48
    return value + 87

def quoted(w:mutbuf, at:u64, size:u64) -> u64:
    cursor = append(w, get(w, COUNT_AT), 34)
    i = 0
    while i < size:
        b = byte(w, at + i)
        if b == 34 or b == 92:
            cursor = append(w, cursor, 92)
            cursor = append(w, cursor, b)
        else:
            if b < 32:
                cursor = append(w, cursor, 92)
                if b == 8:
                    cursor = append(w, cursor, 98)
                else:
                    if b == 9:
                        cursor = append(w, cursor, 116)
                    else:
                        if b == 10:
                            cursor = append(w, cursor, 110)
                        else:
                            if b == 12:
                                cursor = append(w, cursor, 102)
                            else:
                                if b == 13:
                                    cursor = append(w, cursor, 114)
                                else:
                                    cursor = append(w, cursor, 117)
                                    cursor = append(w, cursor, 48)
                                    cursor = append(w, cursor, 48)
                                    cursor = append(w, cursor, hex_digit(b >> 4))
                                    cursor = append(w, cursor, hex_digit(b & 15))
            else:
                cursor = append(w, cursor, b)
        i = i + 1
    cursor = append(w, cursor, 34)
    put(w, COUNT_AT, cursor)
    return 0

def integer(w:mutbuf, value:u64) -> u64:
    if value == 0:
        emit(w, 48)
        return 0
    n = 0
    while value != 0:
        store(w, 2080 + n, 48 + value % 10)
        value = value // 10
        n = n + 1
    cursor = get(w, COUNT_AT)
    while n > 0:
        n = n - 1
        cursor = append(w, cursor, byte(w, 2080 + n))
    put(w, COUNT_AT, cursor)
    return 0

def indent(w:mutbuf, depth:u64, pretty:u64) -> u64:
    if pretty == 1:
        cursor = append(w, get(w, COUNT_AT), 10)
        i = 0
        while i < depth * 2:
            cursor = append(w, cursor, 32)
            i = i + 1
        put(w, COUNT_AT, cursor)
    return 0

def push(w:mutbuf, depth:u64, node:u64) -> u64:
    at = STACK_BASE + depth * 40
    put(w, at, node)
    put(w, at + 8, 0)
    put(w, at + 16, 0)
    put(w, at + 24, 0)
    put(w, at + 32, 0)
    return 0

def render(w:mutbuf, root:u64, version:u64, pretty:u64, include_hash:u64) -> u64:
    put(w, COUNT_AT, 0)
    push(w, 0, root)
    depth = 1
    while depth > 0:
        frame = STACK_BASE + (depth - 1) * 40
        node = resolve(w, get(w, frame), version)
        p = record(node)
        kind = byte(w, p)
        value = u16(w, p + 2)
        count = u16(w, p + 4)
        state = get(w, frame + 32)
        if kind == 0:
            fixed(w, 1819047278, 4)
            depth = depth - 1
        else:
            if kind == 1:
                if value == 0:
                    fixed(w, 435728179558, 5)
                else:
                    fixed(w, 1702195828, 4)
                depth = depth - 1
            else:
                if kind == 2:
                    integer(w, value)
                    depth = depth - 1
                else:
                    if kind == 3 or kind == 9:
                        quoted(w, value, count)
                        depth = depth - 1
                    else:
                        if kind != 4 and kind != 5:
                            return JSON_BYTES
                        if state == 0:
                            total = 0
                            i = 0
                            while i < count:
                                if allowed(w, value + i * 4, kind, version, include_hash):
                                    total = total + 1
                                i = i + 1
                            put(w, frame + 24, total)
                            if kind == 4:
                                emit(w, 91)
                            else:
                                emit(w, 123)
                            if total == 0:
                                if kind == 4:
                                    emit(w, 93)
                                else:
                                    emit(w, 125)
                                depth = depth - 1
                            else:
                                indent(w, depth, pretty)
                                put(w, frame + 32, 1)
                        else:
                            if state == 1:
                                index = get(w, frame + 8)
                                scanning = 1
                                while index < count and scanning == 1:
                                    if allowed(w, value + index * 4, kind, version, include_hash):
                                        scanning = 0
                                    else:
                                        index = index + 1
                                if index == count or depth == 32:
                                    return JSON_BYTES
                                entry = value + index * 4
                                child = u16(w, entry)
                                if kind == 5:
                                    key = record(child)
                                    quoted(w, u16(w, key + 2), u16(w, key + 4))
                                    emit(w, 58)
                                    if pretty == 1:
                                        emit(w, 32)
                                    child = u16(w, entry + 2)
                                put(w, frame + 8, index + 1)
                                put(w, frame + 16, get(w, frame + 16) + 1)
                                put(w, frame + 32, 2)
                                push(w, depth, child)
                                depth = depth + 1
                            else:
                                if get(w, frame + 16) < get(w, frame + 24):
                                    emit(w, 44)
                                    indent(w, depth, pretty)
                                    put(w, frame + 32, 1)
                                else:
                                    indent(w, depth - 1, pretty)
                                    if kind == 4:
                                        emit(w, 93)
                                    else:
                                        emit(w, 125)
                                    depth = depth - 1
    return get(w, COUNT_AT)
'''

def hash_functions(*, word_memory=False):
    # Select the existing checked-word SHA profile only for current discovery.
    # Explicit historical metadata keeps its byte-authoring profile unchanged.
    tree=ast.parse(sha_source(word_memory=word_memory, inline_helpers=word_memory))
    primary=tree.body[0]
    primary.name='hash_json'
    primary.args.args=[ast.arg(arg='w',annotation=ast.Name(id='mutbuf')),
                       ast.arg(arg='n',annotation=ast.Name(id='u64'))]
    primary.returns=ast.Name(id='u64')
    primary.body=primary.body[1:]  # replaced by the caller's fixed metadata bound
    class HashInput(ast.NodeTransformer):
        def visit_Call(self,node):
            node=self.generic_visit(node)
            if isinstance(node.func,ast.Name):
                if node.func.id=='length' and len(node.args)==1 and isinstance(node.args[0],ast.Name) and node.args[0].id=='s':
                    return ast.Name(id='n',ctx=ast.Load())
                if node.func.id=='padded_byte':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args.append(ast.Name(id='n',ctx=ast.Load()))
                if node.func.id=='store' and isinstance(node.args[0],ast.Name) and node.args[0].id=='o':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args[1]=ast.BinOp(left=ast.Constant(RAW_HASH),op=ast.Add(),right=node.args[1])
                if node.func.id=='byte' and isinstance(node.args[0],ast.Name) and node.args[0].id=='s':
                    node.args[0]=ast.Name(id='w',ctx=ast.Load())
                    node.args[1]=ast.BinOp(left=ast.Constant(JSON_BASE),op=ast.Add(),right=node.args[1])
            return node
    padded=tree.body[1]
    padded.args.args[0].arg='w'
    padded.args.args[0].annotation=ast.Name(id='mutbuf')
    padded.args.args.append(ast.arg(arg='n',annotation=ast.Name(id='u64')))
    tree=HashInput().visit(tree)
    # The SHA region is private to hash_json. Every write is either an original
    # 32-bit constant, four assembled input bytes, or a masked schedule/state
    # value. Keep its original 8-byte layout and zero high words, while reading
    # only the four significant bytes. JSON counters/stacks retain 64-bit get.
    class HashWords(ast.NodeTransformer):
        def visit_Call(self, node):
            node = self.generic_visit(node)
            if isinstance(node.func, ast.Name) and node.func.id in ('get', 'put'):
                node.func.id = {'get': 'sha_get32', 'put': 'sha_put32'}[node.func.id]
            return node
    tree.body[0] = HashWords().visit(tree.body[0])
    word_nodes = {node.name: node for node in ast.parse(STREAM_WORD_HELPERS).body}
    assert set(word_nodes) == {'get', 'put'}
    tree.body = [word_nodes.get(node.name, node) for node in tree.body]
    tree.body.extend(ast.parse('''
def sha_get32(w:mutbuf, index:u64) -> u64:
    return byte(w, index) | (byte(w, index + 1) << 8) | (byte(w, index + 2) << 16) | (byte(w, index + 3) << 24)

def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    store(w, index, value & 255)
    store(w, index + 1, (value >> 8) & 255)
    store(w, index + 2, (value >> 16) & 255)
    store(w, index + 3, (value >> 24) & 255)
    store(w, index + 4, 0)
    store(w, index + 5, 0)
    store(w, index + 6, 0)
    store(w, index + 7, 0)
    return 0
''').body)
    if word_memory:
        native_words = {node.name: node for node in ast.parse(DISCOVERY_WORD_HELPERS).body}
        tree.body = [native_words.get(node.name, node) for node in tree.body]
    ast.fix_missing_locations(tree)
    return ast.unparse(tree)+'\n'

def source_program(*, capabilities=None, schema_version=None):
    profiles,opcodes=metadata_domain(schema_version)
    table,cap,cat=structured_table(capabilities=capabilities,schema_version=schema_version)
    raw=table.encode()
    assert TABLE_BASE+len(raw)<STACK_BASE
    source=SEMANTICS
    if any(kind == 10 for kind, _, _ in table.nodes):
        # Preserve every historical small-integer source byte. New integers
        # read their payload through an explicit full-width helper: get/put
        # below are deliberately narrowed for cursor and stack cells only.
        before = 'if kind == 2:\n                    integer(w, value)'
        after = ('if kind == 2 or kind == 10:\n'
                 '                    if kind == 10:\n'
                 '                        value = table_integer(w, value)\n'
                 '                    integer(w, value)')
        if source.count(before) != 1:
            raise ValueError('discovery complete integer rendering branch differs')
        source = source.replace(before, after)
        source += '''
def table_integer(w:mutbuf, at:u64) -> u64:
    value = 0
    index = 0
    while index < 8:
        value = value | (byte(w, at + index) << (index * 8))
        index = index + 1
    return value
'''
    constants={'MAGIC':MAGIC,'WORK_BYTES':WORK_BYTES,'TABLE_BASE':TABLE_BASE,'STACK_BASE':STACK_BASE,
               'JSON_BASE':JSON_BASE,'JSON_BYTES':JSON_BYTES,'COUNT_AT':COUNT_AT,'RAW_HASH':RAW_HASH,
               'HEX_HASH':HEX_HASH,'NODE_COUNT':len(table.nodes),'CAP_ROOT':cap,'CAT_ROOT':cat,
               'SCHEMA_VERSION':len(profiles)}
    class Bind(ast.NodeTransformer):
        def visit_Name(self,n):
            if isinstance(n.ctx,ast.Load) and n.id in constants:return ast.copy_location(ast.Constant(constants[n.id]),n)
            return n
        def visit_Call(self, n):
            n = self.generic_visit(n)
            # Only SEMANTICS is visited here. Its word cells are the JSON
            # cursor or stack fields (node/index/emitted/total/state), all
            # initialized by HIA and bounded by 65536. Retain all eight bytes
            # on writes; do not narrow input read64 or metadata seed words.
            if isinstance(n.func, ast.Name) and n.func.id in ('get', 'put'):
                n.func.id = {'get': 'sha_get32', 'put': 'sha_put32'}[n.func.id]
            return n
    tree=Bind().visit(ast.parse(source));ast.fix_missing_locations(tree)
    prefix=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='schema_prefix')
    expected=b'hepta.hia.program.v'
    assert len(expected)==19
    prefix.body=[]
    for i,value in enumerate(expected):
        prefix.body.append(ast.If(test=ast.Compare(left=ast.Name(id='index',ctx=ast.Load()),ops=[ast.Eq()],comparators=[ast.Constant(i)]),
                                  body=[ast.Return(ast.Constant(value))],orelse=[]))
    prefix.body.append(ast.Return(ast.Constant(0)))
    ast.fix_missing_locations(tree)
    word_memory = capabilities is None and schema_version is None
    source=ast.unparse(tree)+'\n'+hash_functions(word_memory=word_memory)
    seed=bytearray(raw)
    seed.extend(bytes((-len(seed))%8))
    chunks=[]
    word_initializers = 0
    batched_seed = word_memory and any(kind == 10 for kind, _, _ in table.nodes)
    if batched_seed:
        # The expanded current descriptors share one fixed four-word writer.
        # Literal values stay data; the original compiler ceilings are kept.
        # Explicit historical byte profiles retain their complete old source.
        seed.extend(bytes((-len(seed)) % 32))
        if TABLE_BASE + len(seed) > STACK_BASE:
            raise ValueError('current metadata seed overlaps the original stack')
        for at in range(0, len(seed), 32):
            values = [int.from_bytes(seed[pos:pos + 8], 'little')
                      for pos in range(at, at + 32, 8)]
            if any(values):
                chunks.append(f'    seed_words(w, {TABLE_BASE + at}, '
                              + ', '.join(str(value) for value in values) + ')')
                word_initializers += 4
        source += '''
def seed_words(w:mutbuf, at:u64, first:u64, second:u64, third:u64, fourth:u64) -> u64:
    word_store(w, at, first)
    word_store(w, at + 8, second)
    word_store(w, at + 16, third)
    word_store(w, at + 24, fourth)
    return 0
'''
    else:
        for at in range(0,len(seed),8):
            value=int.from_bytes(seed[at:at+8],'little')
            if value:chunks.append(f'    put(w, {TABLE_BASE+at}, {value})')
        word_initializers = len(chunks)
    pieces=[]
    for k in range(0,len(chunks),128):
        pieces.append(f'def seed_{k//128}(w:mutbuf) -> u64:\n'+'\n'.join(chunks[k:k+128])+'\n    return 0\n')
    source+='\ndef initialize(w:mutbuf) -> u64:\n'
    source+=f'    fill_range(w, {TABLE_BASE}, {len(seed)}, 0)\n'
    for k in range(len(pieces)):source+=f'    seed_{k}(w)\n'
    source+='    return 0\n'+'\n'.join(pieces)
    metadata={'nodes':len(table.nodes),'seed_bytes':len(raw),'seed_word_initializers':word_initializers,
              'capabilities_root':cap,'catalog_root':cat,'table_sha256':hashlib.sha256(raw).hexdigest(),
              'schema_count':len(profiles),'instruction_records':len(opcodes),
              'final_json_documents_stored':0,'catalog_digests_stored':0,
              'sorting':'HIA insertion sort over every object and the explicitly marked type arrays',
              'structured_nodes':[{'kind':k,'flags':f,'data':d.decode('ascii') if type(d)is bytes else d} for k,f,d in table.nodes]}
    return source,metadata


def current_linear_helpers(nodes, *, strict=True):
    """Inline only these exact linear HIA bodies in the current word profile.

    Actual arguments are lowered once in their original left-to-right order.
    Each load/store and checked primitive stays in order; no memory width,
    bound, table, JSON value, SHA round, or historical author is changed.

    Generic checked-word authors may have none of these helpers, or unrelated
    functions with the same names. They select this optional transformation
    only when the entire helper inventory matches. The current whole-program
    relation and direct helper validation retain strict mismatch refusal.
    """
    expected = ast.parse("""
def record(node:u64) -> u64:
    return 4096 + (node - 1) * 8
def u16(w:mutbuf, at:u64) -> u64:
    return byte(w, at) | (byte(w, at + 1) << 8)
def u32(w:mutbuf, at:u64) -> u64:
    return u16(w, at) | (u16(w, at + 2) << 16)
def sha_get32(w:mutbuf, index:u64) -> u64:
    return word_load(w, index) & 4294967295
def sha_put32(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value & 4294967295)
    return 0
def put(w:mutbuf, index:u64, value:u64) -> u64:
    word_store(w, index, value)
    return 0
""").body
    actual = {node.name: node for node in nodes}
    selected = {}
    for node in expected:
        if (node.name not in actual
                or ast.dump(actual[node.name], include_attributes=False)
                != ast.dump(node, include_attributes=False)):
            if strict:
                raise ValueError('current discovery linear helper body changed: ' + node.name)
            return {}
        selected[node.name] = actual[node.name]
    return selected


# Only the complete reviewed current HIA program selects these two lowerings.
# Generic document() probes and both explicit historical metadata profiles keep
# their original helpers, memory widths, traps, and full generated bytes.
CURRENT_BOUNDED_AST_SHA256 = '6bccc1be681b219c53257d43433c49870a9eb7d3a561a5c1e883395adb9918da'
CURRENT_TABLE_SHA256 = '30079000c542af68b0bd76374a5d23fa46e63cc6bc32566bc57802cd32731228'
CURRENT_TABLE_CALLERS = frozenset(('less_string', 'sort_tables', 'resolve', 'allowed', 'render'))
CURRENT_TABLE_WORD_HELPERS = r'''
def u16(w:mutbuf, at:u64) -> u64:
    return word_load(w, at) & 65535
def u32(w:mutbuf, at:u64) -> u64:
    return word_load(w, at) & 4294967295
'''


def current_table_bounds(table, schema_count):
    """Prove all original table references stay within the owned workspace.

    initialize writes these exact records before any read. sort_tables only
    permutes complete four-byte entries. resolve selects reviewed child IDs
    with the original version check; render keeps its original depth/index
    guards. The entire corresponding HIA AST is fixed separately below.
    Reading eight owned bytes and masking the low two/four preserves the
    narrow little-endian value; neither adjacent bytes nor any output change.
    """
    def require(condition):
        if not condition:
            raise ValueError('current discovery complete table bounds differ')
    require(type(schema_count) is int and schema_count in (8, 9))
    require(type(table.nodes) is list and 0 < len(table.nodes) < 65536)
    count = len(table.nodes)
    def child(value, *, string=False):
        require(type(value) is int and 1 <= value <= count)
        if string:
            require(table.nodes[value - 1][0] == 3)
    for kind, flags, data in table.nodes:
        require(type(kind) is int and 0 <= kind <= 10 and type(flags) is int)
        require(flags in (0, 1) if kind == 4 else flags == 0)
        if kind in (0, 1, 2):
            require(type(data) is int and 0 <= data < 65536)
            require(data == 0 if kind == 0 else data in (0, 1) if kind == 1 else True)
        elif kind == 3:
            require(type(data) is bytes and len(data) < 65536)
        elif kind == 4:
            require(type(data) is tuple and len(data) < 65536)
            for item in data:
                require(type(item) is tuple and len(item) == 2)
                entry, since = item
                child(entry, string=bool(flags))
                require(type(since) is int and 1 <= since <= schema_count)
        elif kind == 5:
            require(type(data) is tuple and len(data) < 65536)
            for item in data:
                require(type(item) is tuple and len(item) == 2)
                key, entry = item
                child(key, string=True)
                child(entry)
        elif kind in (6, 7, 8):
            require(type(data) is tuple and len(data) == (2 if kind == 8 else schema_count))
            for entry in data:
                child(entry)
        elif kind == 10:
            require(type(data) is int and 65536 <= data < (1 << 64))
        else:
            require(data == ())
    raw = table.encode()
    require(TABLE_BASE + len(raw) < STACK_BASE and STACK_BASE + 8 < WORK_BYTES
            and HEX_HASH + 64 < TABLE_BASE)
    return {'table_sha256': hashlib.sha256(raw).hexdigest(),
            'nodes': count, 'table_first': TABLE_BASE,
            'table_end': TABLE_BASE + len(raw),
            'every_widened_load_end_below': STACK_BASE + 8,
            'entry_workspace_minimum': WORK_BYTES,
            'all_child_ids_valid': True, 'sort_only_permuted_complete_entries': True}


def bounded_ast_dump(node):
    """Keep the frozen named-field AST format independent of Python's display.

    Python 3.13 defaults ast.dump to omitting empty list fields; 3.12 retains
    them.  The reviewed whole-program pin uses the former representation.
    Omit only these empty fields and the original optional None fields; every
    nonempty field, constant, name, type and statement remains in the identity.
    This does not modify the parsed tree or select a different source domain.
    """
    if isinstance(node, ast.AST):
        fields = []
        for name, value in ast.iter_fields(node):
            if value is None and getattr(type(node), name, ...) is None:
                continue
            if isinstance(value, list) and not value:
                continue
            fields.append(name + '=' + bounded_ast_dump(value))
        return type(node).__name__ + '(' + ', '.join(fields) + ')'
    if isinstance(node, list):
        return '[' + ', '.join(bounded_ast_dump(value) for value in node) + ']'
    return repr(node)


def current_bounded_lowering(source):
    """Select a whole-program relation, not a name-based helper rewrite."""
    import copy
    original = ast.parse(source)
    digest = hashlib.sha256(bounded_ast_dump(original).encode()).hexdigest()
    if digest != CURRENT_BOUNDED_AST_SHA256:
        return original.body, frozenset(), None
    regenerated, _ = source_program()
    if ast.dump(ast.parse(regenerated), include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('current discovery bounded lowering lacks its actual table source')
    table, _, _ = structured_table()
    bounds = current_table_bounds(table, len(metadata_domain()[0]))
    if bounds['table_sha256'] != CURRENT_TABLE_SHA256:
        raise ValueError('current discovery bounded lowering table identity changed')
    selected = copy.deepcopy(original)
    entry = selected.body[0]
    if (entry.name != 'discovery' or
            [(p.arg, p.annotation.id) for p in entry.args.args]
            != [('s', 'readbuf'), ('o', 'mutbuf'), ('w', 'mutbuf')]):
        raise ValueError('current discovery distinct formal owner contract changed')
    before = ast.parse('''i = 0
while i < n:
    store(o, i, byte(w, 65536 + i))
    i = i + 1
''').body
    if ([ast.dump(n, include_attributes=False) for n in entry.body[-3:-1]]
            != [ast.dump(n, include_attributes=False) for n in before]
            or ast.unparse(entry.body[-1]) != 'return n'):
        raise ValueError('current discovery complete output copy loop changed')
    entry.body[-3:-1] = ast.parse('copy_disjoint(o, w, n)').body
    selected = ast.fix_missing_locations(selected)
    restored = copy.deepcopy(selected)
    restored.body[0].body[-2:-1] = copy.deepcopy(before)
    if ast.dump(restored, include_attributes=False) != ast.dump(original, include_attributes=False):
        raise ValueError('current discovery complete bounded lowering inverse changed')
    calls = []
    for node in original.body:
        for value in ast.walk(node):
            if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
                    and value.func.id in ('u16', 'u32')
                    and node.name not in ('u16', 'u32')):
                if node.name not in CURRENT_TABLE_CALLERS:
                    raise ValueError('current discovery table access caller changed')
                calls.append((node.name, ast.dump(value, include_attributes=False)))
    if len(calls) != len(set(calls)):
        raise ValueError('current discovery table access selection is not unique')
    proof = {'original_ast_sha256': digest,
             'selected_ast_sha256': hashlib.sha256(bounded_ast_dump(selected).encode()).hexdigest(),
             'complete_ast_inverse_identical': True, 'table_bounds': bounds,
             'table_call_sites': len(calls),
             'output_formal_mutable_loans_are_distinct': True,
             'original_output_and_workspace_guards_retained': True,
             'whole_native_delivery_qualified': False}
    return selected.body, frozenset(calls), proof



def _literal_word_seed(node, inline_functions):
    """Recognize one complete generated seed body before typed assembly.

    The current word helper inventory is already matched in full.  These
    functions contain only ordered put calls with literal metadata cells and
    return zero.  No expression, call, branch or dynamic index is interpreted.
    The old complete bounded AST and every explicit byte profile bypass this
    selection, preserving their complete generated bytes.
    """
    if ('put' not in inline_functions or not isinstance(node, ast.FunctionDef)
            or not node.name.startswith('seed_') or not node.name[5:].isdigit()
            or not node.name[5:].isascii()
            or (node.name[5] == '0' and node.name[5:] != '0') or len(node.body) < 2):
        return False
    statements = []
    for statement in node.body[:-1]:
        call = statement.value if isinstance(statement, ast.Expr) else None
        if (not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name)
                or call.func.id != 'put' or len(call.args) != 3 or call.keywords
                or not isinstance(call.args[0], ast.Name) or call.args[0].id != 'w'
                or not all(isinstance(value, ast.Constant) and type(value.value) is int
                           for value in call.args[1:])):
            return False
        index, value = (argument.value for argument in call.args[1:])
        if not (TABLE_BASE <= index < STACK_BASE and index % 8 == 0
                and 0 <= value < (1 << 64)):
            return False
        statements.append(f'    put(w, {index}, {value})')
    expected = ast.parse(f'def {node.name}(w:mutbuf) -> u64:\n'
                         + '\n'.join(statements) + '\n    return 0\n').body[0]
    return ast.dump(node, include_attributes=False) == ast.dump(expected, include_attributes=False)


class DiscoveryBuilder(Builder):
    def __init__(self, node, names, signatures, total_calls=frozenset(), *, inline_functions=None,
                 table_calls=frozenset(), bounded_current=False, literal_seed=False):
        super().__init__(node, names, signatures, total_calls)
        self.inline_functions = {} if inline_functions is None else inline_functions
        self.table_calls, self.bounded_current = table_calls, bounded_current
        self.literal_seed = literal_seed and _literal_word_seed(node, self.inline_functions)

    def expr(self, node):
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and (self.node.name, ast.dump(node, include_attributes=False)) in self.table_calls):
            original = self.inline_functions
            selected = {value.name: value for value in ast.parse(CURRENT_TABLE_WORD_HELPERS).body}
            self.inline_functions = {**original, **selected}
            try:
                return self._linear_expr(node)
            finally:
                self.inline_functions = original
        if (self.bounded_current and isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name) and node.func.id == 'copy_disjoint'):
            if self.node.name != 'discovery' or len(node.args) != 3 or node.keywords:
                raise ValueError('current discovery complete output copy selection changed')
            output, work, size = [self.expr(argument) for argument in node.args]
            shared = self.op('borrow.read', [work], 'readbuf')
            self.op('buffer.copy_range', [output, shared, self.c(0, 'usize'),
                                         self.c(JSON_BASE, 'usize'), self.cast(size, 'usize')])
            self.op('loan.end', [shared])
            return None
        return self._linear_expr(node)

    def _linear_expr(self, node):
        if (self.literal_seed and isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name) and node.func.id == 'put'):
            # Every argument and the entire seed body were checked above.
            # Emit the same checked word store in the same order.  Its small
            # literal index already fits usize; no u64 index/cast pair is needed.
            index, value = node.args[1].value, node.args[2].value
            self.op('buffer.store.u64.le',
                    [self.env['w'], self.c(index, 'usize'), self.c(value)])
            return self.c(0)
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id in self.inline_functions):
            helper = self.inline_functions[node.func.id]
            if node.keywords or len(node.args) != len(helper.args.args):
                raise ValueError('current discovery inline argument inventory differs')
            arguments = [self.expr(argument) for argument in node.args]
            converted = [self.cast(value, parameter.annotation.id)
                         for value, parameter in zip(arguments, helper.args.args)]
            previous, block = self.env, self.block
            self.env = {parameter.arg: value
                        for parameter, value in zip(helper.args.args, converted)}
            try:
                for statement in helper.body[:-1]:
                    if not isinstance(statement, ast.Expr):
                        raise ValueError('current discovery inline body is not linear')
                    self.expr(statement.value)
                result = self.cast(self.expr(helper.body[-1].value), helper.returns.id)
                if self.block is not block:
                    raise ValueError('current discovery inline expression changed control flow')
                return result
            finally:
                self.env = previous
        if isinstance(node, ast.Call) and node.func.id == 'word_store':
            buffer, index, value = (self.expr(argument) for argument in node.args)
            return self.op('buffer.store.u64.le', [buffer, self.cast(index, 'usize'), value])
        if isinstance(node, ast.BinOp) and type(node.op) in (ast.Mod, ast.FloorDiv):
            assert isinstance(node.right, ast.Constant) and node.right.value == 10
            left = self.expr(node.left)
            assert left[1] == 'u64'
            right = self.expr(node.right)
            operation = 'int.rem.checked' if isinstance(node.op, ast.Mod) else 'int.div.checked'
            return self.op(operation, [left, right], 'u64')
        return super().expr(node)

def document(source, *, module='cli_discovery_json', word_memory=False):
    nodes, table_calls, bounded = current_bounded_lowering(source) if word_memory else (ast.parse(source).body, frozenset(), None)
    names={n.name:'f'+str(i) for i,n in enumerate(nodes)}
    signatures={n.name:([a.annotation.id for a in n.args.args],n.returns.id) for n in nodes}
    total=total_scalar_functions(nodes);functions=[]
    inline = current_linear_helpers(nodes, strict=bounded is not None) if word_memory else {}
    for node in nodes:
        b=DiscoveryBuilder(node,names,signatures,total,inline_functions=inline,
                           table_calls=table_calls,bounded_current=bounded is not None,
                           literal_seed=word_memory and bounded is None);b.statements(node.body)
        functions.append({'name':names[node.name],'params':[b.param(x) for x in b.params],
                          'returns':[b.returns],'effects':['read','write','trap'],'entry':'b0','blocks':b.blocks})
    schema = 'hepta.hia.program.v9' if word_memory else 'hepta.hia.program.v8'
    return compact_authoring_cfg({'schema':schema,'module':module,'functions':functions})


def standalone_capabilities_source():
    before = identities(standalone=True)
    from tools.generate_hia_agent_stdio import writes

    capabilities = capabilities_from_source((BASE / 'hepta/cli.py').read_text())
    capabilities['implementation'] = 'hia_native'
    build = capabilities['build']
    build['selfhost']['hosted_cli_and_publication'] = False
    shared = build['auto_shared']
    shared['selection'] = 'admitted scalar Core or a supported SIMD kernel'
    shared['simd_target_isas'] = ['sse2', 'avx2', 'avx512']
    shared['simd_native_selection'] = {
        'applies_to': ['implicit', 'native'],
        'preference': ['avx512', 'avx2', 'sse2'],
        'scope': 'features and OS vector state enabled on every CPU in the current affinity mask',
    }
    shared['simd_kernels'] = ['sum_u8', 'all_zero_u8', 'copy_u8']
    build['native_shared'] = 'ordinary linked native ABI; ABI inventory checked, no machine verification claim'
    wire = (json.dumps(capabilities, indent=2, ensure_ascii=False, sort_keys=True) + '\n').encode()
    source = f'''def capabilities(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) != 0 or length(o) < {len(wire)} or length(w) < 128:
        return 4294967293
{writes(wire)}    return {len(wire)}

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    index = 0
    while index < 8:
        store(o, at + index, value >> (8 * index))
        index = index + 1
    return 0
'''
    raw = render_assembly(document(source, module='native_core_entry_capabilities')).encode()
    if identities(standalone=True) != before:
        raise ValueError('standalone capabilities authoring input changed')
    return raw

def identities(*, include_build_profiles=False, standalone=False):
    rows=[]
    names = DEPENDENCIES
    if include_build_profiles or standalone:
        names += (*DATA_SOURCES, 'tools/hia_build_profiles_source.py',
                  'tools/generate_hia_cli_discovery_json.py')
    if standalone:
        names += ('tools/generate_hia_agent_stdio.py',)
    for name in names:
        data=(BASE/name).read_bytes()
        rows.append({'path':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),
                     'git_blob':hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()})
    return rows

def generation(*, capabilities=None, schema_version=None):
    # Default generation binds the complete current descriptor domain before
    # any CLI source read. Explicit historical metadata never reads those
    # producers and keeps its original input closure, report and HIA bytes.
    include_profiles = capabilities is None
    before=identities(include_build_profiles=include_profiles)
    source,metadata=source_program(capabilities=capabilities,schema_version=schema_version)
    data=document(source, word_memory=capabilities is None and schema_version is None)
    raw=render_assembly(data).encode('utf-8')
    counts={'functions':len(data['functions']),'blocks':sum(len(f['blocks']) for f in data['functions']),
            'operations':sum(len(b['ops']) for f in data['functions'] for b in f['blocks']),
            'max_ssa':max(sum(len(p['out']) for b in f['blocks'] for p in b['ops'])+len(f['params'])+
                          sum(len(b['params']) for b in f['blocks']) for f in data['functions'])}
    if not (counts['functions']<=128 and counts['blocks']<=1536 and counts['operations']<=8192
            and counts['max_ssa']<=2047 and len(raw)<=1048576):
        raise ValueError('discovery JSON authoring exceeds the unchanged compiler profile')
    if identities(include_build_profiles=include_profiles)!=before:
        raise ValueError('discovery JSON authoring input changed')
    return raw, {'schema':'hepta.hia.cli-discovery-json-generation.v1',
                 'scope':'SOURCE_GENERATION_NOT_RUNTIME_OR_COLD_QUALIFICATION',
                 'metadata_domain':'current_cli' if capabilities is None and schema_version is None else 'explicit_regression_input',
                 'schema_count':metadata['schema_count'],'instruction_records':metadata['instruction_records'],
                 'sources':before,'counts':counts,'source_bytes':len(raw),
                 'source_sha256':hashlib.sha256(raw).hexdigest(),
                 'table_sha256':metadata['table_sha256'],
                 'final_json_documents_stored':metadata['final_json_documents_stored'],
                 'catalog_digests_stored':metadata['catalog_digests_stored']}

def main(argv=None):
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    parser.add_argument('--output',type=Path,default=TARGET)
    parser.add_argument('--standalone-capabilities', action='store_true')
    parser.add_argument('--report',type=Path)
    args=parser.parse_args(argv)
    if args.standalone_capabilities:
        target = STANDALONE_CAPABILITIES if args.output == TARGET else args.output
        raw = standalone_capabilities_source()
        if not args.check:
            target.write_bytes(raw)
        if target.read_bytes() != raw:
            raise ValueError('standalone capabilities HIA differs from its authoring inputs')
        return
    raw,report=generation()
    if args.check:
        if args.output.read_bytes()!=raw:
            raise ValueError('discovery JSON HIA differs from its complete authoring inputs')
    else:
        args.output.write_bytes(raw)
        if args.output.read_bytes()!=raw:
            raise ValueError('discovery JSON publication readback differs')
    if args.report is not None:
        args.report.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps(report,indent=2,sort_keys=True))

if __name__=='__main__':main()
