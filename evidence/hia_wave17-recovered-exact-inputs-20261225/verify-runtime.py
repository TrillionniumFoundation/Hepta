"""Confirm restored CPython and newly built SQLite extension identity and behavior."""
import pathlib,hashlib,sys,sqlite3,_sqlite3,os,json
from argparse import ArgumentParser
p=ArgumentParser();p.add_argument('--sqlite-source',required=True,type=pathlib.Path);p.add_argument('--amalgamation-zip',required=True,type=pathlib.Path);p.add_argument('--sqlite-header',required=True,type=pathlib.Path);p.add_argument('--linked-library',required=True,type=pathlib.Path);a=p.parse_args()
sha=lambda p:hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sys.version_info[:3]==(3,14,4) and sqlite3.sqlite_version=='3.46.1' and sys.flags.isolated and sys.flags.no_site and os.environ['PATH']==''
assert sha(pathlib.Path(sys.executable))=='c08e67fa3fd6865386a70c557484e76703c72067208f97d70aadccbf7169a86c'
assert sha(a.amalgamation_zip)=='77823cb110929c2bcb0f5d48e4833b5c59a8a6e40cdea3936b99e199dbbe5784'
assert sha(a.sqlite_header)=='89b62c671c5964e137409ce034941b7b05a3af2c9875aba41f47f9483d0c2515'
assert hashlib.file_digest(a.sqlite_source.open('rb'),'sha3_256').hexdigest()=='186a1baa476b6d546de155160ca6d30ff7b7e6ee375f0bb6445e1a3d180a7dad'
assert sha(a.linked_library)=='317d80bf5d592f98a71e14d2330591d6a339f631f37c5977835af748a1f26715'
ext=sha(pathlib.Path(_sqlite3.__file__));assert ext=='3ccca8bc1b65ce92afcd0bf1fe7444731b85f27d43ba26b428c48c4997eb7622'
prior='f56aa12ad92593fc20afdf9d00f491a37e5a8f40d1dd732203a808f310812efd';assert prior!=ext
cx=sqlite3.connect(':memory:');cx.execute('create table t(k integer primary key,v text)');cx.executemany('insert into t values (?,?)',[(1,'alpha'),(2,'beta')]);assert cx.execute('select k,v from t order by k').fetchall()==[(1,'alpha'),(2,'beta')];cx.commit();assert cx.execute('pragma integrity_check').fetchone()==('ok',);cx.close()
print(json.dumps({'status':'RESTORED_CPYTHON_NEW_SQLITE_EXTENSION_PASS','python_version':'.'.join(map(str,sys.version_info[:3])),'python_sha256':sha(pathlib.Path(sys.executable)),'sqlite_version':sqlite3.sqlite_version,'official_source_zip_sha256':sha(a.amalgamation_zip),'official_sqlite_header_sha256':sha(a.sqlite_header),'official_sqlite_source_sha3_256':hashlib.file_digest(a.sqlite_source.open('rb'),'sha3_256').hexdigest(),'linked_system_library_sha256':sha(a.linked_library),'new_extension_sha256':ext,'prior_extension_sha256':prior,'prior_extension_byte_identity':False,'actual_empty_path':True,'actual_isolated_no_site':True,'actual_sql_integrity_check':'ok','whole_cli_qualified':False,'native_delivery_qualified':False},sort_keys=True))
