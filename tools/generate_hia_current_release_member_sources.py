"""Select the current source-built members without claiming a complete release.

The historical 207-row table remains byte-for-byte intact. The six launcher
products are provided by an explicit current producer, never by the old HIA
capsule aliases. The separate selected table changes exactly two owner rows.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re

PROGRAMS='examples/hia_bootstrap/'
HISTORICAL_TABLE=PROGRAMS+'release_member_sources.tsv'
CURRENT_TABLE=PROGRAMS+'current_release_member_sources.tsv'
SELECTED_TABLE=PROGRAMS+'current_selected_release_member_sources.tsv'
HISTORICAL_SHA256='cf027013e16a587821747d709244e63f9266d8b3ad94f0c0df6327d60edd21a2'
FIRST_MEMBER='hia-directory-package-build'
UNRESOLVED_LAUNCHERS=tuple('hia-agent-'+kind+'-launcher' for kind in
 ('read','readonly','native','evaluate-replay','evaluate-intake','evaluate-full'))
OWNERS=(('hia-release-owner','release','current_release'),
        ('hia-worker-install-owner','worker_install','current_worker_install'))
KINDS=('owner','dag','owner_packer')
DYNAMIC_SOURCES=tuple(PROGRAMS+stem+'_'+kind+'.hepta' for _,_,stem in OWNERS for kind in KINDS)

def require(value,message):
    if not value:raise ValueError(message)

def product_name(value):
    require(type(value) is str and re.fullmatch('[A-Za-z0-9][A-Za-z0-9_.-]{0,126}',value) is not None,
      'bounded plain product name required');return value

def source_name(value):
    require(type(value) is str and 1<=len(value)<=4095 and value.endswith('.hepta')
      and not value.startswith('/') and all(x not in ('','.','..','.git') for x in value.split('/'))
      and all(33<=ord(c)<=126 and c not in ('"','\\','=') for c in value),'canonical HIA source path required')
    return value

def parse_table(raw,expected_count):
    require(type(raw) is bytes and 1<=len(raw)<=65536 and raw.endswith(b'\n')
      and b'\r' not in raw and b'\0' not in raw,'complete bounded ASCII table required')
    require(type(expected_count) is int and 1<=expected_count<=256,'original member count bound')
    lines=raw.decode('ascii').splitlines()
    require(len(lines)==expected_count+1 and lines[0]=='members\t'+str(expected_count),
      'exact member header and row count required')
    rows=[];seen=set()
    for line in lines[1:]:
        fields=line.split('\t');require(2<=len(fields)<=6 and all(fields),'member field count differs')
        name=product_name(fields[0]);packer=source_name(fields[1])
        require(name not in seen,'duplicate member product');seen.add(name);aliases=[];used=set()
        for field in fields[2:]:
            require(field.count('=')==1,'alias must bind one complete source')
            alias,path=field.split('=');source_name(alias);source_name(path)
            require('/' not in alias and alias not in used and alias!=packer,'duplicate or invalid member alias')
            used.add(alias);aliases.append((alias,path))
        rows.append((name,packer,tuple(aliases)))
    return tuple(rows)

def encode_table(rows):
    require(type(rows) in (tuple,list) and rows,'explicit nonempty member table required')
    raw=('members\t'+str(len(rows))+'\n'+''.join('\t'.join((name,packer,*(a+'='+s for a,s in aliases)))+'\n'
      for name,packer,aliases in rows)).encode('ascii')
    require(parse_table(raw,len(rows))==tuple(rows),'canonical member table round trip differs');return raw

def select_members(historical):
    require(type(historical) is bytes and hashlib.sha256(historical).hexdigest()==HISTORICAL_SHA256,
      'complete fixed historical table differs')
    original=parse_table(historical,207);require(original[0][0]==FIRST_MEMBER,'directory builder must be first')
    found={row[0] for row in original if row[0] in UNRESOLVED_LAUNCHERS}
    require(found==set(UNRESOLVED_LAUNCHERS),'historical six-launcher domain differs')
    current=tuple(row for row in original if row[0] not in UNRESOLVED_LAUNCHERS)
    require(len(current)==201 and current[0]==original[0],'current selection must retain 201 original rows')
    return current

def selected_rows(historical,current):
    rows=select_members(historical);require(encode_table(rows)==current,'current 201 table differs from exact selection')
    replacements={}
    for product,stem,new_stem in OWNERS:
        old=(product,stem+'_owner_packer.hepta',((product+'.hepta',stem+'_owner.hepta'),
          (stem+'_dag.hepta',stem+'_dag.hepta'),('sha256_stream.hepta','sha256_stream.hepta')))
        require(rows.count(old)==1,'original owner source and aliases differ')
        replacements[product]=(product,new_stem+'_owner_packer.hepta',((product+'.hepta',new_stem+'_owner.hepta'),
          (stem+'_dag.hepta',new_stem+'_dag.hepta'),('sha256_stream.hepta','sha256_stream.hepta')))
    result=tuple(replacements.get(row[0],row) for row in rows)
    require(sum(a!=b for a,b in zip(rows,result,strict=True))==2,'exactly two selected owner rows required')
    require(parse_table(encode_table(result),201)==result,'selected member table differs');return result

def source_paths(rows):
    result=set()
    for _,packer,aliases in rows:
        result.add(PROGRAMS+source_name(packer))
        result.update(PROGRAMS+source_name(path) for _,path in aliases)
    return tuple(sorted(result))

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--historical',required=True,type=Path)
    p.add_argument('--output',required=True,type=Path);a=p.parse_args(argv)
    raw=a.historical.read_bytes();output=encode_table(select_members(raw))
    require(a.output.is_absolute(),'absolute explicit output required')
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(fd,'wb') as stream:stream.write(output);stream.flush();os.fsync(stream.fileno())
    print(json.dumps({'schema':'hepta.hia.current-release-member-selection.v1','rows':201,
      'output':{'path':str(a.output),'bytes':len(output),'sha256':hashlib.sha256(output).hexdigest()},
      'launcher_products_require_current_producer':list(UNRESOLVED_LAUNCHERS),'release_qualified':False},sort_keys=True))

if __name__=='__main__':main()
