"""Explicit detached opcode_catalog provider over prior pinned native resources.

Residual trusted host: bounded text packing/routing interface, sealed loader,
byte assembly, JSON decode and exact original container type/key-order repair.
No default/CLI/service selection or admission authority.
"""
if not __debug__:raise RuntimeError("qualification requires active assertions")
from pathlib import Path
from hashlib import sha256
import ctypes,_ctypes,importlib.util,json,os,struct,sys
from contextlib import ExitStack

HERE=Path(__file__).resolve().parent
SHAPE_SHA="80686b9c1eca928452a2ecf940278c3d76b100ca0f057e1cefa1a884d08822e0"
OPCODE_SOURCE_SHA="89b65445d62f2b2c1476a8b70bb7dddf432aedba9bc021793c66cdcb5e705a75"
SCHEMA_SOURCE_SHA="5fcd97ac08de8ab618f047a47388e15c543c0ec7ac109cb9666eedae670e067d"
CLI_SOURCE_SHA="a70a50be07e913a4ce46bcd4cbcb7b4100141cf330fb7f39a6ff0788257ad3e8"
SCHEMA_PROVIDER_SHA="9baae9b9f95ab4fdf025b8041da167b333e887612747b65c3242c0a3db3f0f59"
SCHEMA_PROVIDER_EVIDENCE_SHA="9236fc1deb802ee2c5be0566d9d93453ca60acc13884b4c3f44b6a552bcf6584"
B3_SHA="b795b6c7113388d6beb58e0e545164ad1cd03cc30ab07a7786b740efe4b9df96"
PASS_SHA="6d7ecdaa8dbe6bc479d1320fc8d74d4ffaf78e2273bed9b15585ca43762638d7"
REPEAT_SHA="17541af6edcca651ec7bf91017a94aaf48bcdf52fc2a5cd4e943e00ae65b0bba"
EXPORTS=("opcode_catalog_byte_length","opcode_catalog_word_count","opcode_catalog_word")
SOURCES=(
 ((1,2,3,4,5,6,7),"736867ac115927eea3fc4199a5d9012169739225f282e00bf56e37c509455a99",
  "observed-legacy-catalog-resource.json","5d03cbc55a7c7b427e3b4d34745268b2755e02b72f2c7f6f6e30f015d6f1cde6"),
 ((8,9),"2dda91981f357f198f29ee82666f8b74f5e591adc3f1a2264a34a30ae92d8568",
  "observed-catalog-resource.json","3833ea0abafa89f978ee46a1014dfbbbfea4d604180691497fefca59ab5f3094"))
class CatalogProviderRejected(ValueError):pass
def need(value,msg):
    if not value:raise CatalogProviderRejected(msg)
def sha(raw):return sha256(raw).hexdigest()
def pinned(path,identity):
    raw=Path(path).read_bytes();need(sha(raw)==identity,"exact prior pinned-byte identity differs: "+Path(path).name);return raw

def shape_restore(decoded,shape):
    """Repair Python container types/order using original bound shape, not values."""
    table={tuple(row["path"]):row for row in shape}
    need(len(table)==len(shape),"duplicate container shape path");used=set()
    def visit(value,path):
        if type(value) is dict:
            row=table.get(path);need(row is not None and row["kind"]=="dict","dict shape mismatch")
            keys=row["keys"];need(len(keys)==len(value) and set(keys)==set(value),"dict key shape mismatch")
            used.add(path)
            return {k:visit(value[k],(*path,k)) for k in keys}
        if type(value) is list:
            row=table.get(path);need(row is not None and row["kind"] in ("tuple","list")
                                     and row["length"]==len(value),"sequence shape mismatch")
            used.add(path);result=[visit(v,(*path,i)) for i,v in enumerate(value)]
            return tuple(result) if row["kind"]=="tuple" else result
        need(path not in table and type(value) in (str,int,bool,float,type(None)),"scalar shape mismatch")
        return value
    data=visit(decoded,())
    need(used==set(table),"unused container shape path")
    return data

def load_data(source_dir,artifact_dir,versions,pins_sha,evidence_name,evidence_sha,shape):
    source_dir=Path(source_dir).resolve(strict=True);artifact_dir=Path(artifact_dir).resolve(strict=True)
    pin=json.loads(pinned(source_dir/"pins.json",pins_sha))
    evidence=json.loads(pinned(source_dir/"evidence"/evidence_name,evidence_sha))
    need(evidence["pins_sha256"]==pins_sha and evidence["compiler_sha256"]==B3_SHA
         and evidence["cold_report_sha256"]==PASS_SHA and evidence["later_repeat_sha256"]==REPEAT_SHA
         and evidence["later_same_source_repeat_failed"] and evidence["admit_cold_build_pass"],
         "prior explicit compiler evidence differs")
    need(pin["chunk_bound_bytes"]==8192 and pin["exports"]==list(EXPORTS),"original bounded catalog pins differ")
    needs={v:[] for v in versions}
    proofs={(r["version"],r["index"]):r for r in evidence["source_proof"]["rows"]}
    actual={(r["catalog_version"],r["chunk_index"]):r for r in evidence["rows"]}
    need(len(proofs)==len(actual)==len(pin["chunks"]),"prior per-chunk proof/observation inventory differs")
    for v in versions:
        catalog,=[c for c in pin["catalogs"] if c["version"]==v]
        observed_catalog,=[c for c in evidence["catalogs"] if c["version"]==v]
        want=shape[v]
        size=catalog["bytes"];identity=catalog["sha256"]
        need((size,identity)==(want["catalog_bytes"],want["catalog_sha256"]) and observed_catalog["exact"]
             and (observed_catalog["bytes"],observed_catalog["sha256"])==(size,identity),
             "exact catalog reference/proof identity differs")
        entries=[r for r in pin["chunks"] if r["catalog_version"]==v]
        need(len(entries)==(size+8191)//8192,"closed chunk inventory differs")
        for index,row in enumerate(entries):
            offset=index*8192;length=min(8192,size-offset);name=f"catalog-v{v}-{index}"
            need(row["source"]==f"chunks/{name}.hepta" and row["offset"]==offset and row["chunk_bytes"]==length
                 and row["word_count"]==(length+7)//8,"exact contiguous bounded slice differs")
            proof=proofs[v,index];obs=actual[v,index];o=obs["observed"]
            need(proof["coverage_complete"] and proof["all_words_bound_by_exact_literals"]==row["word_count"]
                 and proof["source_sha256"]==obs["source_sha256"]==row["source_sha256"]
                 and proof["chunk_sha256"]==obs["chunk_sha256"]==o["actual_resource_sha256"]==row["chunk_sha256"]
                 and o["actual_bytes"]==length and o["actual_words"]==row["word_count"]
                 and o["actual_zero_padding_bytes"]==row["word_count"]*8-length
                 and obs["owner_cleanup_complete"] and obs["native_repeat_exact"]
                 and o["exact_object_linked_and_live_RX"] and o["no_imports_or_relocations"],
                 "prior exact source proof/native observation differs")
            source=source_dir/row["source"];obj=artifact_dir/name/"native.o";linked=artifact_dir/name/"resource.so"
            # Complete 28-artifact custody preflight before any query load.
            pinned(source,row["source_sha256"]);pinned(obj,obs["native_elf_object_sha256"]);pinned(linked,obs["linked_sha256"])
            needs[v].append((source,obj,linked,row,obs))
    need(sum(map(len,needs.values()))==len(pin["chunks"]),"unexpected extra prior slice")
    return needs

class NativeOpcodeCatalogProvider:
    def __init__(self,source_root,schema_source_dir,schema_artifact_dir,legacy_source_dir,legacy_artifact_dir,current_source_dir,current_artifact_dir):
        root=Path(source_root).resolve(strict=True)
        self._closed=True;self._router=None;self._source_root=root
        for name,h in (("hia_opcodes",OPCODE_SOURCE_SHA),("hia_schema",SCHEMA_SOURCE_SHA),("cli",CLI_SOURCE_SHA)):
            pinned(root/"hepta"/(name+".py"),h)
        spec=importlib.util.find_spec("hepta")
        need(spec is not None and spec.origin is not None and Path(spec.origin).resolve()==root/"hepta/__init__.py",
             "explicit original source package unavailable")
        from hepta import hia_opcodes as original
        need(Path(original.__file__).resolve()==root/"hepta/hia_opcodes.py","exact original OpcodeRejected type owner required")
        self._opcode_rejected=original.OpcodeRejected
        data=json.loads(pinned(HERE/"shape.json",SHAPE_SHA))
        need(data["default_version"]==9 and data["opcode_source_sha256"]==OPCODE_SOURCE_SHA
             and data["schema_source_sha256"]==SCHEMA_SOURCE_SHA and data["cli_source_sha256"]==CLI_SOURCE_SHA,
             "exact original container shape identity differs")
        self._shape={r["version"]:r for r in data["versions"]}
        need(set(self._shape)==set(range(1,10)) and len(data["versions"])==9,"closed primitive version shape differs")
        self._chunks={}
        for (versions,pins,ev,identity),src,art in zip(SOURCES,(legacy_source_dir,current_source_dir),(legacy_artifact_dir,current_artifact_dir)):
            self._chunks.update(load_data(src,art,versions,pins,ev,identity,self._shape))
        need(sum(map(len,self._chunks.values()))==28,"exact 28 native input chunks required")
        schema_source_dir=Path(schema_source_dir).resolve(strict=True);schema_artifact_dir=Path(schema_artifact_dir).resolve(strict=True)
        provider_evidence=json.loads(pinned(schema_source_dir/"evidence/observed-explicit-provider.json",SCHEMA_PROVIDER_EVIDENCE_SHA))
        self._schema_custody=(
            (schema_source_dir/"provider.py",SCHEMA_PROVIDER_SHA),
            (schema_source_dir/"metadata.hepta",provider_evidence["metadata_source_sha256"]),
            (schema_source_dir/"pins.json",provider_evidence["pins_sha256"]),
            (schema_source_dir/"evidence/observed-schema-metadata.json",provider_evidence["exact_native_image_prior_evidence_sha256"]),
            (schema_source_dir/"evidence/observed-explicit-provider.json",SCHEMA_PROVIDER_EVIDENCE_SHA),
            (schema_artifact_dir/"native.o",provider_evidence["native_elf_object_sha256"]),
            (schema_artifact_dir/"resource.so",provider_evidence["native_linked_sha256"]))
        code=schema_source_dir/"provider.py";pinned(code,SCHEMA_PROVIDER_SHA)
        modspec=importlib.util.spec_from_file_location("_explicit_prior_schema_provider",code)
        need(modspec is not None and modspec.loader is not None,"schema provider source unavailable")
        module=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(module)
        pinned(code,SCHEMA_PROVIDER_SHA)
        # Use the exact prior selector and its genuine sealed RX check around
        # every version route. Default spelling is pinned original v9.
        self._wire=module.wire
        self._router=module.NativeSchemaMetadata(root,schema_artifact_dir/"native.o",schema_artifact_dir/"resource.so")
        self._closed=False
        from hepta.hia_safe_core_elf import _ELF
        from hepta.hia_program_selfhost import _sealed_executable
        from hepta.hia_safe_core_loaded import _executable_ranges
        from hepta.native_mapping_identity import verify_loaded_symbols,NativeMappingRejected
        self._ELF=_ELF;self._sealed=_sealed_executable;self._ranges=_executable_ranges
        self._symbols=verify_loaded_symbols;self._mapping_rejected=NativeMappingRejected
        self.actual_native_chunk_loads=0;self.actual_native_chunk_calls=0
    def close(self):
        if self._router is not None:
            try:self._router.close()
            finally:self._router=None;self._closed=True
    def __enter__(self):need(not self._closed,"provider closed");return self
    def __exit__(self,*exc):self.close()
    def _source_custody(self):
        for name,h in (("hia_opcodes",OPCODE_SOURCE_SHA),("hia_schema",SCHEMA_SOURCE_SHA),("cli",CLI_SOURCE_SHA)):
            pinned(self._source_root/"hepta"/(name+".py"),h)
        pinned(HERE/"shape.json",SHAPE_SHA)
        for path,h in self._schema_custody:pinned(path,h)
    def _version(self,schema):
        need(not self._closed and self._router is not None,"provider closed")
        self._source_custody();router=self._router;router._check()
        try:
            wanted="hepta.hia.program.v9" if schema is None else schema
            code=router._funcs["schema_code"](*self._wire(wanted))
            kind=router._funcs["schema_kind"](code)
            if kind!=1:raise self._opcode_rejected("catalog requires an exact primitive schema")
            need(1<=code<=9 and self._shape[code]["schema"]==wanted,"native primitive schema route differs")
            return code
        finally:
            router._check();self._source_custody()
    def _read_chunk(self,entry):
        source,obj,linked,row,obs=entry;o=obs["observed"]
        pinned(source,row["source_sha256"]);object_raw=pinned(obj,obs["native_elf_object_sha256"])
        raw=pinned(linked,obs["linked_sha256"])
        elfobj=self._ELF(object_raw,1);elf=self._ELF(raw,3);text=elfobj.section(".text")["data"]
        need(text==elf.section(".text")["data"] and sha(text)==o["rx_sha256"] and len(text)==o["rx_bytes"],"exact object/link text mismatch")
        need(not any(s["type"] in (4,9) and s["size"] for s in elfobj.sections+elf.sections),"unexpected relocation authority")
        for symtab in (elfobj.symbols(".symtab"),elf.symbols(".dynsym")):
            need({s["name"] for s in symtab if s["shndx"]!=0 and s["info"]&15==2}==set(EXPORTS)
                 and not any(s["name"] for s in symtab if s["shndx"]==0),"unexpected export/import inventory")
        dynamic=elf.section(".dynamic")["data"]
        need(len(dynamic)%16==0 and all(tag not in (1,12,13,25,26,27,28) for tag,_ in struct.iter_unpack("<qQ",dynamic)),
             "unexpected dependencies or initializers")
        segment,=[s for s in elf.segments if s["type"]==1 and s["flags"]&1]
        need(segment["flags"]==5 and segment["filesz"]==len(text) and elf.section(".text")["offset"]==segment["offset"],"exact RX extent differs")
        with ExitStack() as stack:
            fd,seals=self._sealed(raw);stack.callback(os.close,fd);need(seals&15==15,"full seals required")
            lib=ctypes.CDLL("/proc/self/fd/"+str(fd),mode=os.RTLD_LOCAL|os.RTLD_NOW);stack.callback(_ctypes.dlclose,lib._handle)
            funcs={n:getattr(lib,n) for n in EXPORTS}
            for i,n in enumerate(EXPORTS):funcs[n].restype=ctypes.c_uint64;funcs[n].argtypes=[ctypes.c_uint64] if i==2 else []
            sym,=[s for s in elf.symbols(".dynsym") if s["name"]==EXPORTS[2]]
            bias=ctypes.cast(funcs[EXPORTS[2]],ctypes.c_void_p).value-sym["value"]
            def check():
                mapping=self._symbols(fd,funcs);need(os.pread(fd,len(raw)+1,0)==raw,"sealed ELF identity differs")
                start=bias+segment["addr"];ranges=self._ranges(start,len(text),segment["offset"],mapping)
                mem=os.open("/proc/self/mem",os.O_RDONLY|os.O_CLOEXEC)
                try:actual=os.pread(mem,len(text),start)
                finally:os.close(mem)
                need(actual==text,"actual sealed RX text differs")
                return mapping,ranges
            before=check()
            length=funcs[EXPORTS[0]]();count=funcs[EXPORTS[1]]()
            need(length==row["chunk_bytes"] and count==row["word_count"]==(length+7)//8,"native slice extent differs")
            padded=b"".join(funcs[EXPORTS[2]](i).to_bytes(8,"little") for i in range(count))
            need(not any(padded[length:]) and sha(padded)==o["actual_padded_sha256"],"actual padding/word sequence differs")
            data=padded[:length];need(sha(data)==row["chunk_sha256"],"native slice bytes differ")
            invalid=[count,count+1,1<<32,1<<63,(1<<64)-1]
            need(all(funcs[EXPORTS[2]](i)==0 for i in invalid),"native invalid index result differs")
            need(check()==before,"loaded RX identity changed")
            pinned(source,row["source_sha256"]);pinned(obj,obs["native_elf_object_sha256"]);pinned(linked,obs["linked_sha256"])
            self.actual_native_chunk_loads+=1;self.actual_native_chunk_calls+=count+len(invalid)+2
            return data
    def opcode_catalog(self,schema=None):
        v=self._version(schema);expected=self._shape[v];data=bytearray()
        for entry in self._chunks[v]:
            need(len(data)==entry[3]["offset"],"native slice offset mismatch")
            data.extend(self._read_chunk(entry))
        raw=bytes(data);need(len(raw)==expected["catalog_bytes"] and sha(raw)==expected["catalog_sha256"],"whole native catalog byte identity differs")
        decoded=json.loads(raw);need(type(decoded)is dict,"original dict required")
        result=shape_restore(decoded,expected["containers"])
        # Ensure type/order restoration cannot alter original pretty bytes.
        rendered=(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+"\n").encode("utf-8")
        need(rendered==raw,"restored Python shape differs from original native bytes")
        return result
