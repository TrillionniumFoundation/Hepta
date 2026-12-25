"""Check the actual Core-only tree, package entry and deleted-language boundary."""
from __future__ import annotations
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys
from urllib.parse import unquote, urlsplit
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))
FORBIDDEN_MODULES=frozenset({
    'ast','lexer','parser','checker','backend','pipeline','protocol','protocol_v3',
    'core','modules','packages','workspace','cfg','hsir','ssa','semantic_ir',
    'resource_ir','resource_lowering','resource_source','executable_core',
    'hia_core','hia_program_source','hia_source_bridge','hia_migrate',
    'hia_source_lexer_native','hia_source_types_native',
    'hia_source_expressions_native','hia_source_parser_native','hia_type_parser_native',
})

# These trees contain current examples, test inputs and formal/benchmark
# programs. Frozen experiment output and receipt trees retain their recorded
# names; changing those names would not be a source migration.
ACTIVE_SOURCE_ROOTS = frozenset({'examples', 'tests', 'formal', 'benchmarks'})
CORE_SOURCE_SCHEMA = re.compile(r'hepta\.hia\.(?:program|composite)\.v[0-9]+\Z')
SCRIPT_REFERENCE = re.compile(r'\b(?:tools|tests)/[\w/.-]+\.py\b')
HTTP_URL = re.compile(r'https?://[^\s<>()\[\]`\"\']+', re.IGNORECASE)
GITHUB_REPOSITORY = ('trillionniumfoundation', 'hepta')


def _documented_script_references(text):
    """Keep local paths and this repository's URLs; do not borrow external paths.

    An absolute HTTP(S) URL owns its whole token, including query/fragment.
    GitHub and raw GitHub links to named current refs in this repository
    undergo the local existence gate; full commit-pinned links retain their own tree. This is path ownership, not an external-link availability
    check; no network lookup or audit-document exemption is involved.
    """
    cursor = 0
    for match in HTTP_URL.finditer(text):
        yield from SCRIPT_REFERENCE.findall(text[cursor:match.start()])
        token = match.group()
        try:
            url = urlsplit(token)
            host = url.hostname
        except ValueError:
            host = None
        if not host:
            # A malformed absolute URL must not hide an ordinary local path.
            yield from SCRIPT_REFERENCE.findall(token)
        elif host.lower() in {'github.com', 'raw.githubusercontent.com'}:
            parts = unquote(url.path).lstrip('/').split('/')
            if tuple(part.lower() for part in parts[:2]) == GITHUB_REPOSITORY:
                # An immutable historical source URL owns its own tree.
                # Named current refs still undergo this checkout's path gate.
                reference = (parts[3] if host.lower() == 'github.com'
                             and len(parts) > 4 and parts[2] in {'blob', 'tree'}
                             else parts[2] if host.lower() == 'raw.githubusercontent.com'
                             and len(parts) > 3 else None)
                if reference is None or re.fullmatch(r'[0-9a-fA-F]{40}', reference) is None:
                    yield from SCRIPT_REFERENCE.findall('/'.join(parts[2:]))
        cursor = match.end()
    yield from SCRIPT_REFERENCE.findall(text[cursor:])


def _is_active_json_source(path, relative):
    if (not relative.parts or relative.parts[0] not in ACTIVE_SOURCE_ROOTS
            or path.suffix.lower() != '.json' or not path.is_file() or path.is_symlink()):
        return False
    try:
        document = json.loads(path.read_bytes())
    except (OSError, ValueError, RecursionError):
        return False
    return (type(document) is dict and type(document.get('schema')) is str
            and CORE_SOURCE_SCHEMA.fullmatch(document['schema']) is not None)


FROZEN_SOURCE_MANIFEST = 'docs/HIA_FROZEN_QUALIFICATION_SOURCES.json'
FROZEN_SOURCE_COMMIT = 'efc25976cddc127aca6ec763aea404a723adc7e1'
FROZEN_SOURCE_PATHS = frozenset({
    'examples/hia_ndu_root_coin/baseline_k0.core.json',
    'examples/hia_ndu_root_coin/constant_k32.core.json',
    'examples/hia_ndu_root_coin/root_coin.core.json',
    'examples/hia_ndu_root_coin/root_coin.hia',
    'examples/hia_read_bias_constructor/read_bias_q48.hia',
    'examples/hia_f32_patch/patch_f32.hia',
    'examples/hia_maxmargin_q53/maxmargin_q53.hia',
    'examples/hia_maxmargin_q53/reference/affine159.hia',
})


def _frozen_qualification_sources(root):
    """Read exact historical input identities; this is never run evidence.

    Without a declaration, the ordinary suffix checks apply. A declaration
    requires every named member, with unchanged bytes at its exact path. The
    normal HIA verifier below still checks every retained program.
    """
    manifest = root / FROZEN_SOURCE_MANIFEST
    if not manifest.exists() and not manifest.is_symlink():
        return {}, None

    def regular(relative):
        path = root
        for index, part in enumerate(relative.parts):
            path = path / part
            mode = path.lstat().st_mode
            required = stat.S_ISREG if index == len(relative.parts) - 1 else stat.S_ISDIR
            if not required(mode):
                raise ValueError('frozen source path is not regular or has a symbolic component: ' + str(relative))
        return path

    def unique_object(pairs):
        value = {}
        for key, item in pairs:
            if key in value:
                raise ValueError('duplicate frozen source manifest field: ' + key)
            value[key] = item
        return value

    raw_manifest = regular(Path(FROZEN_SOURCE_MANIFEST)).read_bytes()
    record = json.loads(raw_manifest, object_pairs_hook=unique_object)
    if (type(record) is not dict or set(record) !=
            {'schema', 'source_commit', 'qualification_replayed', 'files'}
            or record['schema'] != 'hepta.hia.frozen-qualification-sources.v1'
            or record['source_commit'] != FROZEN_SOURCE_COMMIT
            or record['qualification_replayed'] is not False
            or type(record['files']) is not list or len(record['files']) != len(FROZEN_SOURCE_PATHS)):
        raise ValueError('invalid frozen source manifest')
    sources = {}
    for entry in record['files']:
        if (type(entry) is not dict or set(entry) != {'path', 'bytes', 'sha256'}
                or type(entry['path']) is not str or not entry['path']
                or type(entry['bytes']) is not int or entry['bytes'] <= 0
                or type(entry['sha256']) is not str
                or re.fullmatch(r'[0-9a-f]{64}', entry['sha256']) is None):
            raise ValueError('invalid frozen source member')
        relative = Path(entry['path'])
        if (relative.is_absolute() or '..' in relative.parts
                or relative.as_posix() != entry['path'] or entry['path'] in sources
                or entry['path'] not in FROZEN_SOURCE_PATHS
                or relative.parts[0] not in ACTIVE_SOURCE_ROOTS
                or not entry['path'].endswith(('.hia', '.hiaasm', '.json'))):
            raise ValueError('invalid or duplicate frozen source path: ' + entry['path'])
        raw = regular(relative).read_bytes()
        if len(raw) != entry['bytes'] or sha256(raw).hexdigest() != entry['sha256']:
            raise ValueError('frozen source identity mismatch: ' + entry['path'])
        sources[entry['path']] = raw
    if set(sources) != FROZEN_SOURCE_PATHS:
        raise ValueError('frozen source paths differ from the five registered original inputs')
    return sources, sha256(raw_manifest).hexdigest()


def _checked_hia_sources(root, problems, frozen_sources=None):
    """Check physical source files; archived path strings are not live sources."""
    sources = {}
    frozen_sources = {} if frozen_sources is None else frozen_sources
    for path in sorted(root.rglob('*')):
        relative = path.relative_to(root)
        if '.git' in relative.parts:
            continue
        lower = path.name.lower()
        frozen = relative.as_posix() in frozen_sources
        if not frozen and lower.endswith(('.hia', '.hiaasm', '.hia.json')):
            problems.append('legacy HIA source suffix: ' + str(relative) + ' (required .hepta)')
            continue
        if not frozen and _is_active_json_source(path, relative):
            problems.append('noncanonical HIA source suffix: ' + str(relative) + ' (required .hepta)')
            continue
        if not frozen and not lower.endswith('.hepta'):
            continue
        if not frozen and not path.name.endswith('.hepta'):
            problems.append('noncanonical HIA source suffix: ' + str(relative) + ' (required .hepta)')
            continue
        if path.is_symlink() or not path.is_file():
            problems.append('HIA source must be a regular non-symlink file: ' + str(relative))
            continue
        try:
            raw = frozen_sources[relative.as_posix()] if frozen else path.read_bytes()
            # The extension selects checked HIA, not a restored high-level
            # frontend. Both entry points verify the complete program.
            if raw.lstrip().startswith((b'{', b'[')):
                from hepta.hia_program import verify_program
                verify_program(raw)
            else:
                from hepta.hia_agent_assembly import assemble_program
                assemble_program(raw)
        except (OSError, ValueError, RecursionError) as exc:
            problems.append('invalid HIA source content: ' + str(relative) + ': ' + str(exc))
            continue
        if not frozen:
            sources[relative.as_posix()] = sha256(raw).hexdigest()
    return sources

def check(root=ROOT):
    root=Path(root); problems=[]
    try:
        frozen_sources, frozen_manifest_sha256 = _frozen_qualification_sources(root)
    except (OSError, ValueError, RecursionError) as exc:
        problems.append('invalid frozen qualification source declaration: ' + str(exc))
        frozen_sources, frozen_manifest_sha256 = {}, None
    hia_sources = _checked_hia_sources(root, problems, frozen_sources)
    for name in FORBIDDEN_MODULES:
        if (root/'hepta'/f'{name}.py').exists():problems.append('removed module: '+name)
    files={}
    for directory in ['hepta','tools','tests','experiments','benchmarks']:
        for p in sorted((root/directory).rglob('*.py')):
            if '__pycache__' in p.parts:continue
            files[p.relative_to(root).as_posix()]=sha256(p.read_bytes()).hexdigest()
            tree=ast.parse(p.read_bytes(),filename=str(p))
            # Removed-language fixtures can survive even when imports and all
            # their former helpers have been deleted. HIA assembly has no
            # semicolon-terminated module declaration; retain its Core tests.
            for n in ast.walk(tree):
                if (isinstance(n,ast.Constant) and isinstance(n.value,str)
                        and re.search(r'\bmodule\s+[A-Za-z_]\w*\s*;',n.value)
                        and re.search(r'\bfn\s+\w+\s*\(',n.value)):
                    problems.append(f'{p.relative_to(root)}:{n.lineno}: removed high-level source fixture')
            # Negative import-refusal strings in tests are intentionally legal.
            for n in ast.walk(tree):
                names=[]
                if isinstance(n,ast.Import):names=[a.name for a in n.names]
                elif isinstance(n,ast.ImportFrom):
                    if n.level and directory=='hepta':
                        names=['hepta.'+(n.module or '')]
                        if not n.module:names+=['hepta.'+a.name for a in n.names]
                    else:names=[n.module or '']
                    if n.module=='hepta':names+=['hepta.'+a.name for a in n.names]
                for name in names:
                    parts=name.split('.')
                    if len(parts)>1 and parts[0]=='hepta' and parts[1] in FORBIDDEN_MODULES:
                        problems.append(f'{p.relative_to(root)}:{n.lineno}: deleted-language import {name}')
                # Historical gate inventories used strings, not Python imports.
                # Validate the authored selectors; never filter missing tests at run time.
                if directory=='tools' and isinstance(n,ast.Constant) and type(n.value)is str:
                    if re.fullmatch(r'tests\.test_\w+(?:\.\w+)*',n.value):
                        target=root.joinpath(*n.value.split('.')[:2]).with_suffix('.py')
                        if not target.is_file():problems.append(f'{p.relative_to(root)}:{n.lineno}: absent test selector {n.value}')
    for directory in ['docs','examples']:
        for p in (root/directory).rglob('*.md'):
            text=p.read_text()
            # A source suffix is not an executable token, and adjacent
            # commands on separate lines do not form one removed CLI call.
            # A genuine ./hepta or /path/hepta invocation remains forbidden.
            if re.search(r'(?<![\w.])hepta[ \t]+(?:hia|check|build|run|lower)\b',text):
                problems.append('removed CLI instruction: '+str(p.relative_to(root)))
            for reference in _documented_script_references(text):
                if not (root/reference).is_file():
                    problems.append(f'{p.relative_to(root)}: absent documented script {reference}')
    for name in ['docs/HIA_SOURCE_SCALAR_EXPORTS_20261028.md',
                 'docs/HIA_SCALAR_ORACLE_V0.md','examples/hia_migration/README.md',
                 'tools/qualify_hia_linux_tests.py']:
        if (root/name).exists():problems.append('removed source-only asset: '+name)
    import tomllib
    metadata=tomllib.loads((root/'pyproject.toml').read_text())
    if metadata['project']['scripts']!={'hia':'hepta.cli:hia_main'}:
        problems.append('installed entries must be HIA only')
    if metadata['project']['name']!='hia-core':problems.append('obsolete language distribution')
    scope=json.loads((root/'docs/HIA_CORE_ONLY_SCOPE.json').read_text())
    if scope.get('high_level_source_language')!='removed':problems.append('scope mismatch')
    if scope.get('whole_native_delivery_qualified') is not False:problems.append('unqualified native closure claim')
    if problems:raise ValueError('\n'.join(problems))
    return {'schema':'hepta.hia.core-only-source-check.v1','status':'PASS',
            'hia_source_suffix':'.hepta','hia_source_files':len(hia_sources),
            'frozen_qualification_source_files':len(frozen_sources),
            'frozen_qualification_source_manifest_sha256':frozen_manifest_sha256,
            'frozen_qualification_replayed':False,
            'hia_source_manifest_sha256':sha256(json.dumps(hia_sources,sort_keys=True).encode()).hexdigest(),
            'python_source_files':len(files),'package_python_files':len(list((root/'hepta').glob('*.py'))),
            'source_manifest_sha256':sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),
            'high_level_source_language':'removed','whole_native_delivery_qualified':False}

if __name__=='__main__':print(json.dumps(check(),sort_keys=True))
