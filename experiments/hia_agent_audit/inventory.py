"""Check each tracked blob against one exact Git tree and classify HIA inputs."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
import subprocess
import sys

root = Path(sys.argv[1]).resolve(strict=True)

def git(*args):
    return subprocess.check_output(['git','-C',root,*args])

TARGETS={
    '--index-586d7e1': ('586d7e1678220e7e73c0de4fb0be21a01cb29757','23b69e6a46105c3ea88e4c7c2d635ca41656e84c'),
    '--index-7f2349d': ('7f2349d5231c8ee3e1aea0dea461ccb1aba461c9','f09d415ee69186681dc68998a26f8f9b3dc722c8'),
    '--index-e26c470': ('e26c470be7857d846cbe9c12ecc453e1ac1d868f','8eac5fad1b666b1076e0fffc6f68eafde8945ca4'),
}
if len(sys.argv)>3 or (len(sys.argv)==3 and sys.argv[2] not in TARGETS):
    raise ValueError("unknown snapshot")
target=TARGETS[sys.argv[2]] if len(sys.argv)==3 else None


def revision():
    if target:
        tree=git('write-tree').decode().strip()
        if (tree!=target[1] or git('diff','--name-only') or
                git('ls-files','--others')):
            raise ValueError('exact staged tree required')
        return tree
    if git('status','--porcelain'):
        raise ValueError('clean checkout required')
    return git('rev-parse','HEAD').decode().strip()

head = revision()
listing = git('ls-tree','-rz','--full-tree',head)
top, ext, dialect = (Counter() for _ in range(3))
counts, size, sources, versions = 0,0,{},{}
ordered = sha256()
for entry in listing.split(b'\0'):
    if not entry:
        continue
    meta, name = entry.split(b'\t',1)
    mode, kind, oid = meta.split()
    if mode not in (b'100644',b'100755') or kind != b'blob':
        raise ValueError('unexpected tracked entry')
    path = root / name.decode()
    data = path.read_bytes()
    blob = b'blob ' + str(len(data)).encode() + b'\0' + data
    if sha1(blob,usedforsecurity=False).hexdigest().encode() != oid:
        raise ValueError('checkout differs at '+str(path))
    if path.is_symlink() or path.stat().st_mode & 511 != int(mode,8) & 511:
        raise ValueError('checkout mode differs at '+str(path))
    ordered.update(name+b'\0'+sha256(data).digest())
    counts += 1
    size += len(data)
    top[name.decode().split('/')[0]]+=1
    ext[path.suffix or '(none)']+=1
    if path.suffix != '.hepta':
        continue
    sources[name.decode()] = sha256(data).hexdigest()
    stripped = data.lstrip()
    if stripped.startswith(b'{'):
        schema = json.loads(data)['schema']
        dialect['Core JSON']+=1
    else:
        first = next(line.strip() for line in data.decode().splitlines()
                     if line.strip() and not line.strip().startswith('#'))
        header,schema,*_ = first.split()
        if not header.startswith('hia-asm.'):
            raise ValueError(name)
        dialect[header]+=1
    versions[schema] = versions.get(schema,0)+1

# Git also checks index modes, tree content and local object integrity.
subprocess.run(['git','-C',root,'diff','--no-ext-diff','--exit-code',head,'--'],check=True)
subprocess.run(['git','-C',root,'fsck','--full','--no-dangling'],check=True,stdout=subprocess.PIPE)
registry=json.loads((root/'docs/HIA_LANGUAGE_REGISTRY.json').read_bytes())
support=json.loads((root/'docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes())
# Comparing declared digests alone misses newly added package modules.
# Check the tracked seed package independently of support_contract().
package = {entry.split(b'\t',1)[1].decode() for entry in listing.split(b'\0') if entry
           and entry.split(b'\t',1)[1].startswith(b'hepta/') and entry.endswith(b'.py')}
missing = sorted(package-set(support['source_identity']['files']))
if missing:
    raise ValueError("support identity missing Python modules: " + ", ".join(missing))
mismatches = {}
for relative, digest in support['source_identity']['files'].items():
    if sha256((root/relative).read_bytes()).hexdigest()!=digest:
        mismatches[relative] = dict(pinned=digest, observed=sha256((root/relative).read_bytes()).hexdigest())
author=json.loads((root/'docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json').read_bytes())
author_mismatches = {}
for relative,expected in author['files'].items():
    path = root / relative
    data = path.read_bytes()
    actual = dict(bytes=len(data),sha256=sha256(data).hexdigest(),mode=path.stat().st_mode & 511)
    if actual != expected:
        author_mismatches[relative] = dict(pinned=expected, observed=actual)
if any((root/p).exists() for p in author['absent_inputs']):
    raise ValueError('declared absent author input present')
if revision()!=head:
    raise ValueError('checkout changed')
result={'head':head,'tree':git('rev-parse',head+'^{tree}').decode().strip(),
        'scope':'One tracked source tree including tests, experiments and retained historical material.',
        'tracked_paths':counts,'tracked_bytes':size,'ordered_path_file_digests_sha256':ordered.hexdigest(),
        'top_level':top,'extensions':ext,'hia_paths':len(sources),'hia_dialects':dialect,'hia_schema':versions,
        'author_pins':len(author['files']),'author_mismatches':author_mismatches,
        'support_mismatches':mismatches,'python_package_members':len(package),
        'support_pins':len(support['source_identity']['files']),'selfhost_profile':support['profile'],
        'selfhost_limits':{k:support['limits'][k] for k in ('source_bytes','functions','blocks_total','instructions')},
        'direct_or_hosted_profiles':sorted(registry['build_profiles']),
        'primitive_versions':[x['schema'] for x in registry['versions']['primitive']],
        'machine_plan_schemas':registry['machine_plans']['schemas'],
        'catalog':registry['mcp']['tool_names'],'grammar_headers':registry['grammar']['accepted_headers'],
        'instruction_catalog_entries':len(registry['versions']['instruction_catalog']['instructions']),
        'semantic_acceptance_inferred_from_inventory':False}
if target:
    result.pop('head')
    result['source_commit']=target[0]
    result['mode']='Exact index tree checked independently of the working HEAD'
print(json.dumps(result,indent=2,sort_keys=True))
