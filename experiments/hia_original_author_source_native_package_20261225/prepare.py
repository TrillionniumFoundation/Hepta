from pathlib import Path
import hashlib,json,shutil
w=Path.cwd();d=Path(__file__).parent;out=d/'delta';hepta=out/'hepta';root=w/'hia-wave17-recovered/wave19-preview/source'
assert hashlib.sha256((root/'tools/generate_hia_selfhost.py').read_bytes()).hexdigest()=='17473729914cbfce4a1776c533c3f5dbcd773a361685d8bc79d78cf5c62e95e4'
sha=lambda b:hashlib.sha256(b).hexdigest()
defs=[('lexer','hia-wave20-native-author-lexer-prep','lexer-v2.hepta','built-v2'),('header','hia-wave21-native-author-module-structure-prep','module-structure.hepta','built'),('statement','hia-wave22-native-author-statement-structure-prep','statement-structure.hepta','built'),('parser','hia-wave23-native-author-expression-ast-prep','expression-ast.hepta','built'),('serializer','hia-wave19-native-canonical-serialization-prep','serializer.hepta','built')]
pins={};manifest={}
for k,folder,file,built in defs:
 p=w/folder;meta=json.loads((p/built/'BUILD.json').read_text());src=p/file;im=p/built/'first.image.bin';s='hia_original_author_'+k+'.hepta';img='native-original-author-'+k+'.image.bin'
 assert sha(src.read_bytes())==meta['source_sha256'] and sha(im.read_bytes())==meta['actual_image_sha256']
 shutil.copyfile(src,hepta/s);shutil.copyfile(im,d/'selection'/img)
 pins[k]=(s,meta['source_sha256'],meta['core_sha256'],img,meta['actual_image_sha256'])
 m={'schema':'hepta.hia.original-author-native.'+k+'.v1','source_sha256':meta['source_sha256'],'core_sha256':meta['core_sha256'],'image_path':img,'image_sha256':meta['actual_image_sha256'],'compiler_sha256':'b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96','historical_cold_sha256':'17173c2544d901332146b3fa52a4b83faa1ff711cd251423491e94298bf4656f','matching_current_cold':False};mp=d/'selection'/f'{k}.json';mp.write_text(json.dumps(m,sort_keys=True,indent=2)+'\n');manifest[k]={'manifest':str(mp.resolve()),'manifest_sha256':sha(mp.read_bytes()),'image_sha256':m['image_sha256']}
(d/'selection-map.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
(hepta/'hia_original_author_pins.py').write_text('"""Immutable original author developer image tuples from actual staged proofs."""\nPINS = '+repr(pins)+'\n')
shutil.copyfile(w/'hia-wave19-native-canonical-serialization-prep/wire.py',hepta/'hia_original_author_serializer_frame.py')
shutil.copyfile(w/'hia-wave23-native-author-expression-ast-prep/schema.py',hepta/'hia_original_author_expression_frame.py')
# The original body and expression frames are disjoint; retain strict closed widths.
shutil.copyfile(w/'hia-wave22-native-author-statement-structure-prep/schema.py',hepta/'hia_original_author_statement_frame.py')
q=(w/'hia-wave23-native-author-expression-ast-prep/qualify.py').read_text()
relay=q[q.index('def tok('):q.index('def native_canonical(')]
# Native materializer is a mechanical relay and these assertions are enabled by the public entry guard.
(hepta/'hia_original_author_ast_relay.py').write_text('"""Mechanical native node-to-typed-AST relay; no Python syntax parsing."""\nimport ast,struct\n'+relay)
# source strings and helper resources only; no historical binary packaged.
files=sorted(x.name for x in hepta.iterdir() if x.suffix=='.hepta')
(d/'resources.json').write_text(json.dumps(files,indent=2)+'\n')
