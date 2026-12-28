hia-asm.v1 hepta.hia.program.v9 closed_compiler_frontend
fn f0(src:readbuf,dst:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)
block start(src:readbuf,dst:mutbuf,tmp:mutbuf)
  inputlen:usize = buffer.len(src)
  maxbytes:usize = const() {"value":1048576}
  fits:bool = compare.le(inputlen,maxbytes)
  branch fits bounds(src,dst,tmp) refuse()
block bounds(input:readbuf,out:mutbuf,scratch:mutbuf)
  capacity:usize = buffer.len(out)
  least:usize = const() {"value":32}
  hashes:bool = compare.ge(capacity,least)
  room:usize = buffer.len(scratch)
  needed:usize = const() {"value":65536}
  enough:bool = compare.ge(room,needed)
  valid:bool = bool.and(hashes,enough)
  branch valid identity(input,out,scratch) full()
block full()
  space:u32 = const() {"value":4294967294}
  ret(space)
block refuse()
  invalid:u32 = const() {"value":4294967295}
  ret(invalid)
block identity(raw:readbuf,digest:mutbuf,work:mutbuf)
  size:u32 = call(raw,digest,work) {"function":"f1"}
  expected:u32 = const() {"value":32}
  hashed:bool = compare.eq(size,expected)
  branch hashed roster(raw,digest,work) refuse()
block roster(text:readbuf,words:mutbuf,arena:mutbuf)
  zero:u64 = const() {"value":0}
  selfhost0:u64 = const() {"value":15533946061891450928}
  selfhost1:u64 = const() {"value":2214035937548112269}
  selfhost2:u64 = const() {"value":15725123924465379946}
  selfhost3:u64 = const() {"value":3880529729787862476}
  selfhost:u64 = call(words,selfhost0,selfhost1,selfhost2,selfhost3) {"function":"f44"}
  found0:bool = compare.ne(selfhost,zero)
  assembly_core_frontend0:u64 = const() {"value":12139459865182621796}
  assembly_core_frontend1:u64 = const() {"value":14349353511971367025}
  assembly_core_frontend2:u64 = const() {"value":10740702155004642987}
  assembly_core_frontend3:u64 = const() {"value":3385590903760784998}
  assembly_core_frontend:u64 = call(words,assembly_core_frontend0,assembly_core_frontend1,assembly_core_frontend2,assembly_core_frontend3) {"function":"f44"}
  found1:bool = compare.ne(assembly_core_frontend,zero)
  any1:bool = bool.or(found0,found1)
  core_admission0:u64 = const() {"value":15986162148141891108}
  core_admission1:u64 = const() {"value":18003572093111335762}
  core_admission2:u64 = const() {"value":15502796182805821446}
  core_admission3:u64 = const() {"value":12946360146138015022}
  core_admission:u64 = call(words,core_admission0,core_admission1,core_admission2,core_admission3) {"function":"f44"}
  found2:bool = compare.ne(core_admission,zero)
  any2:bool = bool.or(any1,found2)
  core_json_frontend0:u64 = const() {"value":11329139210076997904}
  core_json_frontend1:u64 = const() {"value":18361946152881644316}
  core_json_frontend2:u64 = const() {"value":12453968357393714280}
  core_json_frontend3:u64 = const() {"value":7349260139811089365}
  core_json_frontend:u64 = call(words,core_json_frontend0,core_json_frontend1,core_json_frontend2,core_json_frontend3) {"function":"f44"}
  found3:bool = compare.ne(core_json_frontend,zero)
  any3:bool = bool.or(any2,found3)
  core_json_cli_packer0:u64 = const() {"value":14818214345953167827}
  core_json_cli_packer1:u64 = const() {"value":17269871666284728056}
  core_json_cli_packer2:u64 = const() {"value":7161983845711260450}
  core_json_cli_packer3:u64 = const() {"value":3243007499057904201}
  core_json_cli_packer:u64 = call(words,core_json_cli_packer0,core_json_cli_packer1,core_json_cli_packer2,core_json_cli_packer3) {"function":"f44"}
  found4:bool = compare.ne(core_json_cli_packer,zero)
  any4:bool = bool.or(any3,found4)
  core_workspace_pipeline_packer0:u64 = const() {"value":9752219650030422143}
  core_workspace_pipeline_packer1:u64 = const() {"value":3410780955478787603}
  core_workspace_pipeline_packer2:u64 = const() {"value":4767447581043746765}
  core_workspace_pipeline_packer3:u64 = const() {"value":12828187521198523494}
  core_workspace_pipeline_packer:u64 = call(words,core_workspace_pipeline_packer0,core_workspace_pipeline_packer1,core_workspace_pipeline_packer2,core_workspace_pipeline_packer3) {"function":"f44"}
  found5:bool = compare.ne(core_workspace_pipeline_packer,zero)
  any5:bool = bool.or(any4,found5)
  sha2560:u64 = const() {"value":11889100044231174547}
  sha2561:u64 = const() {"value":10930785065739942624}
  sha2562:u64 = const() {"value":13822371858799915967}
  sha2563:u64 = const() {"value":9240474929051592660}
  sha256:u64 = call(words,sha2560,sha2561,sha2562,sha2563) {"function":"f44"}
  found6:bool = compare.ne(sha256,zero)
  any6:bool = bool.or(any5,found6)
  core_admission_cli_packer0:u64 = const() {"value":10420402369477687482}
  core_admission_cli_packer1:u64 = const() {"value":5170735719372202855}
  core_admission_cli_packer2:u64 = const() {"value":11770270040273356787}
  core_admission_cli_packer3:u64 = const() {"value":5185732367623350108}
  core_admission_cli_packer:u64 = call(words,core_admission_cli_packer0,core_admission_cli_packer1,core_admission_cli_packer2,core_admission_cli_packer3) {"function":"f44"}
  found7:bool = compare.ne(core_admission_cli_packer,zero)
  any7:bool = bool.or(any6,found7)
  json_decode0:u64 = const() {"value":8769240796180341810}
  json_decode1:u64 = const() {"value":4701227503805830655}
  json_decode2:u64 = const() {"value":9645115607384618210}
  json_decode3:u64 = const() {"value":1880055937261792989}
  json_decode:u64 = call(words,json_decode0,json_decode1,json_decode2,json_decode3) {"function":"f44"}
  found8:bool = compare.ne(json_decode,zero)
  any8:bool = bool.or(any7,found8)
  json_canonical0:u64 = const() {"value":15859249834346629536}
  json_canonical1:u64 = const() {"value":11937344605770204816}
  json_canonical2:u64 = const() {"value":311934838275944404}
  json_canonical3:u64 = const() {"value":10570073405115555838}
  json_canonical:u64 = call(words,json_canonical0,json_canonical1,json_canonical2,json_canonical3) {"function":"f44"}
  found9:bool = compare.ne(json_canonical,zero)
  any9:bool = bool.or(any8,found9)
  branch any9 parse(text,words,arena) refuse()
block parse(source:readbuf,json:mutbuf,memory:mutbuf)
  begin:usize = const() {"value":0}
  span:usize = const() {"value":65536}
  empty:u8 = const() {"value":0}
  _ = buffer.fill_range(memory,begin,span,empty)
  bytes:u32 = call(source,json,memory) {"function":"f6"}
  ret(bytes)
end
